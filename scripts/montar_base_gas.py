"""Monta a importação de gás natural por origem (2009–2025) para o teste retroativo do NGMM-BR.

Junta duas edições do Anuário Estatístico da ANP: a tabela "Importação de gás natural, segundo
países de procedência" e, para a exportação, o "Balanço do gás natural no Brasil". Gera
dados/base/anp/gas_importacao_anual.parquet (milhões de m³ por ano).

    python scripts/montar_base_gas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

from nemsbr.retro.gas import ler_linhas_anuario  # noqa: E402

URL = (
    "https://www.gov.br/anp/pt-br/centrais-de-conteudo/publicacoes/anuario-estatistico/"
    "arquivos-anuario-estatistico-"
)
EDICOES = {  # edição: (tabela de importação, balanço, primeiro e último ano usados)
    2019: ("2019/anuario-2019-tabela-2-57.xls", "2019/anuario-2019-tabela-3-32.xls", 2009, 2015),
    2026: ("2026/secao-2/t2-65.xls", "2026/secao-3/t3-32.xls", 2016, 2025),
}
LINHAS = {"Gás Natural (a)": "gasoduto", "Gás Natural Liquefeito": "gnl", "Total": "total"}


def main() -> int:
    fontes = {}
    for e, (imp, bal, a, b) in EDICOES.items():
        for nome, caminho in (("importacao_gas", imp), ("balanco_gas", bal)):
            fontes[f"anp_anuario{e}_{nome}"] = {
                "url": URL + caminho,
                "arquivo": f"anuario{e}_{nome}.xls",
                "uso": f"{nome.replace('_', ' de ')}, {a}–{b} (Anuário da ANP)",
            }
    arquivos = baixar(fontes, RAIZ / "build/fontes/gas")
    partes = []
    for e, (*_, a, b) in EDICOES.items():
        t = ler_linhas_anuario(arquivos[f"anp_anuario{e}_importacao_gas"], LINHAS)
        x = ler_linhas_anuario(
            arquivos[f"anp_anuario{e}_balanco_gas"], {"Exportação": "exportacao"}
        )
        partes.append(t.join(x).loc[a:b])
    g = pd.concat(partes)
    if list(g.index) != list(range(2009, 2026)):
        raise SystemExit("faltam anos na importação de gás")
    if ((g.gasoduto + g.gnl - g.total).abs() > 0.01).any():
        raise SystemExit("as origens não somam o total")
    longo = g.rename_axis("ano").reset_index().melt("ano", var_name="origem", value_name="valor")
    longo.to_parquet(RAIZ / "dados/base/anp/gas_importacao_anual.parquet", index=False)
    registrar(arquivos, fontes, "# Entradas da importação de gás: scripts/montar_base_gas.py.\n")
    print(g.round(0).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
