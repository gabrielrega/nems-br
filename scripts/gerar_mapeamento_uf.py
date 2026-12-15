"""Gera config/dimensoes_uf.yaml: cada UF com sua macrorregião do IBGE e seu subsistema do SIN.

Regras:
- Macrorregião: API de localidades do IBGE.
- Subsistema: o subsistema onde está a maior parte da capacidade instalada ativa da UF, no
  cadastro de capacidade de geração do ONS (dados abertos). UFs sem usina no cadastro (AC e DF)
  ficam no Sudeste/Centro-Oeste: o Acre é ligado ao SIN por Rondônia, que é SE/CO, e o
  Distrito Federal fica dentro de Goiás, também SE/CO.

    python scripts/gerar_mapeamento_uf.py
"""

from __future__ import annotations

import hashlib
import io
import json
import urllib.request
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
URL_IBGE = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
URL_ONS = (
    "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset/capacidade-geracao/"
    "CAPACIDADE_GERACAO.csv"
)
SUBSISTEMA = {"N": "SIN_N", "NE": "SIN_NE", "SE": "SIN_SECO", "S": "SIN_S"}
SEM_USINA = {"AC": "SIN_SECO", "DF": "SIN_SECO"}


def _baixar(url: str) -> tuple[bytes, str]:
    with urllib.request.urlopen(url, timeout=120) as r:  # noqa: S310 (URL fixa)
        conteudo = r.read()
    return conteudo, hashlib.sha256(conteudo).hexdigest()


def main() -> int:
    ibge_bytes, sha_ibge = _baixar(URL_IBGE)
    ons_bytes, sha_ons = _baixar(URL_ONS)
    estados = json.loads(ibge_bytes)
    cap = pd.read_csv(io.BytesIO(ons_bytes), sep=";")
    cap = cap[cap["dat_desativacao"].isna() & cap["id_subsistema"].isin(SUBSISTEMA)]
    por_uf = (
        cap.groupby(["id_estado", "id_subsistema"])["val_potenciaefetiva"]
        .sum()
        .unstack(fill_value=0.0)
    )

    regioes, mapa, notas = {}, {}, {}
    for e in sorted(estados, key=lambda e: e["sigla"]):
        uf = e["sigla"]
        if uf in por_uf.index:
            linha = por_uf.loc[uf]
            sin = SUBSISTEMA[linha.idxmax()]
            outros = linha.drop(linha.idxmax())
            if outros.sum() > 0:
                notas[f"UF_{uf}"] = (
                    f"{linha.max() / linha.sum():.0%} da capacidade ativa em "
                    f"{linha.idxmax()}; o resto em "
                    + ", ".join(f"{k} ({v:.0f} MW)" for k, v in outros.items() if v)
                )
        else:
            sin = SEM_USINA[uf]
            notas[f"UF_{uf}"] = "sem usina no cadastro do ONS; regra fixa (ver o script)"
        regioes[f"UF_{uf}"] = e["nome"]
        mapa[f"UF_{uf}"] = {"ibge": e["regiao"]["sigla"], "sin": sin}

    saida = {
        "regioes": regioes,
        "grupos_regionais": {"uf": list(regioes)},
        "mapeamento_uf": mapa,
        "notas_mapeamento_uf": notas,
        "fontes_mapeamento_uf": {
            "ibge": {"url": URL_IBGE, "sha256": sha_ibge},
            "ons": {"url": URL_ONS, "sha256": sha_ons},
            "gerado_em": date.today().isoformat(),
        },
    }
    destino = RAIZ / "config" / "dimensoes_uf.yaml"
    destino.write_text(
        "# Gerado por scripts/gerar_mapeamento_uf.py. Não edite à mão.\n"
        + yaml.safe_dump(saida, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    print(f"{len(mapa)} UFs gravadas em {destino}")
    for uf, nota in notas.items():
        print(f"  {uf}: {nota}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
