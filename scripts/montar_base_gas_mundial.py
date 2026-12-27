"""Monta o preço do GNL importado pelo Brasil e os preços mundiais do gás e do petróleo (2009–2025).

O preço do Brasil vem da tabela "Dispêndio com importação e valores médios do gás natural importado"
do Anuário Estatístico da ANP (duas edições). Os mundiais são as séries do FMI publicadas pelo FRED:
gás na Europa, GNL na Ásia, Henry Hub (EIA) e Brent. Grava
dados/base/mundo/gas_precos_anual.parquet, em US$ correntes, e refaz os testes de
docs/estimacao/preco_gas_mundial.md.

    python scripts/montar_base_gas_mundial.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_gas import URL  # noqa: E402
from montar_base_precos import baixar, registrar  # noqa: E402

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
SERIES = {
    "gnl_asia": "PNGASJPUSDM",
    "gas_europa": "PNGASEUUSDM",
    "henry_hub": "MHHNGSP",
    "brent": "POILBREUSDM",
}
ANP = {
    2019: ("2019/anuario-2019-tabela-2-58.xls", 2009, 2015),
    2026: ("2026/secao-2/t2-66.xls", 2016, 2025),
}
MMBTU_POR_MIL_M3 = 9400 * 1000 / 252_000  # 9.400 kcal/m³, o do Boletim do MME
SAIDA = RAIZ / "dados/base/mundo/gas_precos_anual.parquet"
ANOS = list(range(2009, 2026))


def ler_anp(caminho: Path) -> pd.DataFrame:
    x = pd.read_excel(caminho, header=None).dropna(how="all").reset_index(drop=True)
    nomes = x[0].astype(str)
    anos = x.iloc[2, 1:11].astype(float).astype(int).to_list()
    linhas = x.index[nomes.str.startswith("Valor médio")]
    if len(linhas) != 2:
        raise SystemExit(f"{caminho.name}: a tabela mudou de formato")
    return pd.DataFrame(
        {
            n: x.iloc[i, 1:11].astype(float).to_numpy() / MMBTU_POR_MIL_M3
            for n, i in zip(("brasil_gasoduto", "brasil_gnl"), linhas, strict=True)
        },
        index=anos,
    )


def erro(y: pd.Series, x: pd.Series, k: float, partida: int) -> float:
    """Erro médio, em log, de levar o preço de cada ano a todos os seguintes com ln p = k · ln x."""
    e = [
        abs(y[b] + k * (x[t] - x[b]) - y[t])
        for b in y.index
        for t in y.index
        if t > b and b >= partida
    ]
    return float(np.mean(e))


def testes(t: pd.DataFrame) -> pd.DataFrame:
    ipc = pd.read_parquet(RAIZ / "dados/base/eua/cpi_anual.parquet").set_index("ano").valor
    ln = np.log(t.mul(ipc[2025] / ipc.reindex(t.index), axis=0))
    linhas = {}
    for y in ("brasil_gnl", "brasil_gasoduto", "gnl_asia", "gas_europa", "henry_hub"):
        for p in (2009, 2015):
            linhas[y, p] = {
                "parado": erro(ln[y], ln.brent, 0, p),
                "brent": erro(ln[y], ln.brent, 1, p),
                "gnl_asia": erro(ln[y], ln.gnl_asia, 1, p),
            }
    return pd.DataFrame(linhas).T


def main() -> int:
    fontes = {
        f"anp_anuario{e}_valor_gas_importado": {
            "url": URL + c,
            "arquivo": f"anuario{e}_valor_gas_importado.xls",
            "uso": f"valor médio do gás e do GNL importados, {a}–{b} (Anuário da ANP)",
        }
        for e, (c, a, b) in ANP.items()
    }
    arquivos = baixar(fontes, RAIZ / "build/fontes/gas")
    t = pd.concat(
        [
            ler_anp(arquivos[f"anp_anuario{e}_valor_gas_importado"]).loc[a:b]
            for e, (_, a, b) in ANP.items()
        ]
    )
    for n, s in SERIES.items():
        x = pd.read_csv(FRED + s, na_values=".")
        ano = pd.to_datetime(x.iloc[:, 0]).dt.year
        t[n] = x.iloc[:, 1].groupby(ano).mean().reindex(t.index)
    if list(t.index) != ANOS or t.isna().any().any():
        raise SystemExit("faltam anos nos preços do gás")
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    t.rename_axis("ano").reset_index().melt("ano", var_name="serie", value_name="valor").to_parquet(
        SAIDA, index=False
    )
    registrar(arquivos, fontes, "# Preço do gás importado: scripts/montar_base_gas_mundial.py.\n")
    print(t.round(1).to_string())
    print(testes(t).round(2).to_string())
    rel = t.gnl_asia / t.brent
    print("GNL da Ásia / Brent, 2025 = 1:", (rel / rel[2025]).round(2).to_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
