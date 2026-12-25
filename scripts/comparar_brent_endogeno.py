"""Brent endógeno (WHM-21) com hipóteses diferentes de capacidade da Opep do Oriente Médio.

Grava docs/comparacao/brent_endogeno.md. Leva cerca de 20 minutos.

    python scripts/comparar_brent_endogeno.py
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from comparar_ligacao_brasil import n, rodar  # noqa: E402

MOSTRA = [2030, 2035, 2040, 2045, 2050]
CASOS = {
    "Sem limite (cenário de referência)": ("nems_weps", {}),
    "Constante em 27,9 (AIE, 2025)": ("nems_weps_brent", {}),
    "Cresce 1% ao ano": ("nems_weps_brent", {"crescimento_capacidade_opep": 1}),
    "25 milhões de b/d": ("nems_weps_brent", {"capacidade_opep": 25}),
    "Constante em 27,9, piso no Brent alto": ("nems_weps_brent", {"cenario_brent": "alto"}),
}
TABELAS = [
    ("Brent, US$ de 2025 por barril", ("brent", "MUNDO", "total"), 0),
    (
        "Petróleo da Opep do Oriente Médio, milhões de b/d",
        ("weps_petroleo_producao", "MID_OPEC", "total"),
        1,
    ),
    ("Petróleo dos Estados Unidos, milhões de b/d", ("weps_petroleo_producao", "USA", "total"), 1),
    ("Petróleo do Brasil, milhões de b/d", ("weps_petroleo_producao", "BRZ", "total"), 2),
    ("Emissões do Brasil, Mt de CO2 equivalente", ("emissoes", "BR", "total"), 0),
]


def um(caso: tuple[str, dict]):
    return rodar(caso[0], **caso[1])


def main() -> int:
    with ProcessPoolExecutor(2) as ex:
        res = dict(zip(CASOS, ex.map(um, CASOS.values()), strict=True))
    doc = [
        "# Brent pela capacidade da Opep do Oriente Médio",
        "",
        "Gerado por `scripts/comparar_brent_endogeno.py`. O cenário de Brent do NEMS-BR é o piso; "
        "o preço sobe quando a produção pedida aos cinco países passa da capacidade deles. O resto "
        "do mundo reage como nos três casos de preço do IEO2023.",
    ]
    for titulo, chave, casas in TABELAS:
        doc += [
            "",
            f"## {titulo}",
            "",
            "| Capacidade | " + " | ".join(map(str, MOSTRA)) + " |",
            "|---|" + "---:|" * len(MOSTRA),
        ]
        for nome, t in res.items():
            x = t.loc[chave]
            doc.append(f"| {nome} | " + " | ".join(n(x[a], casas) for a in MOSTRA) + " |")
    doc += ["", "## Primeiro ano em que a capacidade aperta", ""]
    for nome, t in res.items():
        if ("brent_equilibrio", "MUNDO", "total") not in t.index:
            continue
        acima = (
            t.loc[("brent", "MUNDO", "total")] > 1.001 * t.loc[("brent_cenario", "MUNDO", "total")]
        )
        excesso = t.loc[("opep_excesso", "MUNDO", "total")].max()
        quando = str(acima[acima].index.min()) if acima.any() else "nunca"
        doc.append(f"- {nome}: {quando}. Maior excesso no preço máximo: {n(excesso, 2)}.")
    doc.append("")
    (RAIZ / "docs/comparacao/brent_endogeno.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
