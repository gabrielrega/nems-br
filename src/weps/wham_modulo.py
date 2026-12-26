"""O WHAM como módulo do núcleo (W2): demandas e Brent do barramento, oferta e preços de volta."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

import pandas as pd

from nucleo.modulo import Modulo, VisaoEstado

from . import REGIOES, wham, wham_dados, wham_entradas, wham_tetos
from .wham_dados import PETROLEO, PRODUTOS

MMBTU = {"gasoline": 5.222, "distillate": 5.77, "kerojet": 5.67, "lpg_rf": 3.4, "natgas": 1.037}
MARGEM_GAS = 0.517  # do preço na chegada ao atacado, US$/MMBtu (a da EIA, igual em toda região)
PRIMEIRO_ANO_BRASIL = 2025  # até 2024 a produção de petróleo segue o STEO
BCFD_POR_MM3D = 0.0353147
PARTIDAS = ("fria", "quente")  # quente: cada LP parte da solução anterior
PRODUTOS_DEMANDA = (
    "gasoline",
    "distillate",
    "kerojet",
    "lpg_rf",
    "resid",
    "pet_other_x",
    "pet_seq",
    "natgas",
)


def balancos(
    d: wham_dados.Dados, e: wham_entradas.Entradas, res: wham.Resultado
) -> dict[str, dict[tuple[str, str], float]]:
    """Resultados de um ano nas regiões do IEO (a produção de petróleo, nas de oferta do WHAM)."""
    oferta = d.regioes[["IEO Region Code", "WHAM Supply Region"]].dropna().drop_duplicates()
    ieo = {"sup_" + s: i for i, s in oferta.itertuples(index=False)}
    ieo |= {r: i for r, (i, _) in e.parcela.items()}
    refino: dict[str, list[tuple[str, float]]] = defaultdict(list)
    for (i, r), p in d.refino_para_ieo.items():
        refino[r].append((i, p))
    for r, partes in refino.items():  # no pacote, a URA aparece com parcela 1 nas duas metades
        soma = sum(p for _, p in partes)
        refino[r] = [(i, p / soma) for i, p in partes]
    out: dict[str, dict[tuple[str, str], float]] = {
        k: defaultdict(float)
        for k in (
            "weps_petroleo_producao",
            "weps_gas_producao",
            "weps_lgn_producao",
            "weps_refino_carga",
            "weps_gas_importacao_liquida",
            "weps_petroleo_importacao_liquida",
            "weps_derivados_importacao_liquida",
        )
    }
    for (a, b, c, _), x in res.fluxo.items():
        destinos = refino[b] if b in refino else [(ieo[b], 1.0)]
        if c in PRODUTOS or c == "ngpl":
            for i, p in refino[a] if a in refino else [(ieo[a], 1.0)]:
                out["weps_derivados_importacao_liquida"][i, "total"] -= x * p
            for i, p in destinos:
                out["weps_derivados_importacao_liquida"][i, "total"] += x * p
        if c in PETROLEO:
            out["weps_petroleo_producao"][a[4:], c] += x
            out["weps_petroleo_producao"][a[4:], "total"] += x
            out["weps_petroleo_importacao_liquida"][ieo[a], "total"] -= x
            for i, p in destinos:
                out["weps_refino_carga"][i, "total"] += x * p
                out["weps_petroleo_importacao_liquida"][i, "total"] += x * p
        elif c == "natgas":
            out["weps_gas_importacao_liquida"][ieo[a], "total"] -= x
            for i, p in destinos:
                out["weps_gas_importacao_liquida"][i, "total"] += x * p
        elif c == "ngpl":
            out["weps_lgn_producao"][ieo[a], "total"] += x
    for r, x in wham.gas_total(d, e, res).items():
        out["weps_gas_producao"][ieo[r], "total"] += x
    return out


def precos_ieo(
    e: wham_entradas.Entradas, finais: dict[tuple[str, str], float]
) -> dict[tuple[str, str], float]:
    """Preços em US$/MMBtu nas regiões do IEO, pela parcela do PIB de cada região de demanda."""
    num: dict[tuple[str, str], float] = defaultdict(float)
    den: dict[tuple[str, str], float] = defaultdict(float)
    for (r, c), p in finais.items():
        if c in MMBTU:
            i, w = e.parcela[r]
            num[i, c] += w * p / MMBTU[c]
            den[i, c] += w
    return {
        k: num[k] / den[k] + (MARGEM_GAS if k[1] == "natgas" else 0.0) for k in num if den[k] > 0
    }


class Wham(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.dados = wham_dados.carregar(
            self.raiz,
            self.p.get("capacidade_refino", "paises"),
            self.p.get("refino_brasil", "separado"),
        )
        self.entradas_eia = wham_entradas.carregar(
            self.raiz, self.dados, list(range(2021, max(anos) + 1))
        )
        if self.p.get("tetos", "publicos") == "publicos":
            self.dados = wham_tetos.aplicar(self.raiz, self.dados, self.entradas_eia.gas_hist)
        self.fator = float(self.entradas.get("fator_brent") or 1.0)
        if self.fator != 1.0:  # como nos casos de preço da EIA, só 2022 segue o STEO
            self.entradas_eia = replace(self.entradas_eia, ate_steo=2022)
        self.ajuste = wham.ajuste_precos(
            self.dados, self.entradas_eia, self.entradas_eia.precos_gas_2021
        )
        self.passadas: dict[int, wham.Passadas] = {}
        self.usadas: dict[int, tuple] = {}
        partida = str(self.entradas.get("partida_wham") or "fria")
        if partida not in PARTIDAS:
            raise ValueError(f"partida_wham deve ser um de {PARTIDAS}: {partida}")
        self.problemas = wham.Problemas(quente=partida == "quente")

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        dem = {
            (r, c): estado.valor("weps_wham_demanda", r, c)
            for r in REGIOES
            for c in PRODUTOS_DEMANDA
        }
        brent = estado.valor("weps_brent", "MUNDO")
        # os casos de preço da EIA começam em 2023, depois do ano já observado
        caso = brent * (self.fator if ano > 2022 else 1.0)
        e = replace(
            self.entradas_eia, brent=pd.Series({ano: caso}), brent_gas=pd.Series({ano: brent})
        )
        if self.p.get("brasil") == "nems_br" and ano >= PRIMEIRO_ANO_BRASIL:
            oleo = estado.valor("producao_petroleo", "BR") / 1000
            gas = estado.valor("producao_gas_liquida", "BR") * BCFD_POR_MM3D
            e = replace(e, brasil={ano: (oleo, gas)})
        chave = (
            tuple(dem.values()),
            caso,
            tuple((e.brasil or {}).values()),
            id(self.passadas.get(ano - 1)),
        )
        if self.usadas.get(ano) != chave:
            self.passadas[ano] = wham.resolver_passadas(
                self.dados,
                e,
                ano,
                wham.repartir_demanda(e, dem),
                self.passadas.get(ano - 1),
                self.problemas,
            )
            self.usadas[ano] = chave
        return pd.DataFrame(self.linhas(e, self.passadas[ano].resultado))

    def linhas(self, e: wham_entradas.Entradas, res: wham.Resultado) -> list[dict]:
        linhas = []
        for var, valores in balancos(self.dados, e, res).items():
            regioes = (
                [r[4:] for r in self.dados.oferta] if var == "weps_petroleo_producao" else REGIOES
            )
            setores = ("total", *PETROLEO) if var == "weps_petroleo_producao" else ("total",)
            linhas += [
                self.linha(var, r, valores.get((r, s), 0.0), s) for r in regioes for s in setores
            ]
        finais = wham.precos_finais(
            self.dados, wham.precos_atacado(self.dados, e, res), self.ajuste
        )
        linhas += [
            self.linha("weps_wham_preco", r, p, c) for (r, c), p in precos_ieo(e, finais).items()
        ]
        return linhas
