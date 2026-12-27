"""Preço do gás do WHAM com a demanda pronta do IEO2023, nos três casos de petróleo (W3-13).

É a referência da volta do preço do gás para a demanda: com a W3 ligada, só conta a distância do
preço da rodada para este, no mesmo Brent. É resultado do porte, e não dado da EIA.

    python scripts/weps_gas_referencia.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from weps import wham, wham_dados, wham_entradas, wham_tetos  # noqa: E402
from weps.wham_modulo import precos_ieo  # noqa: E402

ANOS = list(range(2021, 2051))


def main() -> int:
    dados = wham_dados.carregar(RAIZ, "paises", "separado")
    ref = wham_entradas.carregar(RAIZ, dados, ANOS)
    dados = wham_tetos.aplicar(RAIZ, dados, ref.gas_hist)
    ajuste = wham.ajuste_precos(dados, ref, ref.precos_gas_2021)
    linhas = []
    for caso in ("R", "HP", "LP"):
        e, antes = wham_entradas.carregar(RAIZ, dados, ANOS, caso), None
        for a in ANOS[1:]:
            antes = wham.resolver_passadas(dados, e, a, wham.demanda_do_ano(e, a), antes)
            atacado = wham.precos_atacado(dados, e, antes.resultado)
            p = precos_ieo(e, wham.precos_finais(dados, atacado, ajuste))
            linhas += [(caso, r, a, round(x, 4)) for (r, c), x in p.items() if c == "natgas"]
    t = pd.DataFrame(linhas, columns=["caso", "regiao", "ano", "preco"])
    t.to_parquet(RAIZ / "dados/parametros/weps_gas_referencia.parquet", index=False)
    print(t.pivot_table(index="regiao", columns="caso", values="preco").round(2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
