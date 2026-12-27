"""W3: a demanda do resto do mundo calculada por setor, com uma chave só (entrada `w3`).

Desligada (padrão), a demanda é a pronta do IEO2023 e nada daqui roda. Ligada, entram todos os
módulos: edifícios, indústria, transportes, aquecimento distrital, eletricidade, carvão, emissões e
os EUA do AEO2026. Cada módulo parte do IEO2023 no Brent da rodada e calcula o que muda com as
hipóteses; sem hipótese, só os EUA mudam. O Brasil fica fora, porque vem do NEMS-BR.

Os preços de gás, carvão e eletricidade voltam para a demanda dos edifícios.

Equações W3-1 a W3-16 em docs/rastreabilidade/weps_w3.md.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import REGIOES, w3_dados
from .mundo import MT_POR_TONELADA_CURTA, TWH, preco_carvao
from .transportes import ANOS as ANOS_TR
from .transportes import COMBUSTIVEIS as COMB_TR
from .transportes import INICIO, TOMADA, Condutores, Transportes
from .transportes_dados import carregar as carregar_transportes
from .w3_dados import ANO0, COMBUSTIVEIS, FONTES, SETORES, C, S
from .wham_dados import TBTU_POR_BCFD
from .wham_entradas import BCFD_POR_TCF, TBTU_POR_MBD, Entradas

CENARIOS = "dados/parametros/eletricos_mundo.yaml"
AEO = "dados/base/eua/aeo2026.parquet"
GAS_REFERENCIA = "dados/parametros/weps_gas_referencia.parquet"
ANOS_DO_GAS = 3  # a volta do gás usa a média dos três anos anteriores
PRIMEIRO_AEO = 2025
INICIO_PIB = 2026
EUA, BRASIL = REGIOES.index("USA"), REGIOES.index("BRZ")
OPCOES = {"w3": ("desligada", "ligada"), "eua_mundo": ("central", "sem_regras")}
# produto do WHAM: combustíveis e trilhões de Btu por milhão de b/d (gás: por bilhão de pés cúbicos
# por dia), a conversão do próprio WHAM
PRODUTOS = {
    "gasoline": (["mg"], 1906.03),
    "distillate": (["ds"], 2106.05),
    "kerojet": (["jf", "ks"], 2069.55),
    "lpg_rf": (["lg"], 1241.0),
    "resid": (["rs"], 2294.755),
    "pet_other_x": (["op"], 2115.54),
    "pet_seq": (["sp"], 2213.725),
    "petcoke_mktd": (["pc"], 2198.76),
    "natgas": (["ng"], TBTU_POR_BCFD),
}


def opcao(entradas: dict, nome: str) -> str:
    v = str(entradas.get(nome) or OPCOES[nome][0])
    if v not in OPCOES[nome]:
        raise ValueError(f"{nome} deve ser uma de {OPCOES[nome]}: {v}")
    return v


def criar(raiz: Path, entradas: dict) -> W3 | None:
    """A W3 da rodada, ou None se estiver desligada. Hipótese sem a W3 ligada é erro."""
    ligada = opcao(entradas, "w3") == "ligada"
    eua = opcao(entradas, "eua_mundo")
    eletricos = str(entradas.get("eletricos_mundo") or "eia")
    pib = float(entradas.get("pib_mundo") or 0.0)
    if not ligada:
        usadas = [
            n
            for n, sim in (
                ("eua_mundo", eua != OPCOES["eua_mundo"][0]),
                ("eletricos_mundo", eletricos != "eia"),
                ("pib_mundo", pib != 0.0),
            )
            if sim
        ]
        if usadas:
            raise ValueError(f"{', '.join(usadas)}: só com w3: ligada")
        return None
    return W3(raiz, eletricos=eletricos, pib=pib, eua=eua)


def metas(caminho: Path, cenario: str) -> np.ndarray:
    """Parcela dos carros de tomada nas vendas de particulares, por ano e região: reta no logito
    entre os anos informados e NaN fora deles."""
    out = np.full((ANOS_TR, len(REGIOES)), np.nan)
    if cenario == "eia":
        return out
    tab = yaml.safe_load(caminho.read_text("utf-8"))
    if cenario not in tab["cenarios"]:
        raise ValueError(
            f"eletricos_mundo deve ser eia ou um de {list(tab['cenarios'])}: {cenario}"
        )
    pontos = {r: dict(v) for r, v in tab["observado"].items()}
    for r, v in tab["cenarios"][cenario]["parcelas"].items():
        pontos[r] = pontos.get(r, {}) | v
    for r, v in pontos.items():
        anos = sorted(v)
        logito = [np.log(v[a] / (1 - v[a])) for a in anos]
        for a in range(anos[0], anos[-1] + 1):
            x = np.interp(a, anos, logito)
            out[a - INICIO, REGIOES.index(r)] = 1 / (1 + np.exp(-x))
    return out


def dividir(a: np.ndarray, b: np.ndarray, vazio: float = 0.0) -> np.ndarray:
    return np.where(b != 0, a / np.where(b != 0, b, 1.0), vazio)


@dataclass
class Ano:
    """Resultado de um ano; consumo em trilhões de Btu, combustível × setor × região."""

    base: np.ndarray  # IEO2023, no Brent da rodada
    consumo: np.ndarray
    geracao: np.ndarray  # TWh, fonte × região
    carvao: np.ndarray  # milhões de t: consumo, produção, importação e exportação × região
    emissoes: np.ndarray  # MtCO2, combustível × setor × região
    fatores: dict[str, np.ndarray]  # efeito dos preços nos edifícios: setor (rs, cm) × região
    ln_carvao: float  # variação da demanda mundial de carvão, que move o preço (W3-14)


class Crescimento:
    """Respostas à atividade que não dependem do Brent: razão entre a hipótese e a referência."""

    def __init__(self, dados: dict[str, np.ndarray], coef: dict, atividade: dict[str, np.ndarray]):
        """`atividade`: razões região × ano de renda por habitante, serviços, PIB e, por setor da
        indústria, produção."""
        nr, ny = dados["R_pib"].shape
        self.edificios = np.ones((len(COMBUSTIVEIS), 2, nr, ny))
        for s, (sec, x) in enumerate((("rs", "renda_pc"), ("cm", "servicos"))):
            ln = np.log(atividade[x])
            for f, por_regiao in coef[sec]["coeficientes"].items():
                a = np.array([por_regiao[r]["elasticidade_atividade"] for r in REGIOES])
                d = np.array([por_regiao[r]["defasagem_atividade"] for r in REGIOES])
                acum = np.zeros(nr)
                for t in range(1, ny):  # W3-1: a recursão da W1, em diferença
                    acum = a * ln[:, t] + d * acum
                    if f in C:
                        self.edificios[C[f], s, :, t] = np.exp(acum)
        # W3-2: a energia de cada setor da indústria segue a produção dele; o refino é do WHAM
        q = dados["R_consumo_ind"]
        r = atividade["producao"].copy()
        r[list(dados["R_setores_ind"]).index(w3_dados.REFINO)] = 1.0
        self.industria = dividir((q * r).sum(1), q.sum(1), 1.0)
        # W3-3: aviação e navegação internacional pela elasticidade ao PIB dos casos da EIA
        alto, baixo = dados["HM_fora"].sum(1), dados["LM_fora"].sum(1)
        with np.errstate(all="ignore"):
            e = np.log(alto / baixo) / np.log(dados["HM_pib"] / dados["LM_pib"])
        e = np.where(np.isfinite(e), np.clip(e, 0.0, 3.0), 0.0)
        self.fora = atividade["pib"] ** e


class Eletricidade:
    """W3-5: geração e combustível das usinas pela resposta marginal do modelo da EIA, tirada dos
    casos de PIB alto e baixo: Δ de cada fonte por TWh a mais de demanda, por região e ano."""

    def __init__(self, dados: dict[str, np.ndarray]):
        def demanda(c: str) -> np.ndarray:
            return np.delete(dados[f"{c}_consumo"][C["el"]], [S["dh"], S["pg"]], 0).sum(0) / TWH

        d = demanda("HM") - demanda("LM")
        self.geracao = dividir(dados["HM_geracao"] - dados["LM_geracao"], d)
        pg = S["pg"]
        self.combustivel = dividir(dados["HM_consumo"][:, pg] - dados["LM_consumo"][:, pg], d)

    def resolver(self, t: int, delta: np.ndarray, ger: np.ndarray, comb: np.ndarray):
        """`delta`: TWh a mais por região. Devolve geração e consumo das usinas."""
        nova = ger + self.geracao[:, :, t] * delta
        # o que passaria de zero sai das outras fontes que ainda têm espaço
        falta = np.minimum(nova, 0.0).sum(0)
        nova = np.maximum(nova, 0.0)
        nova = nova * (1 + dividir(falta, nova.sum(0)))
        return nova, np.maximum(comb + self.combustivel[:, :, t] * delta, 0.0)


class Precos:
    """W3-13 a W3-16: a volta dos preços de gás, carvão e eletricidade para os edifícios, com as
    elasticidades da EIA. Nos outros setores, a própria EIA quase não responde a preço."""

    def __init__(self, dados: dict[str, np.ndarray], coef: dict, casos: tuple = ("HM", "LM")):
        """`casos`: os do IEO2023 de onde sai a resposta dos preços de carvão e eletricidade."""

        def beta(f: str, s: str) -> list[float]:
            return [coef[s]["coeficientes"][f][r]["elasticidade_preco"] for r in REGIOES]

        self.dados = dados
        # combustível × setor (rs, cm) × região
        self.beta = np.array([[beta(f, s) for s in ("rs", "cm")] for f in w3_dados.PRECOS])
        # W3-14: Δln preço = k · Δln demanda (carvão: a do mundo; eletricidade: a da região)
        self.k = np.zeros_like(self.beta)
        xy, xx = np.zeros_like(self.beta), np.zeros_like(self.beta)
        for c in casos:
            for i, f in enumerate(w3_dados.PRECOS[1:], 1):
                d1, d0 = (self.demanda(dados[f"{n}_consumo"], f) for n in (c, "R"))
                x = np.log(d1 / d0)[:, PRIMEIRO_AEO + 1 - ANO0 :]
                p1, p0 = dados[f"{c}_preco"][i], dados["R_preco"][i]
                y = np.log(dividir(p1, p0, 1.0))[..., PRIMEIRO_AEO + 1 - ANO0 :]
                xy[i] += (x * y).sum(-1)
                xx[i] += (x * x).sum(-1)
        self.k = np.clip(dividir(xy, xx), 0.0, 3.0)
        self.gas: dict[int, np.ndarray] = {}  # ano: US$/MMBtu acima da referência, por região

    @staticmethod
    def demanda(q: np.ndarray, f: str) -> np.ndarray:
        """Demanda que move o preço, por região: `q` é combustível × setor × região (× ano)."""
        if f == "cl":
            return np.broadcast_to(q[C["cl"]].sum((0, 1)), q.shape[2:])
        return np.delete(q[C["el"]], [S["dh"], S["pg"]], 0).sum(0)

    def do_gas(self, ano: int) -> np.ndarray:
        """Média da distância nos anos anteriores: evita um laço dentro do ano e suaviza os saltos
        de quando a região troca de fornecedor."""
        x = [self.gas[a] for a in range(ano - ANOS_DO_GAS, ano) if a in self.gas]
        return np.mean(x, 0) if x else np.zeros(len(REGIOES))

    def fator_do_gas(self, delta: np.ndarray, preco: np.ndarray) -> np.ndarray:
        """W3-13: as margens do atacado ao consumidor são fixas, então a diferença passa inteira."""
        ln = np.log(np.maximum(dividir(preco + delta, preco, 1.0), 0.1))
        return np.exp(self.beta[0] * ln)

    def fator(self, f: str, ln_demanda: np.ndarray) -> np.ndarray:
        i = w3_dados.PRECOS.index(f)
        return np.exp(self.beta[i] * self.k[i] * ln_demanda)

    def fator_da_eletricidade(self, q: np.ndarray, antes: np.ndarray) -> np.ndarray:
        """W3-15: preço e demanda do mesmo ano, por ponto fixo. `q` e `antes`: setor × região."""
        finais = np.delete(np.arange(len(SETORES)), [S["dh"], S["pg"]])
        ed = [S["rs"], S["cm"]]
        cheia, base = q[finais].sum(0), antes[finais].sum(0)
        x = np.zeros(len(REGIOES))
        for _ in range(12):  # a resposta é menor que 1: contrai rápido
            total = cheia + (q[ed] * (self.fator("el", x) - 1)).sum(0)
            x = np.log(dividir(total, base, 1.0))
        return self.fator("el", x)


def carvao(consumo_novo: np.ndarray, base: np.ndarray) -> np.ndarray:
    """W3-7: quem importa mantém a parcela importada; os exportadores dividem a variação do comércio
    na proporção do que exportam. `base`: consumo, produção, importação, exportação × região."""
    cons, prod, imp, exp = base
    d = consumo_novo - cons
    d_imp = d * np.clip(dividir(imp, cons), 0.0, 1.0)
    d_exp = d_imp.sum() * dividir(exp, np.full_like(exp, exp.sum()))
    return np.stack(
        [consumo_novo, np.maximum(prod + d - d_imp + d_exp, 0.0), imp + d_imp, exp + d_exp]
    )


class W3:
    def __init__(self, raiz: Path, eletricos: str = "eia", pib: float = 0.0, eua: str = "central"):
        """`pib`: pontos percentuais por ano a mais no PIB do resto do mundo desde 2026."""
        self.dados = w3_dados.carregar(raiz)
        par = yaml.safe_load((raiz / "build/weps/parametros_edificios.yaml").read_text("utf-8"))
        anos = np.array(w3_dados.ANOS)
        razao = (1 + pib / 100) ** np.maximum(anos - INICIO_PIB + 1, 0)
        self.crescimento = np.broadcast_to(razao, self.dados["R_pib"].shape).copy()
        self.crescimento[BRASIL] = 1.0
        x = self.crescimento
        atividade = {"renda_pc": x, "servicos": x, "pib": x}
        atividade["producao"] = np.broadcast_to(x, self.dados["R_producao"].shape)
        self._montar(raiz, par["setores"], atividade, metas(raiz / CENARIOS, eletricos))
        self.aeo = self._ler_aeo(raiz, eua)
        g = pd.read_parquet(raiz / GAS_REFERENCIA)
        self.gas_ref = {
            c: x.pivot(index="regiao", columns="ano", values="preco").reindex(REGIOES)
            for c, x in g.groupby("caso")
        }

    def _montar(self, raiz: Path, coef: dict, atividade: dict, alvo: np.ndarray) -> None:
        self.atividade = Crescimento(self.dados, coef, atividade)
        self.eletricidade = Eletricidade(self.dados)
        self.precos = Precos(self.dados, coef)
        ptr, self.casos = carregar_transportes(raiz)
        self.cond_base = self.casos["R"].copia()
        self.cond_com = self.casos["R"].copia()
        self.tr_base = Transportes(ptr, self.cond_base)
        self.tr_com = Transportes(ptr, self.cond_com, segue=self.tr_base)
        self.metas = alvo
        self.metas[:, EUA] = np.nan  # os EUA já vêm do AEO2026
        self.feitos: dict[int, tuple[tuple, Ano]] = {}

    # --- Estados Unidos ------------------------------------------------------------------------

    def _ler_aeo(self, raiz: Path, caso: str) -> dict[str, np.ndarray]:
        """W3-9: AEO2026 menos o AEO2023 que está no IEO2023, por série; zero antes de 2025 e onde a
        edição nova não publica a linha."""
        x = pd.read_parquet(raiz / AEO)
        novo = x[x.caso == caso].pivot(index="variavel", columns="ano", values="valor")
        novo = novo.reindex(columns=w3_dados.ANOS)

        def menos(nome: str, velho: np.ndarray) -> np.ndarray:
            if nome not in novo.index:
                return np.zeros(len(w3_dados.ANOS))
            return np.nan_to_num(novo.loc[nome].to_numpy(float) - velho, nan=0.0)

        d = self.dados
        q = np.zeros((len(COMBUSTIVEIS), len(SETORES), len(w3_dados.ANOS)))
        for f, i in C.items():
            for s, j in S.items():
                if s in ("un", "dh"):  # acertos contábeis: o AEO os guarda em outro lugar
                    continue
                q[i, j] = menos(f"q{f}{s}", d["R_consumo"][i, j, EUA])
        out = {"consumo": q}
        out["geracao"] = np.stack([menos(f"sugn{f}/1", 0 * q[0, 0]) for f in FONTES])
        for i, f in enumerate(FONTES):
            if f"sugn{f}/1" in novo.index:
                g = novo.reindex([f"sugn{f}/1", f"sugn{f}/2"]).fillna(0.0).sum().to_numpy(float)
                g = np.where(np.array(w3_dados.ANOS) >= PRIMEIRO_AEO, g, np.nan)
                out["geracao"][i] = np.nan_to_num(g - d["R_geracao"][i, EUA], nan=0.0)
        for v in ("svngas", "svngpl", "svrefinerygain", "hhngprc"):
            out[v] = menos(v, d[f"eua_{v}"])
        for v in ("qngrf", "qoprf", "qpcrf", "qnglgin", "qnglpin", "qngpptr"):
            out[v] = menos(v, d[f"eua_{v}"])
        # o que é demanda do WHAM: sem o refino e sem o consumo da própria cadeia do gás
        cadeia = ["qngrf", "qnglpin", "qngpptr"]
        gas = novo.loc["gas_total"] - novo.loc[cadeia].sum()
        velho = d["eua_totnatgastcf"] * BCFD_POR_TCF * TBTU_POR_BCFD
        velho = velho - sum(d[f"eua_{v}"] for v in [*cadeia, "qnglgin"])
        out["gas_demanda"] = np.nan_to_num(gas.to_numpy(float) - velho, nan=0.0)
        for f in ("ds", "op", "lg", "rs"):
            refino = f"q{f}rf"
            r = novo.loc[refino].to_numpy(float) if refino in novo.index else 0.0
            x = novo.loc[f"q{f}in"].to_numpy(float) - r - d[f"eua_q{f}in_excl_rf"]
            out[f"in_{f}"] = np.nan_to_num(x, nan=0.0)
        return out

    def corrigir(self, e: Entradas, ano: int) -> Entradas:
        """O lado dos EUA que o WHAM recebe pronto: gás, líquidos do gás, refino e Henry Hub."""
        if ano < PRIMEIRO_AEO:
            return e
        t, a = ano - ANO0, self.aeo
        gas, lgn, ganho = (x.astype(float) for x in (e.gas, e.lgn, e.ganho_refino))
        gas.loc["USA", ano] += a["svngas"][t] * BCFD_POR_TCF
        lgn.loc["USA", ano] += a["svngpl"][t]
        ganho.loc["USA", ano] += a["svrefinerygain"][t]
        ref, perdas, hh = (
            x.astype(float) for x in (e.consumo_refino_eua, e.perdas_gas_eua, e.henry_hub)
        )
        ref.loc[ano, "gas"] += a["qngrf"][t] / TBTU_POR_BCFD
        ref.loc[ano, "gas_combustivel"] += a["qoprf"][t] / TBTU_POR_MBD["stillgas"]
        ref.loc[ano, "coque"] += a["qpcrf"][t] / TBTU_POR_MBD["catcoke"]
        perdas.loc[ano] += sum(a[v][t] for v in ("qnglgin", "qnglpin", "qngpptr")) / TBTU_POR_BCFD
        hh.loc[ano] += a["hhngprc"][t] * 1.037 / self.dolar
        return replace(
            e,
            gas=gas,
            lgn=lgn,
            ganho_refino=ganho,
            consumo_refino_eua=ref,
            perdas_gas_eua=perdas,
            henry_hub=hh,
        )

    dolar = 1.0  # US$ de 2025 por US$ de 2015; a ligação informa o da rodada

    # --- ano -----------------------------------------------------------------------------------

    def resolver(self, ano: int, caso: str, peso: float) -> Ano:
        """O ano com o Brent entre o caso R e `caso` (HP ou LP), com peso `peso` no segundo."""
        if ano > ANO0 + 1 and ano - 1 not in self.feitos:
            raise ValueError(f"W3: falta resolver {ano - 1}")
        gas = self.precos.do_gas(ano)
        chave = (caso, peso, gas.tobytes())
        feito = self.feitos.get(ano)
        if feito is None or feito[0] != chave:
            self.feitos[ano] = (chave, self._resolver(ano, caso, peso, gas))
        return self.feitos[ano][1]

    def preco_carvao(self, ano: int, caso: str, peso: float) -> float:
        """WHM-26 com a resposta do preço à demanda do mundo (W3-14)."""
        i, r = w3_dados.PRECOS.index("cl"), REGIOES.index("JPN")
        resposta = np.exp(self.precos.k[i, 0, r] * self.feitos[ano][1].ln_carvao)
        return preco_carvao(self.dados, ano, caso, peso) * float(resposta)

    def _entre(self, nome: str, caso: str, peso: float, t: int) -> np.ndarray:
        d = self.dados
        return (1 - peso) * d[f"R_{nome}"][..., t] + peso * d[f"{caso}_{nome}"][..., t]

    def _resolver(self, ano: int, caso: str, peso: float, gas: np.ndarray) -> Ano:
        t = ano - ANO0
        base = self._entre("consumo", caso, peso, t)
        q = base.copy()
        if ano >= PRIMEIRO_AEO:
            q[:, :, EUA] = np.maximum(q[:, :, EUA] + self.aeo["consumo"][:, :, t], 0.0)
        partida = q.copy()
        ed = [S["rs"], S["cm"]]
        q[:, ed] *= self.atividade.edificios[..., t]
        preco = self._entre("preco", caso, peso, t)
        fatores = {"ng": self.precos.fator_do_gas(gas, preco[0])}
        q[C["ng"], ed] *= fatores["ng"]
        q[:, S["in"]] *= self.atividade.industria[..., t]
        fora = self._entre("fora", caso, peso, t).sum(1)
        q[:, S["tr"]] += fora * (self.atividade.fora[..., t] - 1)
        d_tr = self._transportes(ano, caso, peso)
        for f, comb in enumerate(COMB_TR):
            alvo = "ob" if comb == "rn" else comb
            q[C[alvo], S["tr"]] += d_tr[:, f]
        fatores["el"] = self.precos.fator_da_eletricidade(q[C["el"]], partida[C["el"]])
        q[C["el"], ed] *= fatores["el"]
        # W3-4: o aquecimento distrital segue a demanda de calor
        ht = C["ht"]
        usa = [S["rs"], S["cm"], S["in"]]
        q[:, S["dh"]] *= dividir(q[ht, usa].sum(0), partida[ht, usa].sum(0), 1.0)
        # W3-6: o não especificado mantém a parcela de cada combustível
        finais = [S[s] for s in ("rs", "cm", "in", "tr", "dh")]
        q[:, S["un"]] *= dividir(q[:, finais].sum(1), partida[:, finais].sum(1), 1.0)
        # o não especificado da EIA pode ser negativo; só o que fica menor que ele é corrigido
        q = np.maximum(q, np.minimum(partida, 0.0))

        el = C["el"]
        delta = (q[el] - partida[el]).sum(0) / TWH
        ger = self._entre("geracao", caso, peso, t)
        if ano >= PRIMEIRO_AEO:
            ger[:, EUA] += self.aeo["geracao"][:, t]
        delta[BRASIL] = 0.0
        ger, q[:, S["pg"]] = self.eletricidade.resolver(t, delta, ger, q[:, S["pg"]])
        q[..., BRASIL] = base[..., BRASIL]

        # W3-16: o preço do carvão segue a demanda do mundo, já com a das usinas
        cl = C["cl"]
        mundo = np.log(self.precos.demanda(q, "cl") / self.precos.demanda(partida, "cl"))
        fatores["cl"] = self.precos.fator("cl", mundo)
        fatores["cl"][:, BRASIL] = 1.0
        q[cl, ed] *= fatores["cl"]
        c0 = self._entre("carvao", caso, peso, t) * MT_POR_TONELADA_CURTA
        car = carvao(c0[0] * dividir(q[cl].sum(0), base[cl].sum(0), 1.0), c0)
        energia = q.copy()  # W3-8: o que tem captura de CO2 não emite
        energia[:, S["pg"]] -= np.minimum(self.dados["R_ccs"][..., t], energia[:, S["pg"]])
        return Ano(
            base,
            q,
            ger,
            car,
            energia * self.dados["R_fator"][..., t] / 1000,
            fatores,
            float(mundo[0]),
        )

    def _transportes(self, ano: int, caso: str, peso: float) -> np.ndarray:
        """Consumo com as hipóteses menos sem elas: região × combustível do módulo."""
        r, outro = self.casos["R"], self.casos[caso]
        self.cond_base.interpolar(ano, r, outro, peso)
        self.cond_com.interpolar(ano, r, outro, peso)
        self._ativar(ano)
        antes = self.tr_base.resolver(ano).sum(1)
        i = ano - INICIO
        meta = self.metas[i]
        eia = self.tr_base.parte_venda_tec[i, :, 0][:, TOMADA].sum(-1)
        with np.errstate(all="ignore"):
            novo = np.log(meta / (1 - meta)) - np.log(eia / (1 - eia))
        # WTR-12: depois da última meta, a distância para a EIA fica constante
        self.tr_com.salto[i] = np.where(np.isfinite(meta), novo, self.tr_com.salto[i - 1])
        d = self.tr_com.resolver(ano).sum(1) - antes
        d[BRASIL] = 0.0
        return d

    def _ativar(self, ano: int) -> None:
        j, x = ano - Condutores.ANO0, self.crescimento[:, ano - ANO0]
        self.cond_com.pib[:, j] *= x
        self.cond_com.renda[:, j] *= x
        self.cond_com.producao[..., j] *= x

    def informar_gas(self, ano: int, precos: dict[str, float], caso: str, peso: float) -> None:
        """O preço do gás que o WHAM achou no ano; vale para a demanda dos anos seguintes. Nos EUA,
        o efeito já está no AEO2026; no Brasil, no NEMS-BR."""
        ref = (1 - peso) * self.gas_ref["R"][ano] + peso * self.gas_ref[caso][ano]
        d = np.array([precos.get(r, ref[r]) - ref[r] for r in REGIOES])
        d[[EUA, BRASIL]] = 0.0
        self.precos.gas[ano] = d

    # --- saídas --------------------------------------------------------------------------------

    def demanda(self, ano: int, caso: str, peso: float) -> dict[tuple[str, str], float]:
        """Variação da demanda do WHAM: (região, produto) → milhões de b/d ou bilhões de pés³/d."""
        a = self.resolver(ano, caso, peso)
        d, t = a.consumo - a.base, ano - ANO0
        if ano >= PRIMEIRO_AEO:  # nos EUA, a indústria do WHAM não inclui o refino
            for f in ("ds", "op", "lg", "rs"):
                x = self.aeo["consumo"][C[f], S["in"], t] - self.aeo[f"in_{f}"][t]
                d[C[f], S["in"], EUA] -= x
        out = {}
        for produto, (combs, fator) in PRODUTOS.items():
            total = sum(d[C[f]].sum(0) for f in combs)
            if produto == "natgas" and ano >= PRIMEIRO_AEO:
                total[EUA] += self.aeo["gas_demanda"][t] - self.aeo["consumo"][C["ng"], :, t].sum()
            for k, r in enumerate(REGIOES):
                if r != "BRZ":
                    out[r, produto] = float(total[k]) / fator
        return out

    def ajustar(self, e: Entradas, ano: int, caso: str, peso: float) -> Entradas:
        muda = self.demanda(ano, caso, peso)
        dem = e.demanda.astype({"valor": float})
        no_ano = dem.ano == ano
        pares = zip(dem.ieo[no_ano], dem.produto[no_ano], strict=True)
        soma = np.array([muda.get(k, 0.0) for k in pares])
        dem.loc[no_ano, "valor"] = np.maximum(dem.valor[no_ano] + soma, 0.0)
        return self.corrigir(replace(e, demanda=dem), ano)

    def balanco(self, ano: int) -> dict[str, np.ndarray]:
        """O ano resolvido, no formato de `mundo.linhas`."""
        a, t = self.feitos[ano][1], ano - ANO0
        q, d = a.consumo.copy(), self.dados
        if ano >= PRIMEIRO_AEO:
            # o AEO2026 conta 3.412 Btu por kWh de fonte sem combustível; o IEO2023, o que uma usina
            # térmica gastaria. No balanço, todas as regiões seguem o IEO2023.
            for f in ("he", "wn", "sl", "gt"):
                i, pg = FONTES.index(f), S["pg"]
                por_twh = d["R_consumo"][C[f], pg, EUA, t] / d["R_geracao"][i, EUA, t]
                q[C[f], pg, EUA] = por_twh * a.geracao[i, EUA]
        return {
            "consumo": q,
            "geracao": a.geracao,
            "carvao": a.carvao,
            "emissoes": a.emissoes,
            "pib": d["R_pib"][:, t] * self.crescimento[:, t],
        }

    def eletricos(self, ano: int) -> list[tuple[str, str, float, str]]:
        """Parcela dos carros de tomada nas vendas, por região, fora o Brasil e os EUA."""
        out, i = [], ano - INICIO
        for k, r in enumerate(REGIOES):
            if k in (BRASIL, EUA):
                continue
            for nome, m in (("mundo_eia", self.tr_base), ("mundo_cenario", self.tr_com)):
                v = m.venda_tec[i, k, 0]
                out.append(("weps_vendas_eletricos", r, 100 * v[TOMADA].sum() / v.sum(), nome))
        return out
