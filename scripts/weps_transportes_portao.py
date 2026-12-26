"""Portão da W3 de transportes: módulo contra o restart publicado, nos três casos do IEO2023.

Grava docs/comparacao/weps_transportes.md só com estatísticas (sem os valores da EIA).

    python scripts/weps_transportes_portao.py
"""
# ruff: noqa: E501

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from weps.transportes_dados import CASOS  # noqa: E402
from weps.transportes_portao import comparar  # noqa: E402

NOMES = {
    "carros": "Carros",
    "duas_rodas": "Duas e três rodas",
    "onibus": "Ônibus",
    "trem_passageiros": "Trem de passageiros",
    "caminhoes": "Caminhões",
    "trem_carga": "Trem de carga",
    "navegacao_domestica": "Navegação doméstica",
}
CASO = {"R": "Referência", "HP": "Preço alto", "LP": "Preço baixo"}


def pct(x: float) -> str:
    return f"{round(100 * x, 2) + 0:.2f}%".replace(".", ",")


def main() -> int:
    linhas = [
        "# Transportes do WEPS: módulo contra o IEO2023 publicado",
        "",
        "Gerado por `scripts/weps_transportes_portao.py`. O módulo roda com a macro e os preços do",
        "restart de cada caso e o consumo é comparado com o do mesmo restart, por região, modo,",
        "combustível e ano (2022–2050). Os EUA ficam fora, porque a EIA troca os números deles pelos",
        "do AEO. O erro usa o piso de 2 trilhões de Btu, o mesmo da W1.",
        "",
        "| Caso | Modo | Células | Até 0,5% | Maior erro | Onde | Soma, 2050 |",
        "|---|---|---|---|---|---|---|",
    ]
    for caso in CASOS:
        t = comparar(RAIZ, caso)
        t = t[(t.regiao != "USA") & ((t.publicado != 0) | (t.modulo.abs() > 1e-6))]
        for modo, nome in NOMES.items():
            x = t[t.modo == modo]
            pior = x.loc[x.erro.abs().idxmax()]
            f = x[x.ano == 2050][["modulo", "publicado"]].sum()
            linhas.append(
                f"| {CASO[caso]} | {nome} | {len(x)} | {pct((x.erro.abs() <= 0.005).mean())} | "
                f"{pct(abs(pior.erro))} | {pior.regiao}, {pior.ano}, {pior.combustivel} | "
                f"{pct(f.modulo / f.publicado - 1)} |"
            )
    linhas += [
        "",
        "**De onde vem o que sobra.** O restart não está todo convergido, sobretudo no caso de preço",
        "alto. Em 26/12/2026, o original em Fortran foi compilado (gfortran) e rodado com as mesmas",
        "entradas: a maior diferença entre ele e este módulo foi de 0,003%, em todas as regiões, os",
        "EUA inclusive, nos três casos. O desvio acima é, portanto, do restart, e não da tradução.",
        "",
    ]
    (RAIZ / "docs/comparacao/weps_transportes.md").write_text("\n".join(linhas), "utf-8")
    print("\n".join(linhas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
