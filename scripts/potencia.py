"""Potência na hora crítica de cada mês (fase 5, ECP-2), medida nos dados por hora do ONS.

Usado por calibrar_expansao.py e avaliar_ponta.py. Requer dados/base/ons/ponta_mensal.parquet
(scripts/montar_base_ponta.py).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

JANELA = range(2023, 2027)  # com a carga atual (inclui a geração nos telhados) e a ponta à noite
RESERVA = 0.05  # reserva operativa sobre a carga (EPE, NT DEE 035/17)
CENARIOS = ("seca", "media", "crise")
MESES = range(1, 13)
# coluna do PDE com a potência contratada: grupo do ONS
TERMICAS = {"GAS": "gas", "CARVAO": "carvao", "NUCLEAR": "nuclear", "DIESEL / ÓLEO": "oleo"}


def ler(raiz: Path) -> pd.DataFrame:
    """Colunas por variável, índice (ano, mes)."""
    t = pd.read_parquet(raiz / "dados/base/ons/ponta_mensal.parquet")
    return t.set_index(["ano", "mes", "variavel"]).valor.unstack()


def razao_ponta(t: pd.DataFrame) -> pd.DataFrame:
    """Carga da hora crítica do mês sobre a carga média do ano: linhas ano, colunas mês."""
    return t.carga.unstack("mes").div(t.carga_media.groupby("ano").mean(), axis=0)


def hidro_firme(t: pd.DataFrame, cenario: str) -> pd.Series:
    """MW por mês: a maior potência em operação em uma hora do mês. `seca` é o pior ano da janela;
    `media`, a média; `crise`, 2021."""
    h = t.hidro_sincronizada.unstack("mes")
    if cenario == "crise":
        return h.loc[2021]
    h = h.loc[list(JANELA)]
    return {"seca": h.min(), "media": h.mean()}[cenario]


def disponibilidade(t: pd.DataFrame) -> dict[str, float]:
    """Potência disponível sobre a instalada na hora crítica, média da janela."""
    j = t.loc[list(JANELA)]
    return {
        g: round(float(j[f"disponivel_{g}"].sum() / j[f"instalada_{g}"].sum()), 3)
        for g in TERMICAS.values()
    }


def credito(t: pd.DataFrame, cap: pd.DataFrame, fonte: str) -> list[float]:
    """Geração nas 10 horas críticas do mês sobre a potência instalada, média da janela. A potência
    do mês é interpolada entre os fins de ano e, no ano em curso, fica na do último."""
    fim = cap[cap.fonte == fonte].groupby("ano").mw.sum()
    ult = fim.index.max()
    out = []
    for m in MESES:
        v = []
        for a in JANELA:
            depois, antes = fim[min(a, ult)], fim[min(a - 1, ult)]
            v.append(t.loc[(a, m), fonte] / (antes + (depois - antes) * (m - 0.5) / 12))
        out.append(round(float(sum(v) / len(v)), 3))
    return out
