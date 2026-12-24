"""Potência na hora crítica de cada mês (fase 5, ECP-2), medida nos dados por hora do ONS.

Usado por calibrar_expansao.py e avaliar_ponta.py. Requer dados/base/ons/ponta_mensal.parquet
(scripts/montar_base_ponta.py).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

JANELA = range(2023, 2027)  # com a carga atual (inclui a geração nos telhados) e a ponta à noite
RESERVA = 0.05  # reserva operativa sobre a carga (EPE, NT DEE 035/17)
CENARIOS = ("seca", "media", "crise")
MESES = range(1, 13)
HORAS_BATERIA = 4  # duração exigida nos leilões de 2026
FAIXAS_BATERIA = (0.05, 0.10, 0.15, 0.20, 0.30, 0.40)  # da carga da hora crítica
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


def _nivel(carga: np.ndarray, n: float, horas: float) -> float:
    """Menor pico do dia com baterias de potência `n` e energia `horas`·n."""
    piso, teto = carga.max() - n, carga.max()
    if np.maximum(carga - piso, 0).sum() <= horas * n:
        return piso
    for _ in range(40):
        meio = (piso + teto) / 2
        if np.maximum(carga - meio, 0).sum() > horas * n:
            piso = meio
        else:
            teto = meio
    return teto


def saturacao_bateria(raiz: Path) -> list[dict]:
    """Quanto cada faixa de baterias tira do pico mensal da carga líquida (carga menos eólica e
    solar), por MW, em cada mês: média da janela. As faixas são frações do maior pico."""
    partes = []
    for a in JANELA:
        g = pd.read_csv(raiz / f"build/fontes/ons_balanco_{a}.csv", sep=";")
        g = g[g.id_subsistema.str.strip() == "SIN"]
        v = g[["val_carga", "val_gereolica", "val_gersolar"]].apply(pd.to_numeric, errors="coerce")
        liq = v.val_carga - v.val_gereolica - v.val_gersolar
        partes.append(pd.DataFrame({"t": pd.to_datetime(g.din_instante), "liq": liq}).dropna())
    x = pd.concat(partes)
    pico = x.liq.max()
    corte = {}
    for f in (0.0, *FAIXAS_BATERIA):
        for (ano, mes), g in x.groupby([x.t.dt.year, x.t.dt.month]):
            dias = [d.liq.to_numpy() for _, d in g.groupby(g.t.dt.date)]
            novo = max(_nivel(d, f * pico, HORAS_BATERIA) for d in dias)
            corte[f, ano, mes] = (g.liq.max() - novo) / pico
    c = pd.Series(corte).groupby(level=[0, 2]).mean().unstack(0)
    marginal = c.diff(axis=1).iloc[:, 1:] / np.diff(c.columns)
    marginal = marginal.cummin(axis=1).clip(0, 1)  # a faixa seguinte nunca vale mais
    return [{"ate": f, "credito": marginal[f].round(3).tolist()} for f in FAIXAS_BATERIA]
