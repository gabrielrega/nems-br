"""Monta a base da fase 2: mercado de combustíveis (ANP), macro (IBGE, BCB) e PDE 2035 (EPE).

Baixa os arquivos oficiais para build/fontes/ (fora do repositório), converte e grava:
  dados/base/anp/vendas_uf_mensal.parquet    vendas de gasolina C, etanol hidratado e diesel B
  dados/base/anp/precos_uf_mensal.parquet    preços ao consumidor e na distribuição
  dados/base/ibge/*.parquet                   PIB (volume), IPCA e população
  dados/base/bcb/cambio_mensal.parquet        R$/US$
  dados/base/pde2035/*.parquet                trajetórias do PDE 2035 usadas pelos espelhos
e acrescenta URL, data e SHA-256 de cada arquivo a dados/base/fontes.yaml.

    python scripts/montar_base_fase2.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado as m  # noqa: E402

FONTES = RAIZ / "build" / "fontes"
EXT = {
    "anp_vendas": "csv",
    "anp_precos_2001_2012": "xlsx",
    "anp_precos_2013": "xlsx",
    "pde_relatorio_final": "zip",
    "pde_cadernos": "zip",
}


def main() -> int:
    base = RAIZ / "dados" / "base"
    nomes_uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))["regioes"]
    hoje = date.today().isoformat()
    shas, caminhos = {}, {}
    for nome in m.URLS:
        caminhos[nome] = FONTES / f"{nome}.{EXT.get(nome, 'json')}"
        shas[nome] = m.baixar(nome, caminhos[nome])

    (base / "anp").mkdir(parents=True, exist_ok=True)
    m.ler_vendas(caminhos["anp_vendas"], nomes_uf).to_parquet(
        base / "anp/vendas_uf_mensal.parquet", index=False
    )
    precos = pd.concat(
        [m.ler_precos(caminhos[k], nomes_uf) for k in ["anp_precos_2001_2012", "anp_precos_2013"]],
        ignore_index=True,
    )
    precos.to_parquet(base / "anp/precos_uf_mensal.parquet", index=False)

    (base / "ibge").mkdir(parents=True, exist_ok=True)
    m.ler_pib(caminhos["ibge_pib_trimestral"]).to_parquet(
        base / "ibge/pib_anual.parquet", index=False
    )
    m.ler_ipca(caminhos["ibge_ipca"]).to_parquet(base / "ibge/ipca_mensal.parquet", index=False)
    m.ler_populacao_ibge(caminhos["ibge_populacao"]).to_parquet(
        base / "ibge/populacao_estimada.parquet", index=False
    )
    (base / "bcb").mkdir(parents=True, exist_ok=True)
    m.ler_cambio(caminhos["bcb_cambio"]).to_parquet(base / "bcb/cambio_mensal.parquet", index=False)

    (base / "pde2035").mkdir(parents=True, exist_ok=True)
    pde = m.ler_pde(m.ler_zip(caminhos["pde_relatorio_final"]), m.ler_zip(caminhos["pde_cadernos"]))
    for nome, df in pde.items():
        df.to_parquet(base / f"pde2035/{nome}.parquet", index=False)

    arq = base / "fontes.yaml"
    texto = arq.read_text("utf-8")
    fontes = yaml.safe_load(texto)
    for nome, url in m.URLS.items():
        fontes[nome] = {"url": url, "sha256": shas[nome], "baixado_em": hoje}
    cabecalho = "".join(linha + "\n" for linha in texto.splitlines() if linha.startswith("#"))
    if "montar_base_fase2" not in cabecalho:
        cabecalho += "# Entradas da fase 2 acrescentadas por scripts/montar_base_fase2.py.\n"
    arq.write_text(
        cabecalho + yaml.safe_dump(fontes, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    print("base da fase 2 gravada em", base)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
