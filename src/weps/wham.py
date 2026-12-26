"""WHAM: oferta, comércio e refino mundiais de petróleo e gás (WEPS, IEO2023), em LP aberto.

Porte do WHAM.ams, que roda em AIMMS com CPLEX. A cada ano, o modelo escolhe os fluxos entre 21
regiões de oferta, 15 de refino e 19 de demanda pelo menor custo. O **preço do petróleo é dado**:
ele limita a produção pela curva de custo de cada região e forma os preços dos produtos.
Equações WHM em docs/rastreabilidade/weps_wham.md.

Diferenças de forma, com o mesmo resultado:
- as curvas de oferta são convexas, então o SOS2 vira um teto de produção ao preço do ano, e o MIP,
  um LP;
- a capacidade de GNL na segunda passada é o fluxo da primeira mais 1,5 Bcf/d, e nunca limita.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

import pandas as pd
import pyomo.environ as pyo

from nemsbr.otimizacao import Problema

from .wham_dados import BAIXO_ENXOFRE, MMBTU_POR_BCF, PETROLEO, PRODUTOS, Dados
from .wham_entradas import BARRIL_POR_TONELADA_COQUE, Entradas

BRASIL = "sup_BRZ"
REFINO_BRZ, DEMANDA_BRZ = "ref_BRZ", "dem_BRZ"
EUA, MEXICO = "sup_USA", "sup_MXC"
OCEANIA_E_ASIA = ("dem_OAS_Asia", "dem_OAS_Ocean")
MAPA_RENDIMENTO = {
    "Gasoline": "gasoline",
    "Naphtha": "pet_other_x",
    "ULSD": "distillate",
    "Jet": "kerojet",
    "LS_Resid": "resid_loS",
    "HS_Resid": "resid_hiS",
    "LPG": "lpg_rf",
    "Asphalt": "pet_seq",
}
# gás que a EIA fixou em 2022 por região, Bcf/d, com as perdas (NG_QUASI_HISTORY)
GAS_2022 = {
    "sup_RUS": 62.7,
    "sup_URA_ASIA": 15.26,
    "sup_EUR": 19.9,
    "sup_URA_EUR": 4.63,
    "sup_CAN": 17.35,
    "sup_CHI": 21.07,
    "sup_IND": 3.32,
    "sup_MXC": 2.6,
}
SALDO_GAS_RUSSIA = 16.0
RAZAO_UNIDADE = {"Coker": 0.239, "FCC": 0.201, "Hydro": 0.246}
PENALIDADE = 1000.0  # US$/b ou milhões de US$/Bcf por unidade não atendida ou limite rompido


@dataclass
class Memoria:
    """O que um ano passa ao seguinte."""

    petroleo: dict[str, float] = field(default_factory=dict)
    gas: dict[str, float] = field(default_factory=dict)
    fluxo: dict[tuple, float] = field(default_factory=dict)
    utilizacao: dict[str, float] = field(default_factory=dict)
    expansoes: dict[str, int] = field(default_factory=dict)
    gas_no_teto: set[str] = field(default_factory=set)
    total_petroleo: float = 0.0


@dataclass
class Resultado:
    ano: int
    fluxo: dict[tuple, float]
    processo: dict[tuple, float]
    armazenado: dict[tuple, float]
    folgas: dict[str, float]
    memoria: Memoria


def teto_ao_preco(curva: list[tuple[float, float]], preco: float) -> float:
    """WHM-1: maior produção que a curva de custo permite ao preço `preco`."""
    q = 0.0
    for (q0, p0), (q1, p1) in zip(curva, curva[1:], strict=False):
        if preco <= p0:
            break
        q = q1 if preco >= p1 else q0 + (q1 - q0) * (preco - p0) / (p1 - p0)
        if preco < p1:
            break
    return q


def preco_oferta(d: Dados, e: Entradas, ano: int, r: str, c: str) -> float:
    """WHM-2: PSUP. Petróleo: Brent vezes a razão do tipo. Gás: Brent de referência
    dividido pela razão da região (nos casos de preço alto e baixo a EIA não o muda); nos EUA o
    Henry Hub, e no México o Henry Hub mais 0,818 US$/MMBtu."""
    if c != "natgas":
        return float(e.brent[ano]) * d.diferencial_petroleo[c]
    henry_hub = float(e.henry_hub[ano])
    if r == EUA:
        return henry_hub
    if r == MEXICO:
        return henry_hub + MMBTU_POR_BCF * 0.818 / 1e6
    return float(e.brent_gas[ano]) / d.diferencial_gas[r]


def alvos_gas(
    d: Dados,
    ano: int,
    mem: Memoria,
    cresc: float,
    teto: dict[str, float],
    dado: frozenset[str] = frozenset(),
):
    """WHM-9: faixas da produção de gás fora dos EUA. O aumento do consumo mundial, sem os EUA, é
    dividido por igual entre as regiões que não estão no teto. `dado`: regiões com a produção vinda
    de outro modelo, que não entram na divisão."""
    no_teto = {
        r
        for r in d.oferta
        if (1 + cresc) * mem.gas.get(r, 0.0) > teto.get(r, 0.0)
        or r in mem.gas_no_teto
        or r == "sup_EUR"
        or r in dado
    }
    livre = None
    if len([r for r in no_teto if r != EUA]) > 0.9 * (len(d.oferta) - 1) or "sup_RUS" in no_teto:
        livre = "sup_MID_nOPEC"
    total = sum(mem.gas.values())
    if cresc > 0:
        n = len(d.oferta) - 2 - len(no_teto - {EUA}) + (1 if livre else 0)
        passo = total * cresc / max(n, 1)
        alvo = {r: mem.gas[r] + (0.0 if r in no_teto else passo) for r in d.oferta}
    else:
        passo = total * cresc / len(d.oferta)
        alvo = {r: mem.gas[r] + passo for r in d.oferta}
    faixas = {}
    for r in d.oferta:
        if r in (EUA, livre):
            continue
        if r in no_teto:
            q = mem.gas[r] * (1 - (0.01 if r == "sup_EUR" else 0.0))
            faixas[r] = (q, q)
        elif r != "sup_RUS":
            baixo = 0.005 if r in ("sup_CHI", "sup_MID_nOPEC", "sup_IND") else 0.015
            faixas[r] = (alvo[r] * (1 - baixo), alvo[r] * 1.02)
    return faixas, no_teto


def faixa_petroleo(d: Dados, r: str, antes: float, teto: float, cresc: float | None):
    """WHM-8: piso e tetos da produção de petróleo da região, a partir da do ano anterior."""
    no_teto = False
    if cresc is not None:
        aperto = 0.05 if antes < teto * (cresc + 0.8) else 0.01
        no_teto = (1 + cresc + aperto) * antes > teto and r != "sup_EUR"
    baixo, alto = (0.999, 1.0) if no_teto else (0.99, 1.05)
    return baixo * antes, alto * antes, max(teto, 0.99 * antes)


@dataclass
class Numeros:
    """O que muda no problema de um ano quando mudam a demanda, o Brent ou o Brasil.

    `valores`: os parâmetros do modelo, pelo nome. `faixas`: regiões com faixa de produção de gás
    (WHM-9), que decidem que restrições existem."""

    valores: dict[str, float]
    faixas: frozenset[str]
    gas_no_teto: set[str]


def numeros_do_ano(
    d: Dados,
    e: Entradas,
    ano: int,
    mem: Memoria,
    dem: dict[tuple[str, str], float],
    cresc_gas: float,
    cresc_petroleo: float | None,
    calibracao: bool,
) -> Numeros:
    n: dict[str, float] = {}
    brent = float(e.brent[ano])

    # custos (WHM-2 e WHM-12)
    for r in d.oferta:
        for c in (*PETROLEO, "natgas"):
            n[f"fob {r} {c}"] = preco_oferta(d, e, ano, r, c)
    n["fob lgn"] = brent * 0.6  # custo do LGN: não muda a escolha, só o nível
    n["custo de armazenar"] = brent + 100

    # demanda (WHM-3)
    for r in d.demanda:
        for c in (*PRODUTOS, "natgas"):
            if c == "resid_loS":
                v = dem[r, "resid"] * BAIXO_ENXOFRE
            elif c == "resid_hiS":
                v = dem[r, "resid"] * (1 - BAIXO_ENXOFRE)
            else:
                v = dem[r, c]
            n[f"demanda {r} {c}"] = v
    for r in OCEANIA_E_ASIA:
        n[f"demanda {r} resid"] = dem[r, "resid"]

    # refino do Brasil (WHM-23) e dos EUA
    refino_brz = (e.refino_brasil or {}).get(ano)
    if refino_brz:
        n["brasil petroleo nacional"] = refino_brz.petroleo_nacional
        n["brasil petroleo importado"] = refino_brz.petroleo_importado
        for g, exportado in refino_brz.exportacao.items():
            n[f"brasil exportacao {g}"] = exportado
            n[f"brasil importacao {g}"] = refino_brz.importacao[g]
    x = e.consumo_refino_eua.loc[ano]
    n["gas do refino EUA"] = float(e.consumo_refino_eua.gas[ano])
    n["coque e gas EUA"] = float(x.coque + x.gas_combustivel)
    n["ganho EUA"] = float(e.ganho_refino.loc["USA", ano])

    # petróleo (WHM-1 e WHM-8)
    steo = e.petroleo_steo
    brasil = (e.brasil or {}).get(ano)  # WHM-17
    for r in d.oferta:
        for c in PETROLEO:
            if r == EUA:
                tem = (r, c) in e.petroleo.index
                n[f"petroleo {r} {c}"] = float(e.petroleo.loc[(r, c), ano]) if tem else 0.0
            elif (r, c) in d.curva:
                n[f"teto {r} {c}"] = teto_ao_preco(d.curva[r, c], brent)
        if r == EUA:
            continue
        if ano <= 2024:
            n[f"steo {r}"] = float(steo.loc[r, ano])
        if ano > 2022 and r in mem.petroleo:
            fim = list(range(2022, e.ate_steo + 1))
            teto = max(d.max_petroleo[r], float(steo.loc[r, fim].max()))
            piso, alto, maximo = faixa_petroleo(d, r, mem.petroleo[r], teto, cresc_petroleo)
            n[f"petroleo piso {r}"], n[f"petroleo alto {r}"] = piso, alto
            n[f"petroleo maximo {r}"] = maximo

    # gás e LGN (WHM-9 e WHM-10)
    n["gas EUA"] = float(e.gas.loc["USA", ano] - e.perdas_gas_eua[ano])
    n["lgn EUA"] = float(e.lgn.loc["USA", ano])
    faixas: dict[str, tuple[float, float]] = {}
    no_teto_gas: set[str] = set()
    if ano > 2022:
        teto_gas = {r: max(d.max_gas[r], float(e.gas_hist[r])) for r in d.oferta}
        dado = frozenset([BRASIL]) if brasil else frozenset()
        faixas, no_teto_gas = alvos_gas(d, ano, mem, cresc_gas, teto_gas, dado)
        no_teto_gas -= dado
        if brasil:
            faixas[BRASIL] = (brasil[1], brasil[1])
    if brasil:
        n["petroleo do Brasil"] = brasil[0]
    for r, (piso, alto) in faixas.items():
        n[f"gas piso {r}"], n[f"gas alto {r}"] = piso, alto
    for r in d.oferta:
        if r == EUA:
            continue
        n[f"teto {r} natgas"] = teto_ao_preco(d.curva[r, "natgas"], float(e.brent_gas[ano]))
        if ano <= 2022:
            n[f"arrendamento {r}"] = float(e.perda_arrendamento[r])
            n[f"gas piso {r}"] = 0.95 * float(e.gas_hist[r])
            n[f"gas alto {r}"] = 1.05 * float(e.gas_hist[r])
    return Numeros(n, frozenset(faixas), no_teto_gas)


class ProblemaAno:
    """O LP do WHAM de um ano. A montagem depende do ano, do que o ano anterior deixou (`mem`) e
    das regiões com faixa de gás; o resto são parâmetros, que `resolver` troca sem montar de novo.
    """

    def __init__(
        self,
        d: Dados,
        e: Entradas,
        ano: int,
        mem: Memoria,
        n: Numeros,
        calibracao: bool,
        quente: bool = False,
    ):
        self.mem, self.chave = mem, self.estrutura(e, ano, n, calibracao)
        self.quente = quente
        self.montar(d, e, ano, mem, n, calibracao)

    @staticmethod
    def estrutura(e: Entradas, ano: int, n: Numeros, calibracao: bool) -> tuple:
        """O que, além de `mem`, decide que variáveis e restrições existem."""
        return (
            ano,
            n.faixas,
            calibracao,
            e.ate_steo,
            e.gas_refino_brasil_na_demanda,
            bool((e.brasil or {}).get(ano)),
            bool((e.refino_brasil or {}).get(ano)),
            frozenset(n.valores),
        )

    def serve(self, e: Entradas, ano: int, mem: Memoria, n: Numeros, calibracao: bool) -> bool:
        return self.mem is mem and self.chave == self.estrutura(e, ano, n, calibracao)

    def resolver(self, n: Numeros) -> None:
        """Troca os números e resolve; `fluxos`, `processos`, `armazenado` e `folgas` ficam com o
        resultado."""
        if n is not self.numeros:
            self.numeros = n
            for k, p in self.parametros.items():
                p.set_value(n.valores[k])
            self.problema.atualizar()
        x, _ = self.problema.otimo()
        self.fluxos, self.processos, self.armazenado, self.folgas = (
            dict(zip(nomes, x[onde].tolist(), strict=True)) for nomes, onde in self.leitura
        )

    def montar(
        self, d: Dados, e: Entradas, ano: int, mem: Memoria, n: Numeros, calibracao: bool
    ) -> None:
        m = pyo.ConcreteModel()
        nomes = sorted(n.valores)
        m.n = pyo.Param(nomes, initialize=n.valores, within=pyo.Reals, mutable=True)
        num = m.n
        arcos = [
            k for k in d.arcos if k[2] not in PETROLEO or (k[0], k[2]) in d.permitido or k[0] == EUA
        ]
        if ano > 2022:  # embargo ao petróleo russo e gás de terceiros na Rússia
            arcos = [
                k
                for k in arcos
                if not (k[0] == "sup_RUS" and k[1] in ("ref_EUR", "ref_USA") and k[2] in PETROLEO)
            ]
        arcos = [
            k
            for k in arcos
            if not (
                k[2] == "natgas"
                and k[1] in ("ref_RUS", "dem_RUS")
                and k[0] not in ("sup_RUS", "sup_URA_ASIA")
            )
        ]
        m.Q = pyo.Var(range(len(arcos)), within=pyo.NonNegativeReals)
        linhas = [(i, k) for i, a in enumerate(arcos) for k in d.arcos_duto.get(a, [])]
        m.L = pyo.Var(linhas, within=pyo.NonNegativeReals)
        procs = [(r, *p) for r in d.refino for p in d.processos]
        m.U = pyo.Var(range(len(procs)), within=pyo.NonNegativeReals)
        m.S = pyo.Var(d.refino, PRODUTOS, within=pyo.NonNegativeReals)
        m.c = pyo.ConstraintList()
        m.F = pyo.VarList(within=pyo.NonNegativeReals)
        folga: dict[str, pyo.Var] = {}
        custo_folga = []

        def nova_folga(nome: str, peso: float = 1.0):
            v = m.F.add()
            folga[nome] = v
            custo_folga.append(peso * PENALIDADE * v)
            return v

        sai, entra = defaultdict(list), defaultdict(list)
        for i, (a, b, c, _) in enumerate(arcos):
            sai[a, c].append(i)
            entra[b, c].append(i)

        def q(ids):
            return sum(m.Q[i] for i in ids) if ids else 0.0

        do_refino = defaultdict(list)
        for j, p in enumerate(procs):
            do_refino[p[0]].append((j, d.processos[p[1:]]))

        def carga(r, c=None):
            return sum(
                m.U[j] * (sum(p["carga"].values()) if c is None else p["carga"].get(c, 0.0))
                for j, p in do_refino[r]
            )

        def rend(r, nome):
            return sum(m.U[j] * p["rend"].get(nome, 0.0) for j, p in do_refino[r])

        # --- demanda (WHM-3)
        for r in d.demanda:
            for c in (*PRODUTOS, "natgas"):
                ids = entra[r, c] + (entra[r, "ngpl"] if c == "lpg_rf" else [])
                falta = nova_folga(f"falta {r} {c}")
                m.c.add(q(ids) + falta == num[f"demanda {r} {c}"])

        # --- refino (WHM-4 a WHM-7)
        refino_brz = (e.refino_brasil or {}).get(ano)  # WHM-23
        if refino_brz:

            def igual(ids, valor, nome: str) -> None:
                mais, menos = nova_folga(f"brasil + {nome}"), nova_folga(f"brasil - {nome}")
                m.c.add(q(ids) + mais - menos == valor)

            cru = [i for c in PETROLEO for i in entra[REFINO_BRZ, c]]
            nacional = [i for i in cru if arcos[i][0] == BRASIL]
            igual(nacional, num["brasil petroleo nacional"], "petroleo nacional")
            importado = [i for i in cru if arcos[i][0] != BRASIL]
            igual(importado, num["brasil petroleo importado"], "petroleo")
            for g in refino_brz.exportacao:
                cs = ("resid_loS", "resid_hiS") if g == "resid" else (g,)
                fora = [i for c in cs for i in sai[REFINO_BRZ, c] if arcos[i][1] != DEMANDA_BRZ]
                igual(fora, num[f"brasil exportacao {g}"], f"exportacao {g}")
                cs = (*cs, "ngpl") if g == "lpg_rf" else cs
                vem = [i for c in cs for i in entra[DEMANDA_BRZ, c]]
                vem = [i for i in vem if arcos[i][0] not in (REFINO_BRZ, BRASIL)]
                igual(vem, num[f"brasil importacao {g}"], f"importacao {g}")
            m.c.add(q([i for i in sai[BRASIL, "ngpl"] if arcos[i][1] != DEMANDA_BRZ]) == 0)
            m.c.add(q(entra[REFINO_BRZ, "natgas"]) == 0)
            m.c.add(sum(m.U[j] for j, _ in do_refino[REFINO_BRZ]) == 0)
            m.c.add(sum(m.S[REFINO_BRZ, c] for c in PRODUTOS) == 0)
        cap = {
            r: d.capacidade_refino[r] + d.expansao[r] * mem.expansoes.get(r, 0) for r in d.refino
        }
        for r in d.refino:
            if r == REFINO_BRZ and refino_brz:
                continue
            for c in PETROLEO:
                m.c.add(q(entra[r, c]) == carga(r, c))
            m.c.add(carga(r) <= 0.93 * cap[r])
            baixo = 0.5
            if ano > 2022 and r in mem.utilizacao:
                baixo = max(baixo, mem.utilizacao[r] - 0.04)
                alto = mem.utilizacao[r] + 0.025
                m.c.add(carga(r) <= alto * cap[r] + nova_folga(f"utilizacao acima {r}"))
            m.c.add(carga(r) + nova_folga(f"utilizacao abaixo {r}") >= baixo * cap[r])
            for nome, c in MAPA_RENDIMENTO.items():
                m.c.add(q(sai[r, c]) + m.S[r, c] == rend(r, nome))
            for u, razao in RAZAO_UNIDADE.items():
                k = d.capacidade_unidade.get((r, u, min(max(ano, 2022), 2050)), 0.0)
                k += (
                    d.expansao[r]
                    * mem.expansoes.get(r, 0)
                    * (0.168 if (r, u) == ("ref_USA", "Coker") else razao)
                )
                m.c.add(
                    sum(m.U[j] * p.get("unid", {}).get(u, 0.0) for j, p in do_refino[r])
                    <= k + nova_folga(f"unidade {u} {r}", 0.02)
                )
            gas_refino = sum(m.U[j] * p.get("ref_gas", 0.0) * 1e6 for j, p in do_refino[r])
            if r == "ref_USA":
                m.c.add(q(entra[r, "natgas"]) == num["gas do refino EUA"])
            elif r == "ref_BRZ" and e.gas_refino_brasil_na_demanda:
                m.c.add(q(entra[r, "natgas"]) == 0)
            else:
                m.c.add(q(entra[r, "natgas"]) == gas_refino)

        # ganho de volume nos EUA (AEO) e no resto do mundo
        ganho = (
            sum(rend("ref_USA", n) for n in MAPA_RENDIMENTO)
            + rend("ref_USA", "Petcoke") * BARRIL_POR_TONELADA_COQUE
            + num["coque e gas EUA"]
            - carga("ref_USA")
        )
        mais, menos = nova_folga("ganho EUA +", 0.05), nova_folga("ganho EUA -", 0.05)
        m.c.add(ganho + menos - mais == num["ganho EUA"])

        # --- petróleo (WHM-1 e WHM-8)
        brasil = (e.brasil or {}).get(ano)  # WHM-17
        for r in d.oferta:
            total = q([i for c in PETROLEO for i in sai[r, c]])
            if r == EUA:
                for c in PETROLEO:
                    m.c.add(q(sai[r, c]) == num[f"petroleo {r} {c}"])
                continue
            for c in PETROLEO:
                if sai[r, c]:
                    m.c.add(q(sai[r, c]) <= num[f"teto {r} {c}"])
            if ano <= 2024 and (e.ate_steo == 2024 or calibracao):
                m.c.add(total + nova_folga(f"petroleo {r}") == num[f"steo {r}"])
                continue
            if ano == 2022:  # casos de preço: só 2022 segue o STEO, com 2% de margem
                m.c.add(total + nova_folga(f"petroleo {r}") >= 0.98 * num[f"steo {r}"])
                if r != "sup_SKO":
                    m.c.add(total <= 1.02 * num[f"steo {r}"])
                continue
            if r == "sup_SKO":
                continue
            if r == BRASIL and brasil:
                mais, menos = nova_folga("petroleo + Brasil"), nova_folga("petroleo - Brasil")
                m.c.add(total + mais - menos == num["petroleo do Brasil"])
                continue
            if r != "sup_MID_OPEC":
                m.c.add(total + nova_folga(f"petroleo abaixo {r}") >= num[f"petroleo piso {r}"])
                m.c.add(total <= num[f"petroleo alto {r}"])
                m.c.add(total <= num[f"petroleo maximo {r}"])

        # --- gás e LGN (WHM-9 e WHM-10)
        if ano > 2022 and brasil:
            # o Brasil não tem liquefação nem duto de exportação de gás em uso
            m.c.add(q([i for i in sai[BRASIL, "natgas"] if arcos[i][3] != "domestic"]) == 0)
        for r in d.oferta:
            prod = q(sai[r, "natgas"])
            lgn = q(sai[r, "ngpl"])
            if r == EUA:
                m.c.add(prod + nova_folga("gas EUA", 0.1) == num["gas EUA"])
                m.c.add(lgn <= num["lgn EUA"])
                continue
            m.c.add(prod <= num[f"teto {r} natgas"])
            m.c.add(lgn <= prod * d.lgn.get(r, 0.0))
            if ano == 2022 and r in GAS_2022 and not calibracao:
                pr, liq = d.perdas["duto"][r], d.perdas["liquefacao"][r]
                al = num[f"arrendamento {r}"]
                duto = q([i for i in sai[r, "natgas"] if arcos[i][3] == "p_gas"])
                navio = q([i for i in sai[r, "natgas"] if arcos[i][3] == "ship_lng"])
                a, b = nova_folga(f"gas + {r}", 0.1), nova_folga(f"gas - {r}", 0.1)
                m.c.add(prod * (1 + al) + duto * pr + navio * (1 - al) * liq + a - b == GAS_2022[r])
            elif ano <= 2022:
                a, b = nova_folga(f"gas + {r}", 0.1), nova_folga(f"gas - {r}", 0.1)
                m.c.add(prod + a >= num[f"gas piso {r}"])
                m.c.add(prod - b <= num[f"gas alto {r}"])
            elif r in n.faixas:
                a, b = nova_folga(f"gas + {r}", 0.1), nova_folga(f"gas - {r}", 0.1)
                m.c.add(prod + a >= num[f"gas piso {r}"])
                m.c.add(prod - b <= num[f"gas alto {r}"])
        russia = [i for i in sai["sup_RUS", "natgas"] if arcos[i][1] not in ("dem_RUS", "ref_RUS")]
        volta = [i for i in sai["sup_URA_ASIA", "natgas"] if arcos[i][1] in ("dem_RUS", "ref_RUS")]
        m.c.add(q(russia) - q(volta) <= SALDO_GAS_RUSSIA)

        # --- logística (WHM-11)
        por_linha = defaultdict(list)
        por_arco = defaultdict(list)
        for i, k in linhas:
            por_linha[k, arcos[i][3]].append((i, k))
            por_arco[i].append((i, k))
        for i, ks in por_arco.items():
            m.c.add(sum(m.L[k] for k in ks) == m.Q[i])
        for (k, modo), ks in por_linha.items():
            m.c.add(sum(m.L[x] for x in ks) <= d.capacidade_duto.get((k, modo), 0.0))
        if ano > 2022 and not calibracao:
            for i, k in enumerate(arcos):
                if refino_brz and (k[0] == REFINO_BRZ or k[1] == DEMANDA_BRZ):
                    continue  # o comércio do Brasil já vem dado
                antes = mem.fluxo.get(k, 0.0)
                if k[2] in PRODUTOS and antes > 1e-6:
                    m.c.add(m.Q[i] <= 1.5 * antes + nova_folga(f"rota acima {i}", 0.05))
                    m.c.add(m.Q[i] + nova_folga(f"rota abaixo {i}", 0.05) >= 0.6 * antes)
        asia, oceano = OCEANIA_E_ASIA
        for c in (*PRODUTOS, "natgas"):
            nome = "resid" if c.startswith("resid") else c
            v = {r: num[f"demanda {r} {nome}"] for r in (asia, oceano)}
            ids = {
                r: [
                    i for i in entra[r, c] if arcos[i][0] == "sup_OAS" and arcos[i][3] == "domestic"
                ]
                for r in v
            }
            if ids[asia] and ids[oceano]:
                m.c.add(q(ids[asia]) * v[oceano] == q(ids[oceano]) * v[asia])

        # --- custo (WHM-12)
        custo = 0.0
        for i, k in enumerate(arcos):
            a, _, c, _ = k
            if c in (*PETROLEO, "natgas") and a in d.oferta:
                fob = num[f"fob {a} {c}"]
            else:
                fob = num["fob lgn"] if c == "ngpl" else 0.0
            custo += m.Q[i] * (d.arcos[k] + fob)
        custo += sum(m.U[j] * d.processos[p[1:]].get("catchem", 0.0) for j, p in enumerate(procs))
        custo += sum(m.S[r, c] * num["custo de armazenar"] for r in d.refino for c in PRODUTOS)
        m.obj = pyo.Objective(expr=custo + sum(custo_folga))
        self.capacidade = cap
        self.numeros = n
        self.parametros = {k: num[k] for k in nomes}
        self.problema = Problema(m, self.quente)
        estoque = [(r, c) for r in d.refino for c in PRODUTOS]
        self.leitura = [
            (nomes, self.problema.posicoes(variaveis))
            for nomes, variaveis in (
                (arcos, [m.Q[i] for i in range(len(arcos))]),
                (procs, [m.U[j] for j in range(len(procs))]),
                (estoque, [m.S[k] for k in estoque]),
                (list(folga), list(folga.values())),
            )
        ]


def resolver_ano(
    d: Dados,
    e: Entradas,
    ano: int,
    mem: Memoria,
    dem: dict[tuple[str, str], float],
    cresc_gas: float,
    cresc_petroleo: float | None,
    calibracao: bool = False,
    guardado: ProblemaAno | None = None,
    quente: bool = False,
) -> tuple[Resultado, ProblemaAno]:
    """Um ano do WHAM. `cresc_petroleo`: variação da produção mundial na primeira passada; None na
    própria primeira passada. `calibracao`: 2021, com a produção de petróleo da história.
    `guardado`: problema já montado, reaproveitado se for do mesmo ano, com a mesma memória.
    `quente`: ver `Problema`."""
    n = numeros_do_ano(d, e, ano, mem, dem, cresc_gas, cresc_petroleo, calibracao)
    if guardado is None or not guardado.serve(e, ano, mem, n, calibracao):
        guardado = ProblemaAno(d, e, ano, mem, n, calibracao, quente)
    p = guardado
    p.resolver(n)
    refino_brz = (e.refino_brasil or {}).get(ano)
    cap = p.capacidade

    fluxo = {k: x for k, x in p.fluxos.items() if x > 1e-7}
    processo = {k: x for k, x in p.processos.items() if x > 1e-9}
    nova = Memoria(fluxo=fluxo, gas_no_teto=set(n.gas_no_teto))
    for r in d.oferta:
        nova.petroleo[r] = sum(x for k, x in fluxo.items() if k[0] == r and k[2] in PETROLEO)
        nova.gas[r] = sum(x for k, x in fluxo.items() if k[0] == r and k[2] == "natgas")
    nova.total_petroleo = sum(nova.petroleo.values())
    for r in d.refino:
        if r == REFINO_BRZ and refino_brz:
            nova.utilizacao[r] = mem.utilizacao.get(r, 0.0)
            nova.expansoes[r] = mem.expansoes.get(r, 0)
            continue
        x = sum(
            u * sum(d.processos[k[1:]]["carga"].values()) for k, u in processo.items() if k[0] == r
        )
        nova.utilizacao[r] = x / cap[r]
        nova.expansoes[r] = mem.expansoes.get(r, 0) + (1 if x / cap[r] >= 0.9299 else 0)
    res = Resultado(
        ano=ano,
        fluxo=fluxo,
        processo=processo,
        armazenado={k: x for k, x in p.armazenado.items() if x > 1e-7},
        folgas={k: x for k, x in p.folgas.items() if x > 1e-6},
        memoria=nova,
    )
    return res, p


def repartir_demanda(
    e: Entradas, ieo: dict[tuple[str, str], float]
) -> dict[tuple[str, str], float]:
    """Das regiões do IEO às de demanda do WHAM, pela parcela do PIB."""
    produtos = {c for _, c in ieo}
    return {(r, c): ieo[i, c] * p for r, (i, p) in e.parcela.items() for c in produtos}


def demanda_do_ano(e: Entradas, ano: int) -> dict[tuple[str, str], float]:
    x = e.demanda[e.demanda.ano == ano]
    ieo = dict(zip(zip(x.ieo, x.produto, strict=True), x.valor, strict=True))
    return repartir_demanda(e, ieo)


@dataclass
class Passadas:
    """As duas passadas da EIA num ano. A primeira dá só a variação da produção mundial de
    petróleo, que a segunda usa para saber que região está no teto."""

    primeira: Memoria
    resultado: Resultado
    gas: float  # consumo mundial de gás menos a produção dos EUA


@dataclass
class Problemas:
    """Os LPs das duas passadas de um ano, guardados por quem resolve o mesmo ano várias vezes: o
    ano é montado uma vez, e depois só os números mudam. `quente`: ver `Problema`."""

    quente: bool = False
    passadas: dict[int, ProblemaAno] = field(default_factory=dict)


def resolver_passadas(
    d: Dados,
    e: Entradas,
    ano: int,
    dem: dict[tuple[str, str], float],
    antes: Passadas | None,
    problemas: Problemas | None = None,
) -> Passadas:
    problemas = problemas or Problemas()
    eua = float(e.gas.loc["USA", ano] - e.perdas_gas_eua[ano])
    gas = sum(v for (_, c), v in dem.items() if c == "natgas") - eua
    cresc_gas = gas / antes.gas - 1 if antes else 0.0

    def passada(k: int, mem: Memoria, cresc: float | None) -> Resultado:
        res, problemas.passadas[k] = resolver_ano(
            d,
            e,
            ano,
            mem,
            dem,
            cresc_gas,
            cresc,
            guardado=problemas.passadas.get(k),
            quente=problemas.quente,
        )
        return res

    p1 = passada(1, antes.primeira if antes else Memoria(), None)
    cresc = p1.memoria.total_petroleo / antes.primeira.total_petroleo - 1 if antes else None
    p2 = passada(2, antes.resultado.memoria if antes else Memoria(), cresc)
    return Passadas(p1.memoria, p2, gas)


def rodar(d: Dados, e: Entradas, anos: list[int]) -> dict[int, Resultado]:
    antes, saida = None, {}
    for ano in anos:
        antes = resolver_passadas(d, e, ano, demanda_do_ano(e, ano), antes)
        saida[ano] = antes.resultado
    return saida


def producao(res: dict[int, Resultado], produtos: tuple[str, ...]) -> pd.DataFrame:
    linhas = [
        (k[0], a, x)
        for a, r in res.items()
        for k, x in r.fluxo.items()
        if k[2] in produtos and k[0].startswith("sup_")
    ]
    t = pd.DataFrame(linhas, columns=["regiao", "ano", "valor"])
    return t.pivot_table(index="regiao", columns="ano", values="valor", aggfunc="sum").fillna(0.0)


# --- preços e balanços ----------------------------------------------------------------------


def precos_atacado(d: Dados, e: Entradas, res: Resultado) -> dict[tuple[str, str], float]:
    """WHM-13: preço no atacado antes do ajuste regional. O custo total de cada região de refino é
    dividido pelos produtos que ela entrega, sem distinguir produto, e soma-se o frete. Gás: preço
    na oferta mais frete, pela média dos fornecedores."""
    custo: dict[str, float] = defaultdict(float)
    entregue: dict[str, float] = defaultdict(float)
    for (a, b, c, m), x in res.fluxo.items():
        if b in d.refino:
            custo[b] += x * (preco_oferta(d, e, res.ano, a, c) + d.arcos[a, b, c, m])
        elif a in d.refino:
            entregue[a] += x
    for p, u in res.processo.items():
        custo[p[0]] += u * d.processos[p[1:]].get("catchem", 0.0)
    porta = {r: custo[r] / entregue[r] for r in d.refino if entregue[r] > 0}
    lgn = sum(porta.values()) / len(porta)
    num: dict[tuple[str, str], float] = defaultdict(float)
    den: dict[tuple[str, str], float] = defaultdict(float)
    for (a, b, c, m), x in res.fluxo.items():
        if b not in d.demanda:
            continue
        frete = d.arcos[a, b, c, m]
        if c == "natgas":
            p, k = preco_oferta(d, e, res.ano, a, c), (b, c)
        elif c == "ngpl":
            p, k = lgn, (b, "lpg_rf")
        else:
            p, k = porta[a], (b, c)
        num[k] += x * (p + frete)
        den[k] += x
    return {k: num[k] / den[k] for k in num}


def ajuste_precos(
    d: Dados, e: Entradas, gas_2021: dict[str, float]
) -> dict[tuple[str, str], float]:
    """WHM-14: diferença entre os preços de 2021 observados e os do modelo no mesmo ano."""
    ano = 2021
    res, _ = resolver_ano(d, e, ano, Memoria(), demanda_do_ano(e, ano), 0.0, None, calibracao=True)
    base = precos_atacado(d, e, res)
    aj = {k: v - base[k] for k, v in d.precos_calibracao.items() if k[1] != "natgas" and k in base}
    for r, p in gas_2021.items():
        if (r, "natgas") in base and r not in ("dem_USA", "dem_MXC"):
            aj[r, "natgas"] = p - base[r, "natgas"]
    return aj


def precos_finais(d: Dados, atacado: dict, ajuste: dict) -> dict[tuple[str, str], float]:
    """Preço ao consumidor do transporte (líquidos, US$/b) e no atacado (gás, milhões de US$/Bcf).
    Produto sem preço observado usa o ajuste da gasolina e o diferencial da EIA para ela."""
    fim = {}
    for (r, c), p in atacado.items():
        if (r, c) in ajuste:
            fim[r, c] = p + ajuste[r, c]
        elif c == "natgas":
            fim[r, c] = p
        else:
            extra = 0.0 if c == "distillate" else d.diferencial_gasolina.get(c, 0.0)
            fim[r, c] = p + ajuste.get((r, "gasoline"), 0.0) + extra
    return fim


def gas_total(d: Dados, e: Entradas, res: Resultado) -> dict[str, float]:
    """Produção de gás com as perdas (WHM-15), Bcf/d: o que o restart chama de svngas."""
    tot: dict[str, float] = defaultdict(float)
    for (a, b, c, m), x in res.fluxo.items():
        if c != "natgas":
            continue
        perda = float(e.perda_arrendamento[a])
        if m == "ship_lng":
            perda += d.perdas["liquefacao"][a] + d.perdas["regas"].get(b, 0.0)
        elif m == "p_gas":
            perda += d.perdas["duto"][a]
        tot[a] += x * (1 + perda)
    tot[EUA] = float(e.gas.loc["USA", res.ano])
    return dict(tot)


def margem_refino_mundial(d: Dados, e: Entradas, res: Resultado, fora: str) -> float:
    """WHM-18: o que o refino do mundo soma ao custo do petróleo e do gás na oferta (frete até a
    refinaria e catalisadores), por barril entregue, em US$ de 2015. `fora`: região de refino que
    não conta."""
    soma = entregue = 0.0
    for (a, b, c, m), x in res.fluxo.items():
        if b in d.refino and b != fora:
            soma += x * d.arcos[a, b, c, m]
        elif a in d.refino and a != fora:
            entregue += x
    for p, u in res.processo.items():
        if p[0] != fora:
            soma += u * d.processos[p[1:]].get("catchem", 0.0)
    return soma / entregue
