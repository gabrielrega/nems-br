"""A fase 5 do NEMS-BR sozinha e ligada ao WHAM, em três cenários de Brent.

Grava docs/comparacao/nems_weps.md. Leva cerca de 12 minutos.

    python scripts/comparar_nems_weps.py
"""

from __future__ import annotations

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from comparar_ligacao_brasil import n, rodar  # noqa: E402

CENARIOS = {"referencia": "Referência", "alto": "Brent alto", "baixo": "Brent baixo"}
MOSTRA = [2026, 2030, 2035, 2040, 2050]
BBL_MIL_M3 = 6.2898 / 365

NO_BRASIL = [
    ("Diesel importado, US$ de 2025/b", ("iem_preco_derivado", "BR", "oleo_diesel_importacao"), 1),
    ("Gasolina exportada, US$ de 2025/b", ("iem_preco_derivado", "BR", "gasolina_a_exportacao"), 1),
    ("Diesel A consumido, mil b/d", ("derivados_demanda", "BR", "oleo_diesel"), BBL_MIL_M3),
    ("Gasolina A consumida, mil b/d", ("derivados_demanda", "BR", "gasolina_a"), BBL_MIL_M3),
    ("Importação de diesel, mil b/d", ("comercio_volume", "BR", "oleo_diesel_importacao"), 1),
    ("Emissões, Mt de CO2 equivalente", ("emissoes", "BR", "total"), 1),
]
NO_MUNDO = [
    (
        "Margem do refino, diferença para 2025, US$ de 2025/b",
        ("wham_margem_refino", "MUNDO", "total"),
    ),
    ("Petróleo, Brasil", ("weps_petroleo_producao", "BRZ", "total")),
    ("Petróleo, Opep do Oriente Médio", ("weps_petroleo_producao", "MID_OPEC", "total")),
    ("Petróleo, Estados Unidos", ("weps_petroleo_producao", "USA", "total")),
    ("Demanda não atendida", ("wham_demanda_nao_atendida", "MUNDO", "total")),
]


def main() -> int:
    com = {c: rodar("nems_weps", cenario_brent=c) for c in CENARIOS}
    sem = {c: rodar("fase5", cenario_brent=c) for c in CENARIOS}
    cab = " | ".join(map(str, MOSTRA)) + " |"
    doc = [
        "# NEMS-BR e WHAM na mesma rodada",
        "",
        "Gerado por `scripts/comparar_nems_weps.py`. *Ligado*: `nems_weps`. *Sozinho*: `fase5`. Os "
        "dois modelos usam o Brent do NEMS-BR; o resto do mundo são os casos do IEO2023, "
        "interpolados para esse Brent. Petróleo no mundo em milhões de b/d. "
        "No comércio de derivados, o WHAM conta 0,20 milhão de b/d a mais de importação líquida do "
        "Brasil: é o que abastece navios e aviões em rota internacional, demanda para a EIA e "
        "exportação para o NEMS-BR.",
    ]
    for c, nome in CENARIOS.items():
        b = com[c].loc[("brent", "MUNDO", "total")]
        doc += [
            "",
            f"## {nome}",
            "",
            "Brent, US$ de 2025: " + "; ".join(f"{n(b[a], 0)} em {a}" for a in MOSTRA) + ".",
            "",
            f"| No Brasil | Rodada | {cab}",
            "|---|---|" + "---:|" * len(MOSTRA),
        ]
        for titulo, chave, escala in NO_BRASIL:
            for rotulo, t in (("ligado", com[c]), ("sozinho", sem[c])):
                x = t.loc[chave] * escala
                doc.append(
                    f"| {titulo if rotulo == 'ligado' else ''} | {rotulo} | "
                    + " | ".join(n(x[a]) for a in MOSTRA)
                    + " |"
                )
        doc += ["", f"| No mundo | {cab}", "|---|" + "---:|" * len(MOSTRA)]
        for titulo, chave in NO_MUNDO:
            x = com[c].loc[chave]
            doc.append(f"| {titulo} | " + " | ".join(n(x[a], 2) for a in MOSTRA) + " |")
        mundo = com[c].loc["weps_petroleo_producao"].xs("total", level="setor").sum()
        doc.append("| Petróleo, mundo | " + " | ".join(n(mundo[a], 1) for a in MOSTRA) + " |")
        t = com[c]
        vol = t.loc["comercio_volume"].loc["BR"] / 1000
        fora = [k for k in vol.index if k.startswith(("petroleo_", "coque_"))]
        sinal = {k: 1 if k.endswith("_importacao") else -1 for k in vol.index}
        cru = vol.loc["petroleo_importacao"] - vol.loc["petroleo_exportacao"]
        der = sum(sinal[k] * vol.loc[k] for k in vol.index if k not in fora)
        doc += [
            "",
            f"| Comércio do Brasil, importação líquida, milhões de b/d | Modelo | {cab}",
            "|---|---|" + "---:|" * len(MOSTRA),
        ]
        for nome_v, var, nems in (
            ("Petróleo", "weps_petroleo_importacao_liquida", cru),
            ("Derivados, sem coque", "weps_derivados_importacao_liquida", der),
        ):
            for rotulo, x in (("WHAM", t.loc[(var, "BRZ", "total")]), ("NEMS-BR", nems)):
                doc.append(
                    f"| {nome_v if rotulo == 'WHAM' else ''} | {rotulo} | "
                    + " | ".join(n(x[a], 2) for a in MOSTRA)
                    + " |"
                )
    doc.append("")
    (RAIZ / "docs/comparacao/nems_weps.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
