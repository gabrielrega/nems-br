"""Monta a base da difusão de geração distribuída e de carros eletrificados (fase 5).

Baixa o cadastro de micro e minigeração da ANEEL (112 MB) e o IPCA da energia elétrica do IBGE para
build/fontes/. Grava em dados/base/difusao/:

  geracao_distribuida.parquet   MW acrescentados por ano de conexão, classe e modalidade
  tarifa_residencial.parquet    tarifa residencial real e IPCA, 2025 = 1

Os CSV da mesma pasta foram transcritos à mão: `plugin_paises.csv` (parcela dos elétricos e híbridos
plug-in nas vendas de carros, IEA Global EV Outlook 2026, pelo Our World in Data),
`eletrificados_brasil.csv` (ABVE por tecnologia; mercado da Anfavea e, em 2026, da Fenabrave até
novembro; o micro-híbrido de 2026 é o total da Fenabrave menos o da ABVE) e `preco_solar.csv`
(sistema residencial de 4 kWp, Greener, R$/Wp).

    python scripts/montar_base_difusao.py
"""

from __future__ import annotations

import hashlib
import json
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
FONTES = RAIZ / "build" / "fontes"
BASE = RAIZ / "dados/base/difusao"
ANEEL = (
    "https://dadosabertos.aneel.gov.br/dataset/5e0fafd2-21b9-4d5b-b622-40438d40aba2/resource/"
    "cd29f6eb-e08d-4db7-b6fb-ed6e3b682d27/download/empreendimento-geracao-distribuida.parquet"
)
SIDRA = "https://apisidra.ibge.gov.br/values/t/{}/n1/all/v/63/p/all/c315/7169,7485"
URLS = {
    "aneel_geracao_distribuida": (ANEEL, "aneel/gd.parquet", "cadastro de MMGD (ANEEL)"),
    "ibge_ipca_energia_1419": (
        SIDRA.format(1419),
        "ibge_ipca_energia_1419.json",
        "IPCA, até 2019",
    ),
    "ibge_ipca_energia_7060": (SIDRA.format(7060), "ibge_ipca_energia_7060.json", "IPCA, 2020–"),
}
GERAL, ENERGIA = "7169", "7485"


def _baixar(nome: str) -> tuple[Path, dict]:
    url, arquivo, uso = URLS[nome]
    destino = FONTES / arquivo
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        with urllib.request.urlopen(url, timeout=600) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    sha = hashlib.sha256(destino.read_bytes()).hexdigest()
    return destino, {
        "url": url,
        "sha256": sha,
        "baixado_em": date.today().isoformat(),
        "uso": uso,
    }


def ler_cadastro(caminho: Path) -> pd.DataFrame:
    """MW por ano de conexão. A data é a do cadastro do empreendimento na distribuidora."""
    colunas = {
        "DthAtualizaCadastralEmpreend": "data",
        "DscClasseConsumo": "classe",
        "DscModalidadeHabilitado": "modalidade",
        "MdaPotenciaInstaladaKW": "mw",
    }
    d = pd.read_parquet(caminho, columns=list(colunas)).rename(columns=colunas)
    d["ano"] = pd.to_datetime(d.data).dt.year
    d["mw"] /= 1e3
    d["modalidade"] = d.modalidade.eq("Geracao na propria UC").map({True: "local", False: "remota"})
    d["classe"] = d.classe.str.strip()
    return d.groupby(["ano", "classe", "modalidade"], as_index=False).mw.sum()


def ler_tarifa(caminhos: list[Path]) -> pd.DataFrame:
    linhas = [
        (int(x["D3C"]), x["D4C"], float(x["V"]))
        for c in caminhos
        for x in json.loads(c.read_text("utf-8"))[1:]
        if x["V"] not in ("..", "...", "-")
    ]
    var = pd.DataFrame(linhas, columns=["mes", "item", "valor"])
    ind = (1 + var.pivot(index="mes", columns="item", values="valor").sort_index() / 100).cumprod()
    ind = ind.groupby(ind.index // 100).mean()
    t = pd.DataFrame({"tarifa_real": ind[ENERGIA] / ind[GERAL], "ipca": ind[GERAL]})
    return (t / t.loc[2025]).rename_axis("ano").reset_index()


def main() -> int:
    caminhos, fontes = {}, {}
    for nome in URLS:
        caminhos[nome], fontes[nome] = _baixar(nome)
    BASE.mkdir(parents=True, exist_ok=True)
    gd = ler_cadastro(caminhos["aneel_geracao_distribuida"])
    gd.to_parquet(BASE / "geracao_distribuida.parquet", index=False)
    tarifa = ler_tarifa([caminhos["ibge_ipca_energia_1419"], caminhos["ibge_ipca_energia_7060"]])
    tarifa.to_parquet(BASE / "tarifa_residencial.parquet", index=False)

    arq = RAIZ / "dados/base/fontes.yaml"
    marca = "# Entradas da difusão: scripts/montar_base_difusao.py.\n"
    texto = arq.read_text("utf-8").split(marca)[0]
    arq.write_text(
        texto + marca + yaml.safe_dump(fontes, allow_unicode=True, sort_keys=False), "utf-8"
    )
    print(gd.groupby("ano").mw.sum().cumsum().round(0).tail(12))
    print(tarifa.round(3).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
