"""Monta a capacidade de refino realizada, por refinaria e ano (teste retroativo, etapa 5.3).

Junta três edições do Anuário Estatístico da ANP (tabela "Evolução da capacidade de refino, segundo
refinarias"): 2005–2010 da edição de 2015, 2011–2015 da de 2021 e 2016–2025 da de 2026. Nos anos em
comum, confere uma edição com a outra. Grava dados/base/anp/refino_capacidade_anual.parquet (ano,
refinaria, capacidade nominal em mil b/d) e registra as fontes em dados/base/fontes.yaml.

    python scripts/montar_base_refino.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

from nemsbr.retro import historico as h  # noqa: E402

URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/publicacoes/anuario-estatistico/"
    "arquivos-anuario-estatistico-"
)
USO = "capacidade nominal de refino por refinaria, {} (Anuário da ANP)"
# edição: (caminho, primeiro e último ano usados, anos na tabela)
EDICOES = {
    2015: ("2015/76564.xls", 2005, 2010, "2005–2014"),
    2021: (
        "2021/tabelas-e-quadros/industria-nacional-do-petroleo/t2-27.xls",
        2011,
        2015,
        "2011–2020",
    ),
    2026: ("2026/secao-2/t2-34.xls", 2016, 2025, "2016–2025"),
}
FONTES = {
    f"anp_anuario{e}_capacidade_refino": {
        "url": URL + c,
        "arquivo": f"anuario{e}_capacidade.xls",
        "uso": USO.format(janela),
    }
    for e, (c, _, _, janela) in EDICOES.items()
}
TOLERANCIA = 0.02  # diferença relativa aceita entre edições no mesmo ano


def main() -> int:
    arquivos = baixar(FONTES, RAIZ / "build/fontes/refino")
    tabelas = {
        e: h.ler_capacidade_refino(arquivos[f"anp_anuario{e}_capacidade_refino"]) for e in EDICOES
    }
    partes = [d[d.ano.between(*EDICOES[e][1:3])] for e, d in tabelas.items()]
    cap = pd.concat(partes, ignore_index=True).sort_values(["ano", "refinaria"])
    larga = cap.set_index(["ano", "refinaria"]).capacidade
    for e, d in tabelas.items():
        x = d.set_index(["ano", "refinaria"]).capacidade
        x = x[x > 0]
        dif = (x / larga.reindex(x.index) - 1).abs()
        for ano, r in dif[~(dif <= TOLERANCIA)].index:
            print(
                f"aviso: {r} em {ano}: {x[ano, r]:.1f} na edição de {e} e "
                f"{larga.get((ano, r), float('nan')):.1f} na usada"
            )
    if sorted(cap.ano.unique()) != list(range(2005, 2026)):
        raise SystemExit("faltam anos na capacidade de refino")
    cap[cap.capacidade > 0].to_parquet(
        RAIZ / "dados/base/anp/refino_capacidade_anual.parquet", index=False
    )
    registrar(
        arquivos, FONTES, "# Entradas da capacidade de refino: scripts/montar_base_refino.py.\n"
    )
    print(cap.pivot(index="refinaria", columns="ano", values="capacidade").round(0).to_string())
    print(cap.groupby("ano").capacidade.sum().round(0).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
