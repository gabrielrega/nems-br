"""Extrai do PDE 2035 (capítulo 10) as emissões do sistema energético, em milhões de t de CO2 eq.

Lê build/fontes/pde_relatorio_final.zip (scripts/montar_base_fase2.py baixa) e grava
dados/base/pde2035/emissoes.parquet (figura, setor, ano, valor).

    python scripts/montar_base_emissoes.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _figura  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402

NOMES = {
    "Transportes": "transportes",
    "Industrial": "industrial",
    "Setor elétrico": "eletrico",
    "Setor Energético": "setor_energetico",
    "Agropecuário": "agropecuario",
    "Residencial": "residencial",
    "Emissões Fugitivas": "fugitivas",
    "Comercial": "comercial",
    "Público": "publico",
    "Total": "total",
    "Autoprodução": "autoproducao",
    "SIN": "eletrico_sin",
    "Sistemas Isolados": "isolados",
    "Gás natural": "gas_natural",
    "Carvão vapor": "carvao_vapor",
    "Óleo diesel": "oleo_diesel",
    "Gasolina": "gasolina",
    "GLP": "glp",
    "Coque de petróleo": "coque_de_petroleo",
    "Outros": "outros",
}


def main() -> int:
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    cap = mercado._arquivo(final, "10_An")
    partes = []
    for fig in ("10-1", "10-2", "10-3"):
        t = _figura(cap, f"Figura {fig}")
        t.columns = [NOMES[str(c).split(" (")[0].strip()] for c in t.columns]
        t = t.rename_axis("ano").reset_index().melt("ano", var_name="setor", value_name="valor")
        partes.append(t.assign(figura=fig))
    df = pd.concat(partes)[["figura", "setor", "ano", "valor"]].astype({"ano": int, "valor": float})
    df.to_parquet(RAIZ / "dados/base/pde2035/emissoes.parquet", index=False)
    print(df.pivot_table(index=["figura", "setor"], columns="ano", values="valor").round(1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
