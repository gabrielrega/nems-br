"""Comércio exterior de petróleo e derivados, dos dados abertos da ANP.

Arquivos mensais com volume (m³) e valor (US$) de importações e exportações, de 2000 em
diante. Aqui viram séries anuais em mil bbl/d e um preço implícito em US$/bbl (valor dividido
por volume), que serve para calibrar os diferenciais do IEM-BR em relação ao Brent.
Só entram anos com os 12 meses publicados.
"""

from __future__ import annotations

import hashlib
import io
import urllib.request

import pandas as pd

from .ben import slug

BASE = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ie"
ARQUIVOS = {
    "petroleo": f"{BASE}/petroleo/importacoes-exportacoes-petroleo-2000-2025.csv",
    "derivados": f"{BASE}/derivados/importacoes-exportacoes-derivados-2000-2025.csv",
}
BBL_POR_M3 = 6.289811  # barris por metro cúbico
COLUNAS = ["ano", "mes", "produto", "operacao", "volume_m3", "valor_usd"]


def baixar(nome: str) -> tuple[bytes, str]:
    with urllib.request.urlopen(ARQUIVOS[nome], timeout=120) as r:  # noqa: S310 (URL fixa)
        conteudo = r.read()
    return conteudo, hashlib.sha256(conteudo).hexdigest()


def ler_csv(conteudo: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(conteudo), sep=";", decimal=",", encoding="utf-8-sig")
    df.columns = COLUNAS
    df["produto"] = df["produto"].str.strip()
    df["operacao"] = (
        df["operacao"].str.strip().map({"IMPORTAÇÃO": "importacao", "EXPORTAÇÃO": "exportacao"})
    )
    return df


def anual(mensal: pd.DataFrame) -> pd.DataFrame:
    """Soma os meses e converte: mil bbl/d e US$/bbl implícito."""
    meses = mensal.groupby("ano")["mes"].nunique()
    completos = meses[meses == 12].index
    m = mensal[mensal["ano"].isin(completos)]
    a = m.groupby(["ano", "produto", "operacao"], as_index=False)[["volume_m3", "valor_usd"]].sum()
    dias = a["ano"].map(
        lambda y: 366 if pd.Timestamp(year=int(y), month=12, day=31).dayofyear == 366 else 365
    )
    a["mil_bbl_dia"] = a["volume_m3"] * BBL_POR_M3 / dias / 1000
    bbl = a["volume_m3"] * BBL_POR_M3
    a["usd_por_bbl"] = (a["valor_usd"] / bbl).where(bbl > 0)
    a["produto_id"] = a["produto"].map(slug)
    return a


def para_barramento(a: pd.DataFrame) -> pd.DataFrame:
    """Duas variáveis: volume (mil bbl/d) e preço implícito (US$/bbl).

    Setor = <produto>_<operacao>, região BR. Preço só onde houve volume.
    """
    setor = a["produto_id"] + "_" + a["operacao"]
    vol = pd.DataFrame(
        {
            "variavel": "anp_comercio_volume",
            "regiao": "BR",
            "setor": setor,
            "ano": a["ano"].astype(int),
            "valor": a["mil_bbl_dia"],
        }
    )
    preco = pd.DataFrame(
        {
            "variavel": "anp_comercio_preco",
            "regiao": "BR",
            "setor": setor,
            "ano": a["ano"].astype(int),
            "valor": a["usd_por_bbl"],
        }
    )
    return pd.concat([vol, preco.dropna(subset=["valor"])], ignore_index=True)
