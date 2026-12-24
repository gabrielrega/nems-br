"""Monta a base de reservas de petróleo e da previsão de produção das empresas (ANP).

Grava em dados/base/anp/:
  reservas_petroleo.parquet     reservas provadas (1P) e totais (3P) em 31/12, desde 2000, e os
                                recursos contingentes publicados desde 2015, em milhões de barris
  previsao_empresas.parquet     produção prevista pelas empresas nos programas anuais (PAP), por
                                bacia e ambiente, m³/d de petróleo e mil m³/d de gás

Os totais foram transcritos dos boletins; o script baixa cada um e confere que o número está lá.
De 2007 a 2013, soma as reservas que a ANP publicava à parte, dos campos ainda sem plano de
desenvolvimento aprovado: desde 2014, elas entram no total.

    python scripts/montar_base_reservas.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

ANP = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/"
RES = ANP + "dados-estatisticos/arquivos-reservas-nacionais-de-petroleo-e-gas-natural/"
PREV = ANP + "dados-abertos/arquivos/arquivos-fase-de-desenvolvimento-e-producao/arquivos-previsao/"
NOMES = {
    **{a: f"dados-reservas_{a}.pdf" for a in range(2001, 2015)},
    **{a: f"boletim_reservas_{a}.pdf" for a in (2015, 2016, 2017, 2018, 2020, 2021)},
    2019: "boletim-reservas-2019.pdf",
    **{a: f"boletim-anual-reservas-{a}.pdf" for a in range(2022, 2026)},
}
# ano: (provadas, totais) como publicadas; tuplas de duas parcelas somam as não reconhecidas
TOTAIS: dict[int, tuple] = {
    2000: ("8.464,744", "12.961,282"),
    2001: ("8.495,828", "12.992,624"),
    2002: ("9.804,580", "13.075,807"),
    2003: ("10.601,904", "13.493,940"),
    2004: ("11.243,3", "14.768,4"),
    2005: ("11.772,64", "16.132,30"),
    2006: ("12.181,62", "18.174,87"),
    2007: (("11.410,95", "1.212,88"), ("16.887,81", "3.492,60")),
    2008: (("12.638,52", "162,90"), ("20.070,74", "782,75")),
    2009: (("12.176,35", "699,32"), ("19.257,79", "1.896,40")),
    2010: (("13.986,71", "259,62"), ("26.930,18", "1.537,25")),
    2011: (("14.287,68", "762,67"), ("25.943,65", "4.139,09")),
    2012: (("14.524,23", "790,45"), ("25.215,84", "3.340,19")),
    2013: (("14.719,21", "861,14"), ("25.810,37", "4.372,95")),
    2014: ("16.182,29", "31.763,42"),
    2015: ("13.033,7", "24.473,2"),
    2016: ("12.666,10", "22.741,55"),
    2017: ("12.835,06", "23.629,66"),
    2018: ("13.238,53", "23.850,54"),
    2019: ("12.712,89", "21.848,95"),
    2020: ("11.889,62", "20.245,90"),
    2021: ("13.242", "24.242"),
    2022: ("14.856", "26.922"),
    2023: ("15.894", "27.531"),
    2024: ("16.840,68", "29.176,28"),
    2025: ("17.488,13", "28.877,20"),
}
CONTINGENTES = {
    2015: "3.010,4",
    2016: "4.579,24",
    2017: "6.117,60",
    2018: "4.859,42",
    2019: "4.502,49",
    2020: "6.189,71",
    2024: "6.997,10",
    2025: "6.714,54",
}
FONTES = {
    f"anp_reservas_{a}": {
        "url": RES + n,
        "arquivo": n,
        "uso": f"reservas de petróleo em 31/12/{a} (boletim da ANP)",
    }
    for a, n in sorted(NOMES.items())
} | {
    "anp_previsao_empresas": {
        "url": PREV + "previsao-producao.csv",
        "arquivo": "previsao-producao.csv",
        "uso": "produção prevista pelas empresas, por bacia (programas anuais de produção)",
    }
}


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def _texto(pdf: Path) -> str:
    import pymupdf

    with pymupdf.open(pdf) as d:
        return " ".join(p.get_text() for p in d)


def main() -> int:
    arq = baixar(FONTES, RAIZ / "build/fontes/reservas")
    linhas = []
    for ano, (provadas, totais) in TOTAIS.items():
        texto = _texto(arq[f"anp_reservas_{max(ano, 2001)}"])
        for medida, x in (
            ("1P", provadas),
            ("3P", totais),
            ("contingentes", CONTINGENTES.get(ano)),
        ):
            if x is None:
                continue
            partes = x if isinstance(x, tuple) else (x,)
            for p in partes:
                if p not in texto:
                    raise SystemExit(f"{ano}: {medida} {p} não está no boletim")
            linhas.append((ano, medida, round(sum(map(_num, partes)), 3)))
    pasta = RAIZ / "dados/base/anp"
    pd.DataFrame(linhas, columns=["ano", "medida", "milhoes_barris"]).to_parquet(
        pasta / "reservas_petroleo.parquet", index=False
    )
    p = pd.read_csv(arq["anp_previsao_empresas"], encoding="utf-8-sig", decimal=",", thousands=".")
    p = p.rename(
        columns={
            "BACIA": "bacia",
            "AMBIENTE": "ambiente",
            "ANO": "ano",
            "VAZÃO PETRÓLEO": "petroleo_m3_dia",
            "VAZÃO GÁS": "gas_mil_m3_dia",
            "VAZÃO INJEÇÃO GÁS": "injecao_gas_mil_m3_dia",
        }
    )
    cols = ["petroleo_m3_dia", "gas_mil_m3_dia", "injecao_gas_mil_m3_dia"]
    p[["bacia", "ambiente", "ano", *cols]].astype(dict.fromkeys(cols, float)).to_parquet(
        pasta / "previsao_empresas.parquet", index=False
    )
    registrar(arq, FONTES, "# Entradas das reservas: scripts/montar_base_reservas.py.\n")
    print(pd.DataFrame(linhas).pivot(index=0, columns=1, values=2).to_string())
    print(p.groupby("ano")[cols].sum().round(0).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
