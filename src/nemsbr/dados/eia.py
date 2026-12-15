"""Brent histórico: média anual do preço spot FOB (série RBRTE da EIA), em US$/bbl nominais."""

from __future__ import annotations

import hashlib
import io
import urllib.request

import pandas as pd

URL_BRENT_ANUAL = "https://www.eia.gov/dnav/pet/hist_xls/RBRTEa.xls"


def baixar_brent() -> tuple[bytes, str]:
    with urllib.request.urlopen(URL_BRENT_ANUAL, timeout=120) as r:  # noqa: S310 (URL fixa)
        conteudo = r.read()
    return conteudo, hashlib.sha256(conteudo).hexdigest()


def ler_brent(conteudo: bytes) -> pd.DataFrame:
    d = pd.read_excel(io.BytesIO(conteudo), sheet_name="Data 1", header=2)
    d.columns = ["data", "valor"]
    d = d.dropna()
    return pd.DataFrame(
        {
            "variavel": "brent_historico",
            "regiao": "MUNDO",
            "setor": "total",
            "ano": pd.to_datetime(d["data"]).dt.year.astype(int),
            "valor": d["valor"].astype(float),
        }
    )
