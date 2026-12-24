"""Consumo específico dos automóveis e comerciais leves do ciclo Otto por ano de fabricação.

Km por litro do Inventário Nacional de Emissões Atmosféricas por Veículos Automotores Rodoviários
(IEMA, MMA e CCAC, 2025), tabela 22, com dados da CETESB. A tabela foi transcrita do PDF, porque
a fonte não publica planilha. Grava dados/base/frota/consumo_safra.parquet (ano, categoria,
combustivel, km_l). Os carros a gasolina e os flex estão em km por litro de gasolina C.

    python scripts/montar_base_eficiencia.py
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
FONTE = (
    "https://energiaeambiente.org.br/wp-content/uploads/2026/03/"
    "2025_inventariorodoviarioIEMAMMACCAC.pdf"
)
# a: automóveis, c: comerciais leves; g: gasolina, e: etanol, f: flex com gasolina, fe: com etanol.
# 1982 vale para os anos até 1982
TABELA = """\
ano,a_g,a_e,a_f,a_fe,c_g,c_e,c_f,c_fe
1982,8.90,7.10,,,7.70,7.10,,
1983,9.65,7.90,,,7.70,7.10,,
1984,10.19,8.25,,,7.70,7.10,,
1985,10.39,8.54,,,7.70,7.10,,
1986,10.42,8.46,,,7.70,7.10,,
1987,10.64,8.52,,,7.70,7.10,,
1988,10.86,8.58,,,7.70,7.10,,
1989,11.07,8.65,,,7.70,7.10,,
1990,11.82,8.65,,,7.70,7.10,,
1991,11.82,8.65,,,7.70,7.10,,
1992,10.98,8.01,,,7.70,7.10,,
1993,10.98,8.54,,,7.70,7.10,,
1994,10.04,7.54,,,7.70,7.10,,
1995,10.40,7.54,,,7.70,7.10,,
1996,11.04,7.17,,,7.40,5.80,,
1997,11.04,7.17,,,7.50,5.70,,
1998,11.82,7.41,,,7.60,5.40,,
1999,11.82,8.01,,,7.80,5.30,,
2000,11.89,6.96,,,7.80,5.20,,
2001,11.97,6.96,,,7.80,5.20,,
2002,10.90,7.20,,,7.60,5.70,,
2003,11.20,7.50,10.30,6.90,7.60,5.70,10.30,6.90
2004,11.40,8.60,10.80,7.30,7.80,5.70,10.80,7.30
2005,11.30,8.60,11.50,7.70,7.70,5.80,11.50,7.70
2006,11.30,6.90,11.70,7.80,7.70,5.80,10.10,7.10
2007,11.30,,11.70,7.80,7.70,,9.80,7.10
2008,9.60,,11.40,7.70,7.70,,8.60,6.10
2009,9.90,,11.50,7.80,8.30,,8.30,7.00
2010,10.90,,12.30,8.50,9.20,,9.20,6.70
2011,11.20,,12.20,8.60,9.80,,8.60,6.20
2012,11.10,,12.10,8.50,10.10,,9.00,6.20
2013,11.20,,12.40,8.60,9.00,,9.10,6.30
2014,11.50,,12.70,8.80,9.90,,9.20,6.30
2015,12.00,,13.20,9.20,10.60,,10.00,6.80
2016,12.50,,13.80,9.60,10.40,,10.10,6.70
2017,13.10,,14.30,9.80,10.90,,10.70,7.40
2018,13.40,,14.20,9.80,10.90,,11.10,7.80
2019,12.07,,14.47,9.96,15.29,,11.35,7.55
2020,12.57,,14.75,10.19,14.07,,11.47,7.99
2021,12.01,,14.99,10.38,11.98,,12.15,9.36
2022,9.85,,15.38,10.77,15.99,,12.79,9.23
2023,16.43,,14.66,10.36,9.24,,10.28,7.45
2024,14.45,,14.93,10.46,8.93,,10.28,7.45
"""


def main() -> int:
    t = pd.read_csv(io.StringIO(TABELA)).set_index("ano")
    partes = []
    for p, cat in (("a", "automoveis"), ("c", "comerciais_leves")):
        for k, comb in (("g", "gasolina"), ("e", "etanol"), ("f", "flex"), ("fe", "flex_etanol")):
            s = t[f"{p}_{k}"].dropna().rename("km_l").reset_index()
            partes.append(s.assign(categoria=cat, combustivel=comb))
    df = pd.concat(partes, ignore_index=True)[["ano", "categoria", "combustivel", "km_l"]]
    destino = RAIZ / "dados/base/frota/consumo_safra.parquet"
    destino.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(destino, index=False)
    print(len(df), "linhas em", destino.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
