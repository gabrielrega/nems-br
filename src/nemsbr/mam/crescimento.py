"""Regras de crescimento do PIB e dos setores, usadas na projeção e no teste retroativo.

- Tendência (MAC-2): ln Y(t) = ln Y(b) + ln[W(t)/W(b)] + g·(t − b), com W a população de 15 a 64
  anos e g a taxa média do PIB por pessoa dessa idade desde 2000.
- Função de produção (candidata reprovada em docs/estimacao/macro.md): Y = PTF · K^α · W^(1−α).
- Setores (MAC-4): a produção do setor em relação ao PIB segue a tendência histórica, que perde
  força à razão φ por ano: ln r(t) = ln r(b) + ρ·Σ_{i=1..t−b} φ^i.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

INICIO = 2000
AMORTECIMENTO = 0.9


def soma_amortecida(h: int, fi: float = AMORTECIMENTO) -> float:
    """Σ_{i=1..h} φ^i: quantos anos de tendência cheia equivalem a h anos amortecidos."""
    return fi * (1 - fi**h) / (1 - fi) if fi < 1 else float(h)


def taxa_produtividade(ln_y: pd.Series, ln_w: pd.Series, ini: int, fim: int) -> float:
    """Crescimento médio (log) do PIB por pessoa em idade ativa entre dois anos."""
    return float(((ln_y[fim] - ln_w[fim]) - (ln_y[ini] - ln_w[ini])) / (fim - ini))


def taxa_relativa(ln_r: pd.Series, fim: int) -> float:
    """Tendência média (log) de uma razão, do primeiro ano disponível a `fim`."""
    ini = int(ln_r.first_valid_index())
    return float((ln_r[fim] - ln_r[ini]) / (fim - ini))


def capital(investimento: pd.Series, produto0: float, k0: float, d: float) -> pd.Series:
    """Estoque de capital por inventário permanente, com K/Y inicial `k0` e depreciação `d`."""
    anos = list(investimento.index)
    k = {anos[0]: k0 * produto0}
    for a in anos[1:]:
        k[a] = k[a - 1] * (1 - d) + investimento[a - 1]
    return pd.Series(k)


def funcao_producao(
    y: pd.Series,
    inv: pd.Series,
    ln_w: pd.Series,
    b: int,
    h: int,
    janela: int = 10,
    alfa: float = 0.4,
    d: float = 0.05,
    k0: float = 2.8,
) -> np.ndarray:
    """ln Y(b+1..b+h) − ln Y(b): PTF na tendência da janela e taxa de investimento média dela."""
    k = capital(inv, float(y.iloc[0]), k0, d)
    taxa = float((inv / y).loc[b - janela + 1 : b].mean())
    ptf = np.log(y) - alfa * np.log(k) - (1 - alfa) * ln_w.reindex(y.index)
    ini = max(INICIO, b - janela)
    g = float((ptf[b] - ptf[ini]) / (b - ini))
    kt, it, out = float(k[b]), float(inv[b]), []
    for j in range(1, h + 1):
        kt = kt * (1 - d) + it
        ln = ptf[b] + g * j + alfa * np.log(kt) + (1 - alfa) * ln_w[b + j]
        it = taxa * float(np.exp(ln))
        out.append(ln - np.log(y[b]))
    return np.array(out)
