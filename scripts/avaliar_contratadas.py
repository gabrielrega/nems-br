"""Usinas existentes e contratadas da fase 5 contra as do PDE 2035. Grava
docs/estimacao/contratadas.md.

    python scripts/avaliar_contratadas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

import contratadas as c  # noqa: E402
import potencia  # noqa: E402
from avaliar_edificios import _n  # noqa: E402
from calibrar_eletricidade import _figura  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402

ANOS = (2025, 2027, 2028, 2030, 2032, 2035, 2040, 2045, 2050)


def main() -> int:
    u, r = c.ler(RAIZ)
    disp = potencia.disponibilidade(potencia.ler(RAIZ))
    ute, extra, ren = c.termicas(u, r, disp), c.potencia_extra(r), c.renovaveis(u, r)
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    ex, ute_pde = _figura(ger, "Figura 3-6"), _figura(ger, "Figura 3-24") / 1e3
    e = pd.read_parquet(RAIZ / "dados/espelhos/premissas_expansao.parquet")
    receita = e[e.variavel == "eletricidade_receita_reserva"].set_index("ano").valor / 1e3

    linhas = [
        ("gás com contrato", ute.gas / disp["gas"] / 1e3, ex["GAS"]),
        (
            "gás inflexível da Lei 14.182",
            ute.gas_inflexivel / 1e3,
            ute_pde["Gás Natural Inflexível (MW)"],
        ),
        (
            "gás sem contrato, à disposição da ECP",
            ute.gas_livre / disp["gas"] / 1e3,
            ute_pde["Retrofit Térmica (MW)"],
        ),
        ("carvão", ute.carvao / disp["carvao"] / 1e3, ex["CARVAO"]),
        ("óleo e biodiesel", ute.oleo / disp["oleo"] / 1e3, ex["DIESEL / ÓLEO"]),
        ("nuclear", pd.Series(1.99, index=c.ANOS), ex["NUCLEAR"]),
        ("baterias (potência firme)", extra.bateria / 1e3, None),
        ("unidades novas em hidrelétricas (potência firme)", extra.hidro / 1e3, None),
        ("eólica", ren.eolica / 1e3, ex["EOLICA"]),
        ("solar centralizada", ren.solar / 1e3, None),
        ("PCH", ren.pch / 1e3, ex["PCH"]),
        ("receita fixa da reserva, R$ bilhões de 2025", receita, None),
    ]
    novos = r[
        r.fonte.isin(["gas", "gas_inflexivel"])
        & ~r.nucleo.isin(set(u[u.origem == "termica"].nucleo))
    ]
    leilao = r[r.leilao == "02/2026"]
    novo = novos[novos.leilao == "02/2026"].mw_contratado.sum()
    L = [
        "# Usinas existentes e contratadas (gerado)",
        "",
        "Gerado por `scripts/avaliar_contratadas.py`. GW em média no ano. Regras em "
        "`scripts/contratadas.py`; fontes em `dados/base/aneel/README.md`.",
        "",
        "| | " + " | ".join(map(str, ANOS)) + " |",
        "|---|" + "---:|" * len(ANOS),
    ]
    for rot, nosso, pde in linhas:
        L.append(f"| {rot} | " + " | ".join(_n(nosso[a], 1) for a in ANOS) + " |")
        if pde is not None:
            cel = (_n(pde[a], 1) if a in pde.index else "–" for a in ANOS)
            L.append(f"| {rot}, PDE | " + " | ".join(cel) + " |")
    L += [
        "",
        f"O leilão de 18/3/2026 contratou {_n(leilao.mw_contratado.sum() / 1e3, 1)} GW, dos quais "
        f"{_n(novo / 1e3, 1)} de térmicas a gás que o ONS ainda não despacha.",
    ]
    (RAIZ / "docs/estimacao/contratadas.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
