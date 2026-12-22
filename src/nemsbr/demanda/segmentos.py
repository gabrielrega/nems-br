"""Segmentos da indústria: índices de produção, pesos e trajetória de referência (DEM-2 e DEM-4).

O IDM do NEMS multiplica a produção física de cada indústria pelo consumo por unidade. Com
elasticidade 1, somar isso nos segmentos equivale a mover cada grupo de fontes g por

    A_g(t) = Σ_s w[s,g] · A_s(t)

com A_s o índice de produção do segmento e w[s,g] a parcela dele no consumo de g no ano base.

São 12 índices: os 11 segmentos do BEN, com alimentos e bebidas em dois. Os derivados da cana
do segmento (bagaço) seguem o açúcar; as demais fontes, a produção do resto dos alimentos.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
import pandas as pd

CANA = "produtos_da_cana"
ALIMENTOS = "alimentos_e_bebidas"
SEGMENTO_INDICE = {  # segmento do BEN -> índice no barramento
    "cimento": "ind_cimento",
    "ferro_gusa_e_aco": "ind_aco",
    "ferro_ligas": "ind_ferroligas",
    "mineracao_e_pelotizacao": "ind_mineracao",
    "nao_ferrosos_e_outros_da_metalurgia": "ind_nao_ferrosos",
    "quimica": "ind_quimica",
    ALIMENTOS: "ind_alimentos",
    "textil": "ind_textil",
    "papel_e_celulose": "ind_papel",
    "ceramica": "ind_ceramica",
    "outros": "ind_outros",
}
ROTULOS = {
    "ind_cimento": "Indústria: cimento",
    "ind_aco": "Indústria: ferro-gusa e aço",
    "ind_ferroligas": "Indústria: ferroligas",
    "ind_mineracao": "Indústria: mineração e pelotização",
    "ind_nao_ferrosos": "Indústria: não ferrosos",
    "ind_quimica": "Indústria: química",
    "ind_acucar": "Indústria: açúcar (derivados da cana)",
    "ind_alimentos": "Indústria: alimentos e bebidas, exceto derivados da cana",
    "ind_textil": "Indústria: têxtil",
    "ind_papel": "Indústria: papel e celulose",
    "ind_ceramica": "Indústria: cerâmica",
    "ind_outros": "Indústria: outros",
}
INDICES = list(ROTULOS)

# Consumo específico publicado no PDE 2035 (figura 9-6): índice -> coluna. Alumínio e alumina
# também estão na figura, mas são só parte de "não ferrosos e outros da metalurgia".
CONSUMO_ESPECIFICO = {
    "ind_cimento": "Cimento",
    "ind_aco": "Ferro-Gusa e Aço",
    "ind_ferroligas": "Ferro-Ligas",
    "ind_papel": "Papel e Celulose",
    "ind_acucar": "Açúcar",
}


def atividade_do_grupo(atividade: str | dict[str, float], valor: Callable):
    """Atividade de um grupo de fontes: um índice, ou a média de vários com os pesos dados.
    `valor` devolve o índice pelo nome (número no modelo, série nas calibrações)."""
    if isinstance(atividade, str):
        return valor(atividade)
    return sum(w * valor(k) for k, w in atividade.items())


def consumo_por_indice(ben: pd.DataFrame, ano: int, grupos: dict[str, str]) -> pd.DataFrame:
    """Consumo industrial do BEN no ano, 10³ tep: linhas = índices, colunas = grupos de fontes."""
    fora = {"total", "energia_primaria_total", "energia_secundaria_total"}
    x = ben[(ben.ano == ano) & ben.conta_id.isin(SEGMENTO_INDICE) & ~ben.fonte_id.isin(fora)]
    indice = x.conta_id.map(SEGMENTO_INDICE)
    indice = indice.mask((x.conta_id == ALIMENTOS) & (x.fonte_id == CANA), "ind_acucar")
    x = x.assign(indice=indice, grupo=x.fonte_id.map(grupos).fillna("outros"))
    tab = x.pivot_table(index="indice", columns="grupo", values="valor", aggfunc="sum")
    return tab.reindex(INDICES).fillna(0.0)


def pesos(consumo: pd.Series) -> dict[str, float]:
    """Parcela de cada índice no consumo de um grupo de fontes, sem os que não o usam."""
    w = consumo / consumo.sum()
    return {k: round(float(v), 8) for k, v in w.items() if v > 0}


def indices_historicos(producao: pd.DataFrame, ano_base: int) -> pd.DataFrame:
    """Produção realizada (dados/base/industria/producao_segmentos.parquet), ano base = 1."""
    x = producao.assign(indice=producao.segmento.map(SEGMENTO_INDICE))
    ali = x.segmento == ALIMENTOS
    x.loc[ali & (x.componente == "acucar"), "indice"] = "ind_acucar"
    x = x[~ali | x.componente.isin(["acucar", "exceto_acucar"])]
    tab = producao.loc[x.index].assign(k=x.indice).pivot(index="ano", columns="k", values="indice")
    return (tab / tab.loc[ano_base])[INDICES]


def _peso_log(a: float, b: float) -> float:
    """Média logarítmica, o peso da decomposição LMDI."""
    return a if a == b else (b - a) / np.log(b / a)


def producao_pde(
    consumo: pd.DataFrame,
    especifico: pd.DataFrame,
    acucar: pd.Series,
    intensidade: float,
    ano_ini: int = 2025,
    ano_fim: int = 2035,
) -> tuple[pd.Series, pd.DataFrame]:
    """Produção por segmento implícita no PDE: variação em log entre ano_ini e ano_fim.

    O PDE publica o consumo de energia de cada segmento, não a produção. A produção sai do
    consumo dividido pelo consumo específico: o da figura 9-6 onde existe e, nos demais, uma
    variação comum, a que faz a soma dos segmentos reproduzir o efeito intensidade da figura
    2-3 (10³ tep, decomposição LMDI). O açúcar tem produção publicada (figura 8-5).

    `consumo`: 10³ tep por ano (linhas) e segmento do BEN (colunas); `especifico`: tep/10³ t
    por ano e índice; `acucar`: milhões de toneladas por ano.
    Devolve a variação da produção e a tabela com as partes (consumo, intensidade, produção)."""
    e = consumo.rename(columns=SEGMENTO_INDICE).loc[[ano_ini, ano_fim]].copy()
    e["ind_acucar"] = acucar.loc[e.index] * especifico.loc[e.index, "ind_acucar"]
    e["ind_alimentos"] -= e["ind_acucar"]
    e = e[INDICES]
    dln_e = np.log(e.loc[ano_fim] / e.loc[ano_ini])
    peso = pd.Series({k: _peso_log(e.at[ano_ini, k], e.at[ano_fim, k]) for k in INDICES})
    dln_i = np.log(especifico.loc[ano_fim] / especifico.loc[ano_ini]).reindex(INDICES)
    sem = dln_i.isna()
    comum = (intensidade - float((peso * dln_i)[~sem].sum())) / float(peso[sem].sum())
    dln_i = dln_i.fillna(comum)
    dln_p = dln_e - dln_i
    partes = pd.DataFrame(
        {
            "consumo_ini": e.loc[ano_ini],
            "consumo_fim": e.loc[ano_fim],
            "dln_consumo": dln_e,
            "dln_intensidade": dln_i,
            "dln_producao": dln_p,
            "intensidade_publicada": ~sem,
        }
    )
    return dln_p, partes
