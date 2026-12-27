"""Preço mundial do carvão térmico e o teste do custo das usinas brasileiras a carvão.

A série é a do FMI publicada pelo FRED (Austrália, US$ correntes por tonelada). Grava
dados/base/mundo/carvao_preco_anual.parquet e refaz os testes de docs/estimacao/preco_carvao.md.

    python scripts/montar_base_carvao_mundial.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_gas_mundial import FRED  # noqa: E402

BASE = RAIZ / "dados/base"
SAIDA = BASE / "mundo/carvao_preco_anual.parquet"
IMPORTADO = [163, 167, 176]  # Pecém II, Pecém I e Itaqui (código do ONS)
NACIONAL = [24, 25, 27]  # Jorge Lacerda C, B e A2, com CVU em todos os anos
ANOS = range(2013, 2026)


def media_anual(caminho: str, coluna: str) -> pd.Series:
    return pd.read_parquet(BASE / caminho).groupby("ano")[coluna].mean()


def erro(y: pd.Series, x: pd.Series, k: float, sem: tuple = ()) -> float:
    pares = [(b, t) for b in y.index for t in y.index if t > b and b not in sem and t not in sem]
    return float(np.mean([abs(y[b] + k * (x[t] - x[b]) - y[t]) for b, t in pares]))


def main() -> int:
    x = pd.read_csv(FRED + "PCOALAUUSDM", na_values=".")
    ano = pd.to_datetime(x.iloc[:, 0]).dt.year
    usd = x.iloc[:, 1].groupby(ano).mean().loc[1995:2025]
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    usd.rename_axis("ano").rename("valor").reset_index().to_parquet(SAIDA, index=False)

    ipca = media_anual("ibge/ipca_mensal.parquet", "ipca")
    real = ipca[2025] / ipca
    ln_mundo = np.log(usd * media_anual("bcb/cambio_mensal.parquet", "cambio") * real)
    u = pd.read_parquet(BASE / "ons/usinas_termicas_anual.parquet")
    for nome, codigos in (("importado", IMPORTADO), ("nacional", NACIONAL)):
        cvu = u[u.codigo.isin(codigos)].groupby(["ano", "codigo"]).cvu.mean().groupby("ano").mean()
        y = np.log(cvu * real).loc[ANOS[0] : ANOS[-1]]
        b = np.polyfit(ln_mundo.loc[y.index], y, 1)[0]
        erros = {k: round(erro(y, ln_mundo, k), 2) for k in (0, 0.9, 1)}
        sem = {k: round(erro(y, ln_mundo, k, (2021, 2022)), 2) for k in (0, 0.9, 1)}
        print(f"{nome}: elasticidade {b:.2f}; erro {erros}; sem 2021 e 2022 {sem}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
