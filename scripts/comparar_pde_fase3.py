"""Compara uma rodada da fase 3 com o PDE 2035 (abastecimento de derivados) e grava
docs/comparacao/pde2035_refino.md.

    nems rodar config/rodadas/fase3.yaml
    python scripts/comparar_pde_fase3.py [pasta_da_rodada]
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
ANOS = [2026, 2030, 2035]
PARES = [  # (rótulo, tabela do PDE, coluna, variável do modelo, setor)
    ("Diesel A: produção", "balanco_diesel_a", "producao", "refino_producao", "oleo_diesel"),
    ("Diesel A: demanda", "balanco_diesel_a", "demanda", "derivados_demanda", "oleo_diesel"),
    ("Gasolina A: produção", "balanco_gasolina_a", "producao", "refino_producao", "gasolina_a"),
    ("Gasolina A: demanda", "balanco_gasolina_a", "demanda", "derivados_demanda", "gasolina_a"),
    ("QAV: produção", "balanco_qav", "producao", "refino_producao", "querosene_de_aviacao"),
    ("GLP: produção", "balanco_glp", "producao", "refino_producao", "glp"),
    ("Nafta: produção", "balanco_nafta", "producao", "refino_producao", "nafta"),
    (
        "Óleo combustível: produção",
        "balanco_oleo_combustivel",
        "producao",
        "refino_producao",
        "oleo_combustivel",
    ),
]


def main() -> int:
    pasta = (
        Path(sys.argv[1]) if len(sys.argv) > 1 else sorted((RAIZ / "rodadas").glob("*_fase3"))[-1]
    )
    e = pd.read_parquet(pasta / "estado.parquet")
    e = e[e.regiao == "BR"]
    linhas = [
        "| item | ano | PDE 2035 (mil m³/d) | NEMS-BR (mil m³/d) | diferença |",
        "|---|---:|---:|---:|---:|",
    ]
    grandes = []
    for rotulo, tabela, col, var, setor in PARES:
        pde = pd.read_parquet(RAIZ / f"dados/base/pde2035/{tabela}.parquet").set_index("ano")[col]
        for ano in ANOS:
            dias = 366 if ano % 4 == 0 else 365
            m = e[(e.variavel == var) & (e.setor == setor) & (e.ano == ano)].valor.iloc[0] / dias
            d = m / pde.loc[ano] - 1
            linhas.append(f"| {rotulo} | {ano} | {pde.loc[ano]:.1f} | {m:.1f} | {d:+.1%} |")
            if abs(d) > 0.05:
                grandes.append(f"{rotulo} em {ano} ({d:+.1%})")
    texto = (
        f"# NEMS-BR (fase 3, refino) contra o PDE 2035\n\nGerado por "
        f"`scripts/comparar_pde_fase3.py` a partir da rodada `{pasta.name}` (Brent: "
        "cenário sintético de referência, não o do PDE).\n\n"
        + "\n".join(linhas)
        + "\n\nDiferenças acima de 5%: "
        + ("; ".join(grandes) if grandes else "nenhuma")
        + ". As explicações estão em `docs/rastreabilidade/lfmm.md`, seção "
        '"Comparação com o PDE 2035".\n'
    )
    saida = RAIZ / "docs/comparacao/pde2035_refino.md"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(texto, encoding="utf-8")
    print(texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
