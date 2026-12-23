"""Segmentos industriais do BEN (IDM-BR, DEM-10): contas, produção que move cada um e classe
do PDE que dá a produção na projeção.

Produção histórica: toneladas da tabela 7.8 do BEN onde ela existe (cimento, aço bruto,
ferroligas, não ferrosos, papel e celulose); nos demais, o índice de produção física do IBGE
(PIM-PF). Montagem em scripts/montar_base_industria.py.

Classe na projeção: o PDE 2035 publica o valor adicionado da extrativa, da transformação
intensiva em energia e das demais da transformação (figura 1-10), sem listar os segmentos de
cada uma. A divisão abaixo é hipótese do NEMS-BR.
"""

from __future__ import annotations

import pandas as pd

# segmento do modelo -> (conta do BEN, rótulo, classe do PDE)
SEGMENTOS = {
    "cimento": ("cimento", "Cimento", "intensiva"),
    "ferro_gusa_e_aco": ("ferro_gusa_e_aco", "Ferro-gusa e aço", "intensiva"),
    "ferro_ligas": ("ferro_ligas", "Ferroligas", "intensiva"),
    "mineracao_e_pelotizacao": ("mineracao_e_pelotizacao", "Mineração e pelotização", "extrativa"),
    "nao_ferrosos_e_outros_da_metalurgia": (
        "nao_ferrosos_e_outros_da_metalurgia",
        "Não ferrosos e outros da metalurgia",
        "intensiva",
    ),
    "quimica": ("quimica", "Química", "intensiva"),
    "alimentos_e_bebidas": ("alimentos_e_bebidas", "Alimentos e bebidas", "demais_transformacao"),
    "textil": ("textil", "Têxtil", "demais_transformacao"),
    "papel_e_celulose": ("papel_e_celulose", "Papel e celulose", "intensiva"),
    "ceramica": ("ceramica", "Cerâmica", "intensiva"),
    "outras_industrias": ("outros", "Outras indústrias", "demais_transformacao"),
}
ROTULO = {s: r for s, (_, r, _) in SEGMENTOS.items()}
CLASSE = {s: c for s, (_, _, c) in SEGMENTOS.items()}

# linha da tabela 7.8 do BEN (bloco) com a produção em mil toneladas
BLOCO_BEN = {
    "cimento": "CIMENTO",
    "ferro_gusa_e_aco": "FERRO-GUSA E AÇO",
    "ferro_ligas": "FERROLIGAS",
    "nao_ferrosos_e_outros_da_metalurgia": "NÃO-FERROSOS E OUTROS METALÚRGICOS",
    "papel_e_celulose": "PAPEL E CELULOSE",
}
# PIM-PF: (tabela do SIDRA, classificação, categoria, descrição)
PIM = {
    "mineracao_e_pelotizacao": (8888, 544, 129315, "Indústrias extrativas"),
    "quimica": (8888, 544, 56689, "Produtos químicos"),
    "alimentos_e_bebidas": (8888, 544, 129317, "Produtos alimentícios"),
    "textil": (8888, 544, 129320, "Produtos têxteis"),
    "ceramica": (8885, 542, 129235, "Produtos cerâmicos"),
    "outras_industrias": (8888, 544, 129316, "Indústrias de transformação"),
}


def consumo_por_segmento(ben: pd.DataFrame, mapa: dict[str, str]) -> dict[str, pd.DataFrame]:
    """Consumo de cada segmento por grupo de fontes, todos os anos (10³ tep). `mapa`: fonte do
    BEN -> grupo; o que não está no mapa vai para "outros"."""
    fora = {"total", "energia_primaria_total", "energia_secundaria_total"}
    out = {}
    for seg, (conta, _, _) in SEGMENTOS.items():
        x = ben[(ben.conta_id == conta) & ~ben.fonte_id.isin(fora)].copy()
        x["grupo"] = x.fonte_id.map(mapa).fillna("outros")
        out[seg] = x.pivot_table(
            index="ano", columns="grupo", values="valor", aggfunc="sum"
        ).fillna(0.0)
    return out


def bases(consumo: dict[str, pd.DataFrame], grupo: str, ano: int) -> dict[str, float]:
    """Consumo do grupo de fontes em cada segmento no ano (só os positivos)."""
    v = {s: float(t.loc[ano, grupo]) if grupo in t else 0.0 for s, t in consumo.items()}
    return {s: round(x, 3) for s, x in v.items() if x > 0}


def indice_producao(producao: pd.DataFrame, ano_base: int) -> pd.DataFrame:
    """Produção por segmento (colunas), índice com o ano base = 1."""
    p = producao.pivot_table(index="ano", columns="segmento", values="valor")[list(SEGMENTOS)]
    return p / p.loc[ano_base]


def atividade_do_grupo(segmentos: dict[str, float], producao) -> object:
    """Atividade que move um grupo de fontes: produção dos segmentos, pesada pelo consumo do
    grupo em cada um no ano base. `producao`: mapa segmento -> índice (número ou série)."""
    tot = sum(segmentos.values())
    return sum(b * producao[s] for s, b in segmentos.items()) / tot
