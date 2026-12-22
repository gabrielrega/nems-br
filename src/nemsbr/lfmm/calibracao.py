"""Calibração do refino (LFMM-BR) num ano base qualquer, com os dados da ANP e do BEN.

A projeção usa 2025 (scripts/calibrar_refino.py); o teste retroativo, um ano do passado
(scripts/calibrar_retro_oferta.py).
"""

from __future__ import annotations

import calendar
from dataclasses import dataclass

import pandas as pd

from nemsbr.iem.calibracao import PRODUTOS_REFINO
from nemsbr.tdm.constantes import BBL_POR_M3

UTILIZACAO_MAXIMA = 0.97
# Unidades cuja produção passa muito do volume processado (soma dos rendimentos acima deste
# limite) estão formulando a partir de componentes comprados, não refinando: a produção delas
# fica fixa no nível do ano base, como a dos outros produtores.
LIMITE_RENDIMENTO_FORMULADORA = 1.25
# Fatores tep/m³ (densidade × PCI / 10⁴), tabela da ANP com fonte no BEN.
TEP_M3 = {
    "glp": 0.552 * 11_100,
    "nafta": 0.702 * 10_630,
    "gasolina_a": 0.742 * 10_400,
    "querosene_de_aviacao": 0.799 * 10_400,
    "oleo_diesel": 0.840 * 10_100,
    "oleo_combustivel": 1.000 * 9_590,
    "coque": 1.040 * 8_390,
    "asfalto": 1.025 * 9_790,
    "lubrificante": 0.875 * 10_120,
    "solvente": 0.741 * 10_550,
    "parafina": 0.835 * 10_410,
    "outros": 0.864 * 10_200,
}
TEP_M3 = {k: v / 1e4 for k, v in TEP_M3.items()}
PRODUTOS = PRODUTOS_REFINO + ["outros"]


def dias(ano: int) -> int:
    return 366 if calendar.isleap(ano) else 365


@dataclass
class DadosRefino:
    """Séries da ANP e do BEN, como em dados/base/."""

    processamento: pd.DataFrame
    producao: pd.DataFrame
    outros: pd.DataFrame
    comercio: pd.DataFrame
    producao_nacional: pd.DataFrame
    ben: pd.DataFrame


def cargas(d: DadosRefino, ano: int) -> pd.DataFrame:
    """Matérias-primas por refinaria no ano, mil m³ (com os totais `petroleo` e `carga`)."""
    p = (
        d.processamento[d.processamento.ano == ano]
        .pivot_table(index="refinaria", columns="materia_prima", values="m3", aggfunc="sum")
        .fillna(0)
        / 1e3
    )
    p["petroleo"] = p["petroleo_nacional"] + p["petroleo_importado"]
    p["carga"] = p["petroleo"] + p.get("outras_cargas", 0.0)
    return p


def producoes(d: DadosRefino, ano: int) -> pd.DataFrame:
    """Produção por refinaria e derivado no ano, mil m³."""
    return (
        d.producao[d.producao.ano == ano]
        .pivot_table(index="refinaria", columns="produto", values="m3", aggfunc="sum")
        .fillna(0)
        / 1e3
    )


def outros_produtores(d: DadosRefino, ano: int) -> tuple[dict[str, float], float]:
    """Produção fora das refinarias no ano (mil m³), com o GLP das plantas de gás natural pelo
    BEN, e esse GLP à parte."""
    o = d.outros[d.outros.ano == ano].groupby("produto")["m3"].sum() / 1e3
    plantas = d.ben[(d.ben.ano == ano) & (d.ben.conta == "PLANTAS DE GÁS NATURAL")].set_index(
        "fonte"
    )["valor"]
    glp_upgn = float(plantas.get("GLP", 0.0)) / TEP_M3["glp"]  # mil m³
    out = {p: float(o.get(p, 0.0)) for p in PRODUTOS}
    out["glp"] += glp_upgn
    return out, glp_upgn


def fluxos(d: DadosRefino, ano: int) -> pd.Series:
    """Comércio exterior no ano, mil b/d, por (produto, operação)."""
    x = d.comercio[d.comercio.ano == ano]
    return x.set_index(["produto_id", "operacao"])["mil_bbl_dia"]


def producao_petroleo(d: DadosRefino, ano: int) -> float:
    """Produção nacional de petróleo, mil b/d."""
    ep = d.producao_nacional
    m3 = ep[(ep.ano == ano) & (ep.variavel == "petroleo_m3")].valor.sum()
    return float(m3 / 1e3 * BBL_POR_M3 / dias(ano))


def fracao_nacional(d: DadosRefino, ano: int, refinarias: list[str]) -> float:
    """Parcela do petróleo nacional no petróleo processado por essas refinarias."""
    p = cargas(d, ano)
    p = p.loc[[r for r in refinarias if r in p.index]]
    return float(p["petroleo_nacional"].sum() / p["petroleo"].sum())


def calibrar_ano(
    d: DadosRefino,
    ano: int,
    capacidade: pd.Series,
    gasolina_a: float,
    diesel_a: float,
    formuladoras: list[str] | None = None,
) -> tuple[dict, pd.Series, pd.DataFrame]:
    """Calibração do LFMM-BR no ano: o dicionário que vai para o YAML, a utilização e os
    rendimentos de cada refinaria. `gasolina_a` e `diesel_a` são as vendas do transporte (mil m³).
    `formuladoras` fixa a lista; sem ela, sai da soma dos rendimentos."""
    p25, y25 = cargas(d, ano), producoes(d, ano)
    refinarias = sorted(set(p25.index) & set(capacidade.index))
    carga = p25.loc[refinarias, "carga"] * BBL_POR_M3 / dias(ano)  # mil b/d, carga total
    utilizacao = (carga / capacidade.loc[refinarias]).clip(upper=UTILIZACAO_MAXIMA)
    rend = y25.loc[refinarias].div(p25.loc[refinarias, "carga"], axis=0)
    fracao_petroleo = p25.loc[refinarias, "petroleo"] / p25.loc[refinarias, "carga"]
    rend = rend.reindex(columns=PRODUTOS, fill_value=0.0)
    if formuladoras is None:
        formuladoras = sorted(
            r for r in refinarias if rend.loc[r].sum() > LIMITE_RENDIMENTO_FORMULADORA
        )
    formuladoras = [r for r in formuladoras if r in refinarias]
    refinarias = [r for r in refinarias if r not in formuladoras]

    outros_prod, glp_upgn = outros_produtores(d, ano)
    formulacao = {p: float(sum(y25.loc[r].get(p, 0.0) for r in formuladoras)) for p in PRODUTOS}
    for p in PRODUTOS:
        outros_prod[p] += formulacao[p]
    c25 = fluxos(d, ano)
    m3 = dias(ano) / BBL_POR_M3  # mil bbl/d -> mil m³/ano

    def fluxo(prod_id, op):
        return float(c25.get((prod_id, op), 0.0))

    cruzado = {p: fluxo(p, "exportacao") for p in PRODUTOS_REFINO}
    aparente = {}
    for p in PRODUTOS_REFINO:
        aparente[p] = float(
            y25.loc[refinarias, p].sum()
            + outros_prod[p]
            + (fluxo(p, "importacao") - fluxo(p, "exportacao")) * m3
        )
    residuo = {
        "gasolina_a": aparente["gasolina_a"] - gasolina_a,
        "oleo_diesel": aparente["oleo_diesel"] - diesel_a,
    }
    prod_pet = producao_petroleo(d, ano)
    nac = float(p25.loc[refinarias, "petroleo_nacional"].sum() * BBL_POR_M3 / dias(ano))
    imp = float(p25.loc[refinarias, "petroleo_importado"].sum() * BBL_POR_M3 / dias(ano))
    cal = {
        "ano_base": ano,
        "unidades": {"carga": "mil b/d", "produtos": "mil m³/ano", "comercio": "mil b/d"},
        "refinarias": {
            r: {
                "capacidade": float(capacidade[r]),
                "carga": round(float(carga[r]), 4),
                "utilizacao": round(float(utilizacao[r]), 4),
                "fracao_petroleo_na_carga": round(float(fracao_petroleo[r]), 6),
                "rendimentos": {p: round(float(rend.loc[r, p]), 6) for p in PRODUTOS},
            }
            for r in refinarias
        },
        "formuladoras": {
            r: {
                "carga": round(float(carga[r]), 4),
                "soma_rendimentos": round(float(rend.loc[r].sum()), 3),
            }
            for r in formuladoras
        },
        "fracao_petroleo_nacional": round(fracao_nacional(d, ano, refinarias), 6),
        "producao_outros": {p: round(v, 3) for p, v in outros_prod.items()},
        "producao_formuladoras": {p: round(v, 3) for p, v in formulacao.items()},
        "glp_plantas_gas_natural_ben": round(glp_upgn, 3),
        "exportacao_cruzada_minima": {p: round(v, 4) for p, v in cruzado.items()},
        "consumo_aparente": {p: round(v, 3) for p, v in aparente.items()},
        "residuo_demanda": {p: round(v, 3) for p, v in residuo.items()},
        "producao_petroleo": round(prod_pet, 3),
        "residuo_exportacao_petroleo": round(prod_pet - nac - fluxo("petroleo", "exportacao"), 3),
        "residuo_importacao_petroleo": round(fluxo("petroleo", "importacao") - imp, 3),
        "tep_m3": {p: round(v, 6) for p, v in TEP_M3.items()},
    }
    return cal, utilizacao, rend
