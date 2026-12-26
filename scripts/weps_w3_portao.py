"""Portão da W3: a resposta dos módulos contra os casos de PIB e de petróleo do IEO2023.

Grava docs/comparacao/weps_w3.md só com variações em relação à referência.

    python scripts/weps_w3_portao.py
"""
# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from weps.w3_portao import comparar  # noqa: E402

CASO = {"HM": "PIB alto", "LM": "PIB baixo", "HP": "Petróleo caro", "LP": "Petróleo barato"}


def pct(x: float) -> str:
    v = round(100 * (x - 1), 1) + 0
    return f"{v:+.1f}%".replace(".", ",").replace("-", "−").replace("+0,0", "0,0")


def main() -> int:
    t = comparar(RAIZ)
    linhas = [
        "# W3: resposta dos módulos contra os casos do IEO2023",
        "",
        "Gerado por `scripts/weps_w3_portao.py`. Cada módulo recebe a macro do caso, parte da",
        "referência e calcula a variação. Ao lado, a variação publicada. Total das regiões, fora os",
        "EUA e o Brasil.",
        "",
        "Edifícios, indústria e transportes não usam estes casos na conta. A eletricidade usa os de",
        "PIB alto e baixo para tirar a resposta marginal; por isso, nela, o teste que vale é o dos",
        "casos de petróleo caro e barato. O carvão recebe o consumo do caso e reparte a produção.",
        "",
        "| Módulo | Caso | 2030 | EIA | 2040 | EIA | 2050 | EIA |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for (modulo, caso), g in t.groupby(["modulo", "caso"], sort=False):
        g = g.set_index("ano")
        cel = [f"{pct(g.calculado[a])} | {pct(g.publicado[a])}" for a in (2030, 2040, 2050)]
        linhas.append(f"| {modulo.capitalize()} | {CASO[caso]} | " + " | ".join(cel) + " |")
    linhas.append("")
    (RAIZ / "docs/comparacao/weps_w3.md").write_text("\n".join(linhas), "utf-8")
    print("\n".join(linhas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
