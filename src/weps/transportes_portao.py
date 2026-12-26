"""Portão da W3 de transportes: o consumo do módulo contra o do restart publicado (IEO2023)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import REGIOES
from .transportes import COMBUSTIVEIS, MODOS, Transportes
from .transportes_dados import carregar

LINHAS = {
    "carros": ["PASSENGER_LDV"],
    "duas_rodas": ["PASSENGER_23_WHEEL"],
    "onibus": ["PASSENGER_BUS"],
    "trem_passageiros": ["PASSENGER_RAIL"],
    "caminhoes": ["FREIGHT_L_HEAVY_TRUCK", "FREIGHT_M_HEAVY_TRUCK", "FREIGHT_H_HEAVY_TRUCK"],
    "trem_carga": ["FREIGHT_RAIL"],
    "navegacao_domestica": ["FREIGHT_DOMESTIC_MARINE"],
}
PISO = 2.0  # trilhões de Btu, o mesmo da W1


def comparar(raiz: Path, caso: str = "R") -> pd.DataFrame:
    """Uma linha por região, modo, combustível e ano (2022–2050)."""
    par, casos = carregar(raiz)
    m, anos = Transportes(par, casos[caso]), list(range(2022, 2051))
    q = np.stack([m.resolver(a) for a in anos])
    partes = []
    with pd.HDFStore(raiz / f"build/weps/ieo2023/Inputs/Restart_final_{caso}.hdf5", "r") as h:
        for f, comb in enumerate(COMBUSTIVEIS):
            for k, r in enumerate(REGIOES):
                tab = h[f"q{comb}tr_mode/{r}"]
                tab = tab if set(anos) <= set(tab.index) else tab.T
                for n, modo in enumerate(MODOS):
                    pub = tab.loc[anos, LINHAS[modo]].sum(axis=1).to_numpy(float)
                    partes.append(
                        pd.DataFrame(
                            {"regiao": r, "modo": modo, "combustivel": comb, "ano": anos}
                            | {"modulo": q[:, k, n, f], "publicado": pub}
                        )
                    )
    t = pd.concat(partes, ignore_index=True)
    t["erro"] = (t.modulo - t.publicado) / t.publicado.abs().clip(lower=PISO)
    return t
