"""Monta a atividade por macrorregião que reparte o diesel (TDM-11).

Grava dados/base/ibge/atividade_regional.parquet: ano, regiao, variavel e valor, com
  area_plantada   IBGE, PAM (SIDRA 5457): lavouras temporárias e permanentes, hectares, desde 1988
  pib             IBGE, PIB dos municípios por região (SIDRA 5938), R$ mil correntes, desde 2002

Os níveis do PIB são correntes: só as parcelas das regiões no mesmo ano são usadas.

    python scripts/montar_base_regional.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

SIDRA = "https://apisidra.ibge.gov.br/values/t"
REGIOES = {"1": "N", "2": "NE", "3": "SE", "4": "S", "5": "CO"}
FONTES = {
    "ibge_pam_area_regiao": {
        "url": f"{SIDRA}/5457/n2/all/v/8331/p/all/c782/0",
        "arquivo": "pam_area_regiao.json",
        "uso": "área plantada por macrorregião (SIDRA 5457, PAM)",
    },
    "ibge_pib_regiao": {
        "url": f"{SIDRA}/5938/n2/all/v/37/p/all",
        "arquivo": "pib_regiao.json",
        "uso": "PIB a preços correntes por macrorregião (SIDRA 5938)",
    },
}
VARIAVEIS = {"ibge_pam_area_regiao": "area_plantada", "ibge_pib_regiao": "pib"}


def ler(arquivo: Path, variavel: str) -> pd.DataFrame:
    d = pd.DataFrame(json.loads(arquivo.read_text("utf-8"))[1:])
    return pd.DataFrame(
        {
            "ano": d["D3C"].astype(int),
            "regiao": d["D1C"].map(REGIOES),
            "variavel": variavel,
            "valor": pd.to_numeric(d["V"], errors="coerce"),
        }
    ).dropna()


def main() -> int:
    arquivos = baixar(FONTES, RAIZ / "build/fontes/regional")
    df = pd.concat([ler(a, VARIAVEIS[k]) for k, a in arquivos.items()], ignore_index=True)
    completo = df.groupby(["variavel", "ano"]).regiao.transform("nunique") == len(REGIOES)
    df = df[completo].sort_values(["variavel", "ano", "regiao"], ignore_index=True)
    df.to_parquet(RAIZ / "dados/base/ibge/atividade_regional.parquet", index=False)
    registrar(arquivos, FONTES, "# Entradas acrescentadas por scripts/montar_base_regional.py.\n")
    print(df.groupby("variavel").ano.agg(["min", "max", "count"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
