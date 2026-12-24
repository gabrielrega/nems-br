"""Parâmetros do despacho tirados do histórico do ONS (dados/base/ons/sin_mensal.parquet).

Usados na projeção (scripts/calibrar_eletricidade.py) e no teste retroativo
(`nemsbr.retro.eletricidade`), sempre só com os anos até o ano base. `m` é a série mensal com
índice (variavel, subsistema, ano, mes).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

JANELA = 5  # anos até o ano base, para a água não usada (ELE-8) e o piso térmico (ELE-4)
INICIO_AFLUENCIA = 2013  # começo da média que dá a afluência padrão (ELE-9)
DESPACHAVEIS = ["gas", "carvao", "oleo"]


def ler_mensal(raiz: Path) -> pd.Series:
    m = pd.read_parquet(raiz / "dados/base/ons/sin_mensal.parquet")
    return m.set_index(["variavel", "subsistema", "ano", "mes"])["valor"].sort_index()


def _media(m: pd.Series, var: str) -> pd.DataFrame:
    return m[var].groupby(["ano", "subsistema"]).mean().unstack()


def agua_nao_usada(m: pd.Series) -> pd.DataFrame:
    """Parcela da ENA bruta que não virou geração nem armazenamento, por subsistema (colunas) e
    ano: vertimento, perdas e água abaixo do mínimo das usinas a fio d'água."""
    ganho = m["ear_final"].xs(12, level="mes") - m["ear_inicial"].xs(1, level="mes")
    return 1 - (_media(m, "hidro") + ganho.unstack("subsistema") / 12) / _media(m, "ena")


def aproveitamento(perda: pd.DataFrame, ano: int) -> dict[str, float]:
    """1 − mediana da água não usada nos `JANELA` anos terminados em `ano`."""
    x = perda.loc[ano - JANELA + 1 : ano]
    if len(x) < JANELA:
        raise ValueError(f"faltam anos na janela até {ano}: {list(x.index)}")
    return {s: round(float(v), 6) for s, v in (1 - x.median().clip(lower=0)).items()}


def piso_minimo(m: pd.Series, subsistema: str, ano: int) -> dict[str, list[float]]:
    """Menor geração de cada grupo despachável em cada mês do ano, na mesma janela."""
    return {
        g: [
            round(float(x), 3)
            for x in m[g, subsistema].loc[ano - JANELA + 1 : ano].groupby("mes").min()
        ]
        for g in DESPACHAVEIS
    }


def afluencia_relativa(m: pd.Series, ano: int) -> dict[str, float]:
    """ENA média sobre a MLT, por subsistema, de `INICIO_AFLUENCIA` a `ano`."""
    r = (_media(m, "ena") / _media(m, "mlt")).loc[INICIO_AFLUENCIA:ano]
    return {s: round(float(v), 6) for s, v in r.mean().items()}


def corrigir(subsistemas: dict, m: pd.Series, ano: int) -> None:
    """Põe em cada subsistema da calibração `aproveitamento_ena` e `piso_termico`."""
    usa = aproveitamento(agua_nao_usada(m), ano)
    for s, c in subsistemas.items():
        c["aproveitamento_ena"] = usa[s]
        c["piso_termico"] = piso_minimo(m, s, ano)
