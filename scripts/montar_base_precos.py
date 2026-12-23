"""Monta a base dos preços e da oferta de etanol usada no teste retroativo (fase 5, etapa 2).

- Preço dos produtores e importadores de gasolina A e óleo diesel (desde 2002) e de biodiesel (desde
  2022): ANP, médias semanais do Brasil, em R$/l. Inclui Cide, PIS/Pasep e Cofins; não inclui ICMS.
  Média simples das semanas do ano, em R$ correntes. Só serve à avaliação; não move o modelo.
- Oferta de etanol, por ano: ATR da cana e etanol de cana da safra que começa no ano (Conab), etanol
  de milho e exportação líquida (BEN, convertidos em volume). Ver `historico.oferta_etanol`.

Usa o arquivo da Conab baixado por scripts/montar_base_industria.py. Grava dados/base/precos/ e
registra as fontes em dados/base/fontes.yaml.

    python scripts/montar_base_precos.py
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import producao as pr  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402

PASTA = RAIZ / "dados/base/precos"
URL = "https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/ppidp/"
FONTES = {
    "anp_precos_produtor_2002_2012": {
        "url": URL + "precos-ponderados-semanais-2002-2012.xls",
        "arquivo": "precos-ponderados-semanais-2002-2012.xls",
        "uso": "preço dos produtores e importadores, semanal, sem ICMS (R$/l)",
    },
    "anp_precos_produtor_2013": {
        "url": URL + "precos-medios-ponderados-semanais-2013.xls",
        "arquivo": "precos-medios-ponderados-semanais-2013.xls",
        "uso": "preço dos produtores e importadores, semanal, sem ICMS (R$/l), desde 2013",
    },
}
ANO_FIM = 2025


def baixar(fontes: dict, destino: Path) -> dict[str, Path]:
    destino.mkdir(parents=True, exist_ok=True)
    out = {}
    for k, f in fontes.items():
        out[k] = destino / f["arquivo"]
        if not out[k].exists():
            agente = f.get("agente", "Mozilla/5.0")  # o FRED recusa o de navegador
            req = urllib.request.Request(f["url"], headers={"User-Agent": agente})
            with urllib.request.urlopen(req, timeout=120) as r:
                out[k].write_bytes(r.read())
    return out


def registrar(arquivos: dict[str, Path], fontes: dict, cabecalho: str) -> None:
    caminho = RAIZ / "dados/base/fontes.yaml"
    texto = caminho.read_text("utf-8")
    atuais = yaml.safe_load(texto)
    novos = {}
    for k, arq in arquivos.items():
        sha = hashlib.sha256(arq.read_bytes()).hexdigest()
        if k not in atuais:
            novos[k] = {
                "url": fontes[k]["url"],
                "sha256": sha,
                "baixado_em": date.today().isoformat(),
                "uso": fontes[k]["uso"],
            }
        elif atuais[k]["sha256"] != sha:
            print(f"aviso: {k} mudou na origem; atualize a entrada em fontes.yaml")
    if novos:
        bloco = yaml.safe_dump(novos, allow_unicode=True, sort_keys=False, width=1000)
        caminho.write_text(texto.rstrip("\n") + "\n" + cabecalho + bloco, encoding="utf-8")


def main() -> int:
    arquivos = baixar(FONTES, RAIZ / "build/fontes/precos")
    produtor = h.ler_precos_produtor(list(arquivos.values()))
    produtor = produtor[produtor.ano <= ANO_FIM]
    semanas = produtor.pivot(index="ano", columns="produto", values="semanas")
    semanas = semanas.reindex(range(2002, ANO_FIM + 1)).fillna(0)
    if semanas[["gasolina_a", "oleo_diesel"]].min().min() < 48 or semanas.biodiesel[2025] < 48:
        raise SystemExit(f"preços dos produtores com lacunas:\n{semanas}")
    PASTA.mkdir(parents=True, exist_ok=True)
    produtor.to_parquet(PASTA / "produtor_anual.parquet", index=False)

    cana = pr.ler_cana(RAIZ / "build/fontes/industria/conab_cana.txt")
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    oferta = h.oferta_etanol(cana, ben, ANO_FIM)
    oferta.reset_index().to_parquet(PASTA / "oferta_etanol.parquet", index=False)
    registrar(arquivos, FONTES, "# Entradas dos preços: scripts/montar_base_precos.py.\n")
    print(produtor.pivot(index="ano", columns="produto", values="preco").round(3).to_string())
    print(oferta.round(1).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
