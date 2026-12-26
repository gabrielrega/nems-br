"""Monta a base da fase 3: refino e produção de derivados, produção de petróleo e gás (ANP) e
tabelas do PDE 2035 de abastecimento e produção.

Baixa para build/fontes/ (fora do repositório) e grava:
  dados/base/anp/refino_processamento_mensal.parquet
  dados/base/anp/refino_producao_mensal.parquet
  dados/base/anp/producao_outros_mensal.parquet   (centrais petroquímicas e outros produtores)
  dados/base/anp/ep_nacional_mensal.parquet       (petróleo, LGN, gás: produção e destinos)
  dados/base/pde2035/<tabela>.parquet
e acrescenta URL, data e SHA-256 a dados/base/fontes.yaml.

    python scripts/montar_base_fase3.py
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado, refino  # noqa: E402

FONTES = RAIZ / "build" / "fontes"


def _baixar(nome: str, url: str, ext: str) -> tuple[Path, str]:
    import hashlib
    import urllib.request

    destino = FONTES / f"{nome}.{ext}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        with urllib.request.urlopen(url, timeout=300) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def main() -> int:
    base = RAIZ / "dados" / "base"
    hoje = date.today().isoformat()
    arq, shas = {}, {}
    for nome, url in refino.URLS.items():
        arq[nome], shas[nome] = _baixar(nome, url, "csv")
    for nome, url in refino.URLS_PDE.items():
        arq[nome], shas[nome] = _baixar(nome, url, "zip")

    (base / "anp").mkdir(parents=True, exist_ok=True)
    refino.ler_processamento(arq["anp_processamento"]).to_parquet(
        base / "anp/refino_processamento_mensal.parquet", index=False
    )
    refino.ler_producao_refinarias(arq["anp_producao_refinarias"]).to_parquet(
        base / "anp/refino_producao_mensal.parquet", index=False
    )
    pd.concat(
        [
            refino.ler_producao_outros(arq["anp_producao_petroquimicas"], "centrais_petroquimicas"),
            refino.ler_producao_outros(arq["anp_producao_outros"], "outros_produtores"),
        ],
        ignore_index=True,
    ).to_parquet(base / "anp/producao_outros_mensal.parquet", index=False)
    ep = pd.concat(
        [
            refino.ler_producao_nacional(arq["anp_producao_petroleo"], "petroleo_m3"),
            refino.ler_producao_nacional(arq["anp_producao_lgn"], "lgn_m3"),
            refino.ler_producao_nacional(arq["anp_producao_gas"], "gas_producao_mil_m3"),
            refino.ler_producao_nacional(
                arq["anp_gas_consumo_proprio"], "gas_consumo_proprio_mil_m3"
            ),
            refino.ler_producao_nacional(arq["anp_gas_queima"], "gas_queima_perda_mil_m3"),
            refino.ler_producao_nacional(arq["anp_gas_disponivel"], "gas_disponivel_mil_m3"),
            refino.ler_producao_nacional(arq["anp_gas_reinjecao"], "gas_reinjecao_mil_m3"),
        ],
        ignore_index=True,
    )
    ep = ep.groupby(["ano", "mes", "localizacao", "variavel"], as_index=False)["valor"].sum()
    ep.to_parquet(base / "anp/ep_nacional_mensal.parquet", index=False)

    pde = refino.ler_pde_fase3(
        mercado.ler_zip(arq["pde_relatorio_final"]), mercado.ler_zip(arq["pde_cadernos"])
    )
    (base / "pde2035").mkdir(parents=True, exist_ok=True)
    for nome, df in pde.items():
        df.to_parquet(base / f"pde2035/{nome}.parquet", index=False)

    caminho = base / "fontes.yaml"
    texto = caminho.read_text("utf-8")
    fontes = yaml.safe_load(texto)
    for nome, url in {**refino.URLS, **refino.URLS_PDE}.items():
        fontes[nome] = {"url": url, "sha256": shas[nome], "baixado_em": hoje}
    cabecalho = "".join(linha + "\n" for linha in texto.splitlines() if linha.startswith("#"))
    if "montar_base_fase3" not in cabecalho:
        cabecalho += "# Entradas da fase 3 acrescentadas por scripts/montar_base_fase3.py.\n"
    caminho.write_text(
        cabecalho + yaml.safe_dump(fontes, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )
    print("base da fase 3 gravada")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
