"""O WHAM com o refino do Brasil junto e separado do da América do Sul e Central (WHM-22).

Critério da separação: a soma das duas refinarias fica perto da refinaria única, e o resto do mundo
quase não muda. Compara também a carga do Brasil com a observada pela ANP. Grava
docs/comparacao/weps_refino_brasil.md.

    python scripts/comparar_refino_brasil.py
"""

from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_wham import ANOS, erro_regional, gas, n, petroleo  # noqa: E402

from weps import wham, wham_dados, wham_entradas, wham_tetos  # noqa: E402
from weps.wham_modulo import balancos  # noqa: E402

MOSTRA = [2022, 2025, 2030, 2035, 2040, 2050]


def um(refino: str):
    d = wham_dados.carregar(RAIZ, refino_brasil=refino)
    e = wham_entradas.carregar(RAIZ, d, [2021, *ANOS])
    d = wham_tetos.aplicar(RAIZ, d, e.gas_hist)
    return d, e, wham.rodar(d, e, ANOS)


def carga(d, r) -> pd.DataFrame:
    t = {
        a: {
            x: sum(v for k, v in r[a].fluxo.items() if k[1] == x and k[2] in wham.PETROLEO)
            for x in d.refino
        }
        for a in ANOS
    }
    return pd.DataFrame(t)


def main() -> int:
    with ProcessPoolExecutor(2) as ex:
        (d0, e, r0), (d1, _, r1) = ex.map(um, ["junto", "separado"])
    a, b = carga(d0, r0), carga(d1, r1)
    x = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    x = x[x.materia_prima.str.startswith("petroleo")].groupby("ano").m3.sum()
    anp = {k: v * 6.28981 / (366 if k % 4 == 0 else 365) / 1e6 for k, v in x.items() if k <= 2025}

    def linha(nome, valores, casas=2):
        return f"| {nome} | " + " | ".join(n(v, casas) for v in valores) + " |"

    cab = " | ".join(map(str, MOSTRA))
    soma = b.loc["ref_BRZ"] + b.loc["ref_CSA"]
    dif = (soma - a.loc["ref_CSA"]).abs()
    doc = [
        "# Refino do Brasil separado no WHAM",
        "",
        "Gerado por `scripts/comparar_refino_brasil.py`. Caso de referência do IEO2023, carga de "
        "petróleo em milhões de b/d.",
        "",
        f"| | {cab} |",
        "|---|" + "---:|" * len(MOSTRA),
        linha("Refinaria única da região", a.loc["ref_CSA", MOSTRA]),
        linha("Separadas: Brasil", b.loc["ref_BRZ", MOSTRA]),
        linha("Separadas: resto da região", b.loc["ref_CSA", MOSTRA]),
        linha("Separadas: soma", soma[MOSTRA]),
        "",
        f"Maior diferença entre a soma e a refinaria única: {n(dif.max(), 2)} em {dif.idxmax()}.",
        "",
        "## Contra o observado pela ANP",
        "",
        "| Ano | ANP | Separado | Parcela fixa de 39,6% |",
        "|---|---:|---:|---:|",
    ]
    for ano in range(2022, 2026):
        p = d0.refino_para_ieo["BRZ", "ref_CSA"]
        doc.append(
            f"| {ano} | {n(anp[ano], 2)} | {n(b.loc['ref_BRZ', ano], 2)} | "
            f"{n(p * a.loc['ref_CSA', ano], 2)} |"
        )
    doc += ["", "## O que muda no resto", "", "| | Junto | Separado |", "|---|---:|---:|"]
    for nome, f in (("petróleo", petroleo), ("gás", gas)):
        (m0, y), (m1, _) = f(d0, e, r0), f(d1, e, r1)
        doc.append(
            f"| Diferença média por região contra a EIA, {nome} | "
            f"{n(100 * erro_regional(m0, y))}% | {n(100 * erro_regional(m1, y))}% |"
        )
        t = (m1 - m0).abs()[[k for k in ANOS if k >= 2023]].stack()
        doc.append(f"| Maior mudança numa região, {nome} | | {n(t.max(), 2)} ({t.idxmax()[0]}) |")
    doc += [
        "",
        "## Comércio do Brasil com a refinaria própria",
        "",
        f"| Milhões de b/d | {cab} |",
        "|---|" + "---:|" * len(MOSTRA),
    ]
    liq = [
        balancos(d1, e, r1[k])["weps_petroleo_importacao_liquida"]["BRZ", "total"] for k in MOSTRA
    ]
    der = [
        sum(v for k, v in r1[ano].fluxo.items() if k[1] == "dem_BRZ" and k[2] in wham.PRODUTOS)
        - sum(v for k, v in r1[ano].fluxo.items() if k[0] == "ref_BRZ")
        for ano in MOSTRA
    ]
    doc += [
        linha("Importação líquida de petróleo", liq),
        linha("Importação líquida de derivados", der),
        "",
    ]
    (RAIZ / "docs/comparacao/weps_refino_brasil.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
