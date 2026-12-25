"""Tetos do Brasil no WHAM: picos de petróleo e de gás da última rodada de referência do NEMS-BR.

Reescreve o bloco `brasil` de dados/parametros/weps_tetos_producao.yaml.

    nems rodar config/rodadas/fase5.yaml
    python scripts/calibrar_tetos_wham.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "dados/parametros/weps_tetos_producao.yaml"
MARCA = "\n# Brasil: "


def pico(e: pd.DataFrame, variavel: str) -> tuple[float, int]:
    x = e[(e.variavel == variavel) & (e.setor == "total")].groupby("ano").valor.sum()
    return float(x.max()), int(x.idxmax())


def main() -> int:
    rodadas = sorted((RAIZ / "rodadas").glob("*_fase5/estado.parquet"))
    if not rodadas:
        print("rode antes: nems rodar config/rodadas/fase5.yaml")
        return 1
    e = pd.read_parquet(rodadas[-1])
    oleo, ano_oleo = pico(e, "producao_petroleo")
    gas, ano_gas = pico(e, "producao_gas_liquida")
    texto = ARQUIVO.read_text("utf-8").split(MARCA)[0].rstrip("\n")
    texto += (
        f"\n{MARCA[1:]}picos da rodada de referência do NEMS-BR (fase 5), pelo script "
        f"calibrar_tetos_wham.py.\n"
        f"brasil:\n"
        f"  petroleo_mbd: {oleo / 1000:.2f}  # {ano_oleo}\n"
        f"  gas_bcfd: {gas * 0.0353147:.2f}  # {ano_gas}; líquida de reinjeção e consumo próprio\n"
    )
    ARQUIVO.write_text(texto, "utf-8")
    print(texto[texto.index(MARCA[1:]) :])
    return 0


if __name__ == "__main__":
    sys.exit(main())
