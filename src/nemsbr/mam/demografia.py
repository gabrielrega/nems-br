"""População por idade até 2050 (MAC-1), pelo método das coortes, em passos de cinco anos.

O IBGE publica a revisão 2024 por idade até 2070 só no servidor de arquivos; o SIDRA ainda traz a
revisão 2018. A projeção parte da pirâmide de 2026 da revisão 2024 e a envelhece com as razões de
sobrevivência por coorte da revisão 2018. Quem terá 15 anos ou mais em 2041 já nasceu, então a
população em idade ativa quase não depende da hipótese de natalidade. Os nascimentos levam um fator
constante que faz o total de 2041 igual ao pico publicado na revisão 2024.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

GRUPOS = [f"{i} a {i + 4} anos" for i in range(0, 80, 5)] + ["80 anos ou mais"]
ATIVA = GRUPOS[3:13]  # 15 a 64 anos
MAES = slice(4, 8)  # 20 a 39 anos
PASSO = 5


def coortes(base: pd.Series, revisao: pd.DataFrame, fator: float, fim: int) -> pd.DataFrame:
    """Pirâmides de cinco em cinco anos. `base`: população por grupo no ano `base.name`;
    `revisao`: população por ano e grupo, de onde saem as razões de sobrevivência."""
    ini = int(base.name)
    x = base[GRUPOS].to_numpy(float)
    por_mulher = x[0] / x[MAES].sum()
    out = {ini: x}
    for a in range(ini + PASSO, fim + PASSO, PASSO):
        s0 = revisao.loc[a - PASSO, GRUPOS].to_numpy(float)
        s1 = revisao.loc[a, GRUPOS].to_numpy(float)
        y = np.zeros(len(GRUPOS))
        y[1:16] = x[:15] * s1[1:16] / s0[:15]
        y[16] = (x[15] + x[16]) * s1[16] / (s0[15] + s0[16])
        y[0] = por_mulher * fator * (x[MAES].sum() + y[MAES].sum()) / 2
        out[a] = x = y
    return pd.DataFrame(out, index=GRUPOS).T


def _anual(t: pd.DataFrame) -> pd.DataFrame:
    """Anos entre as pirâmides, por spline cúbica."""
    from scipy.interpolate import CubicSpline

    anos = range(int(t.index[0]), int(t.index[-1]) + 1)
    return pd.DataFrame(CubicSpline(t.index, t.to_numpy())(anos), index=anos, columns=t.columns)


def projetar(
    base: pd.Series, revisao: pd.DataFrame, pico: tuple[int, float], fim: int = 2056
) -> tuple[pd.DataFrame, float]:
    """População anual por grupo e o fator dos nascimentos que reproduz `pico` (ano, total)."""
    from scipy.optimize import brentq

    ano, total = pico

    def erro(f: float) -> float:
        return float(_anual(coortes(base, revisao, f, fim)).loc[ano].sum() - total)

    fator = brentq(erro, 0.5, 1.5)
    return _anual(coortes(base, revisao, fator, fim)), float(fator)
