"""Critério de convergência do WEPS: a "média de notas" (GPA).

Porte de wepsmain.py (GPAGen, linha 166; convergecheck, linha 261) e da documentação do
Convergence Module (EIA, 2020). Para cada valor, a variação proporcional entre duas rodadas
vira uma nota de 0 a 4:

    nota = min(4, max(0, 5 − |x_atual / x_anterior − 1| / tolerância))

Antes da razão, valores entre 0 e o piso (2 trilhões de Btu nas quantidades) sobem para o
piso, para que valores pequenos não pesem. Entram na média só as séries (região, setor) com
tolerância menor que 1 (biomassa e solar têm tolerância 1 e ficam fora) e sem nenhuma variação
de 100% ou mais (wepsmain.py:208). A média por região e ano
precisa passar de 3,5 em todas as regiões, nos anos de 3 em 3 a partir do último histórico.

Na W1, a mesma conta compara o porte com o restart convergido do IEO2023 (o ponto fixo).
"""

from __future__ import annotations

import pandas as pd

GPA_CONVERGIDO = 3.5


def notas(
    atual: pd.Series, anterior: pd.Series, tolerancia: pd.Series, piso: float = 2.0
) -> pd.DataFrame:
    """Séries com o mesmo índice (regiao, setor, ano). Devolve variação, tolerância e nota."""
    a = atual.where(~((atual > 0) & (atual < piso)), piso)
    a = a.where(~((a < 0) & (a > -piso)), -piso)
    b = anterior.where(~((anterior > 0) & (anterior < piso)), piso)
    b = b.where(~((b < 0) & (b > -piso)), -piso)
    var = (a / b - 1).fillna(0.0)
    var = var.mask(var.abs() == float("inf"), 1.0)
    tol = tolerancia.reindex(var.index).fillna(1.0)
    nota = (5.0 - (var / tol).abs()).clip(lower=0.0, upper=4.0)
    return pd.DataFrame({"variacao": var, "tolerancia": tol, "nota": nota})


def gpa_regional(tabela: pd.DataFrame) -> pd.DataFrame:
    """Média das notas por região e ano (wepsmain.py:208): só séries (região, setor) com
    tolerância < 1 e sem variação ≥ 1 em nenhum ano."""
    t = tabela.reset_index()
    fora = t.groupby(["regiao", "setor"]).agg(tol=("tolerancia", "max"), var=("variacao", "max"))
    fora = fora[(fora["tol"] >= 1) | (fora["var"] >= 1)].index
    t = t.set_index(["regiao", "setor"])
    t = t[~t.index.isin(fora)].reset_index()
    return t.groupby(["regiao", "ano"])["nota"].mean().unstack("ano")


def anos_de_checagem(ultimo_historico: int, ultimo: int) -> list[int]:
    """range(LHYr, LMYr, 3), como em wepsmain.py:26."""
    return list(range(ultimo_historico, ultimo, 3))


def convergiu(gpa: pd.DataFrame, anos: list[int], limite: float = GPA_CONVERGIDO) -> bool:
    cols = [a for a in anos if a in gpa.columns]
    return bool((gpa[cols] > limite).all().all())
