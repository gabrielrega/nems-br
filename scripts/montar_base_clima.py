"""Temperatura das capitais e consumo residencial de eletricidade por estado, mês a mês.

- Temperatura: média diária do ERA5 (Copernicus) pela API do Open-Meteo, em 36 cidades. Os graus-dia
  são a média de max(T − 22 °C, 0) nos dias do mês; o estado é a média simples das suas cidades.
- Consumo e consumidores: dados abertos da EPE (consumo mensal por classe e UF).

Grava dados/base/edificios/clima_uf.parquet e dados/base/edificios/consumo_casas_uf.parquet. As
respostas do Open-Meteo ficam em build/fontes/clima; a primeira vez leva cerca de 8 minutos.

    python scripts/montar_base_clima.py
"""

from __future__ import annotations

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

EPE = (
    "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/dados-abertos/Documents/"
    "Dados_abertos_Consumo_Mensal.xlsx"
)
API = (
    "https://archive-api.open-meteo.com/v1/archive?latitude={}&longitude={}&start_date=2001-01-01"
    "&end_date={}&daily=temperature_2m_mean&timezone=America%2FSao_Paulo"
)
FIM = "2026-11-30"
LIMIAR = 22.0  # °C; o de melhor ajuste entre 18, 20, 22, 24 e 26 (scripts/calibrar_casas.py)
CIDADES = {
    "RO": [(-8.76, -63.9)],
    "AC": [(-9.97, -67.81)],
    "AM": [(-3.1, -60.02)],
    "RR": [(2.82, -60.67)],
    "PA": [(-1.45, -48.49), (-2.44, -54.7)],
    "AP": [(0.03, -51.07)],
    "TO": [(-10.18, -48.33)],
    "MA": [(-2.53, -44.3)],
    "PI": [(-5.09, -42.8)],
    "CE": [(-3.73, -38.53)],
    "RN": [(-5.79, -35.21)],
    "PB": [(-7.12, -34.86)],
    "PE": [(-8.05, -34.9), (-9.39, -40.5)],
    "AL": [(-9.65, -35.73)],
    "SE": [(-10.91, -37.07)],
    "BA": [(-12.97, -38.5), (-12.27, -38.97)],
    "MG": [(-19.92, -43.94), (-18.92, -48.28)],
    "ES": [(-20.32, -40.34)],
    "RJ": [(-22.9, -43.3), (-21.75, -41.33)],
    "SP": [(-23.55, -46.63), (-21.18, -47.81), (-23.96, -46.33)],
    "PR": [(-25.43, -49.27), (-23.31, -51.16)],
    "SC": [(-26.9, -49.07)],
    "RS": [(-30.03, -51.2), (-29.68, -53.8)],
    "MS": [(-20.45, -54.62)],
    "MT": [(-15.6, -56.1)],
    "GO": [(-16.68, -49.25)],
    "DF": [(-15.78, -47.93)],
}


def temperatura(uf: str, i: int, lat: float, lon: float) -> pd.DataFrame:
    destino = RAIZ / f"build/fontes/clima/{uf}_{i}_{FIM}.json"
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        for tentativa in range(6):
            try:
                with urllib.request.urlopen(API.format(lat, lon, FIM), timeout=120) as r:  # noqa: S310
                    destino.write_bytes(r.read())
                break
            except (urllib.error.HTTPError, TimeoutError):  # limite de consultas por minuto
                time.sleep(30 * (tentativa + 1))
        time.sleep(6)
    d = json.loads(destino.read_text("utf-8"))["daily"]
    return pd.DataFrame({"dia": pd.to_datetime(d["time"]), "t": d["temperature_2m_mean"]})


def main() -> int:
    partes = []
    for uf, cidades in CIDADES.items():
        for i, (lat, lon) in enumerate(cidades):
            partes.append(temperatura(uf, i, lat, lon).assign(uf=uf))
    d = pd.concat(partes)
    if d.t.isna().any():
        raise SystemExit("faltam dias na temperatura")
    d["mes"] = d.dia.dt.to_period("M").dt.to_timestamp()
    d["graus"] = (d.t - LIMIAR).clip(lower=0)
    clima = d.groupby(["uf", "mes"])[["t", "graus"]].mean().reset_index()
    clima = clima.rename(columns={"t": "temperatura"})
    clima.to_parquet(RAIZ / "dados/base/edificios/clima_uf.parquet", index=False)

    fontes = {
        "epe_consumo_mensal": {
            "url": EPE,
            "arquivo": "epe_consumo_mensal.xlsx",
            "uso": "consumo e consumidores residenciais por UF e mês (dados abertos da EPE)",
        }
    }
    arq = baixar(fontes, RAIZ / "build/fontes/edificios")
    x = pd.read_excel(arq["epe_consumo_mensal"], sheet_name="CONSUMO E NUMCONS SAM UF")
    x = x[x.Classe == "Residencial"].assign(mes=pd.to_datetime(x.DataExcel))
    c = x.groupby(["UF", "mes"])[["Consumo", "Consumidores"]].sum().reset_index()
    c.columns = ["uf", "mes", "mwh", "consumidores"]
    c.to_parquet(RAIZ / "dados/base/edificios/consumo_casas_uf.parquet", index=False)
    registrar(arq, fontes, "# Consumo das casas por estado: scripts/montar_base_clima.py.\n")
    print(clima.groupby(clima.mes.dt.year).graus.mean().round(2).to_dict())
    print(c.groupby(c.mes.dt.year).mwh.sum().div(1e6).round(1).to_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
