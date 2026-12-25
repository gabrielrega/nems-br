"""Tetos de produção do WHAM com dados públicos (W2).

O pacote da EIA traz tetos fictícios. Aqui, o do gás é a maior produção projetada pelo GECF, por
país no Oriente Médio e por região no resto do mundo; os do Brasil, de petróleo e de gás, são os
picos da rodada de referência do NEMS-BR. O petróleo das outras regiões segue com o do pacote. Nada
aqui vem dos resultados do IEO2023.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import pandas as pd
import yaml

from .wham_dados import Dados

ARQUIVO = "dados/parametros/weps_tetos_producao.yaml"
BCFD_POR_BCM = 35.3147 / 365


def tetos_gas(p: dict, historia: pd.Series) -> dict[str, float]:
    """Bcf/d por região de oferta. `historia`: produção de 2021, que reparte os totais."""
    teto = {r: sum(paises.values()) for r, paises in p["gas_paises"].items()}
    for g in p["gas_regioes"].values():
        if "resto" in g:
            teto[g["resto"]] = g["total"] - sum(teto.values())
    for g in p["gas_regioes"].values():
        if "regioes" in g:
            h = historia[g["regioes"]]
            teto |= (g["total"] * h / h.sum()).to_dict()
    return {r: float(v) * BCFD_POR_BCM for r, v in teto.items()}


def aplicar(raiz: Path, d: Dados, historia: pd.Series) -> Dados:
    p = yaml.safe_load((raiz / ARQUIVO).read_text("utf-8"))
    gas = {**d.max_gas, **tetos_gas(p, historia), "sup_BRZ": p["brasil"]["gas_bcfd"]}
    gas["sup_EUR"] = float(historia["sup_EUR"])
    petroleo = {**d.max_petroleo, "sup_BRZ": p["brasil"]["petroleo_mbd"]}
    return replace(d, max_gas=gas, max_petroleo=petroleo)
