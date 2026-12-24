"""Carga do SIN a partir do consumo de eletricidade (fase 5, DEM-7), por origem móvel.

Compara regras para levar o consumo final do BEN à carga do ONS, com o consumo realizado, em dez
anos à frente no máximo. Grava docs/estimacao/carga_consumo.md.

    python scripts/avaliar_carga.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402

from nemsbr.emm import calibracao as ec  # noqa: E402

GW_POR_MIL_TEP = 11.63 / 8760  # GW médios
INICIO, FIM = 2006, 2025
MAXIMO = 10
ADOTADA = "razão parada (adotada)"
AMOSTRAS = {  # a carga passa a incluir usinas pequenas em 2021 e geração distribuída em 2023
    "2006 a 2020, sem quebra na carga": (INICIO, 2020),
    "2006 a 2025, com as quebras de 2021 e 2023": (INICIO, FIM),
}


def series() -> pd.DataFrame:
    b = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = b[b.fonte == "ELETRICIDADE"].pivot_table(index="ano", columns="conta", values="valor")
    b = b * GW_POR_MIL_TEP
    carga = ec.ler_mensal(RAIZ)["carga"].groupby(["ano", "mes"]).sum().groupby("ano").mean() / 1e3
    t = pd.DataFrame(
        {
            "consumo": b["CONSUMO FINAL"],
            "perdas": -b["PERDAS NA DISTRIBUIÇÃO E ARMAZENAGEM"],
            "industria": b["INDUSTRIAL - TOTAL"] + b["SETOR ENERGÉTICO"],
            "carga": carga,
        }
    ).loc[INICIO:FIM]
    t["fora"] = t.consumo + t.perdas - t.carga  # autoprodução e sistemas isolados
    return t


def prever(t: pd.DataFrame, b: int, a: int) -> dict[str, float]:
    x, y = t.loc[b], t.loc[a]
    razao = t.carga / t.consumo
    out = {
        ADOTADA: y.consumo * razao[b],
        "perdas em % e parte fora do SIN paradas": y.consumo * (1 + x.perdas / x.consumo) - x.fora,
        "perdas em % paradas, parte fora do SIN segue a indústria": (
            y.consumo * (1 + x.perdas / x.consumo) - x.fora * y.industria / x.industria
        ),
    }
    if b - 4 >= INICIO:
        out["tendência de 4 anos da razão"] = out[ADOTADA] * (razao[b] / razao[b - 4]) ** (
            (a - b) / 4
        )
    return out


def erros(t: pd.DataFrame, ini: int, fim: int) -> pd.DataFrame:
    linhas = [
        (nome, a - b, 100 * np.log(v / t.carga[a]))
        for b in range(ini, fim)
        for a in range(b + 1, min(b + MAXIMO, fim) + 1)
        for nome, v in prever(t, b, a).items()
    ]
    e = pd.DataFrame(linhas, columns=["regra", "h", "e"])
    e["abs"] = e.e.abs()
    g = e.groupby("regra", sort=False)
    return pd.DataFrame(
        {
            "medio": g["abs"].mean(),
            "vies": g.e.mean(),
            "um": e[e.h == 1].groupby("regra")["abs"].mean(),
            "longo": e[e.h >= 5].groupby("regra")["abs"].mean(),
        }
    ).loc[e.regra.unique()]


def main() -> int:
    t = series()
    razao = t.carga / t.consumo
    pde = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    pde = pde["ligacoes"]["razao_carga_consumo"]
    anos = (2006, 2010, 2015, 2020, 2022, 2023, 2024, 2025)
    c = ec.ler_mensal(RAIZ)["carga"].groupby(["ano", "mes"]).sum().groupby("ano").mean() / 1e3
    s = pd.read_parquet(RAIZ / "dados/base/ons/sin_ano_corrente.parquet")
    atual = s[s.variavel == "carga"].groupby("mes").valor.sum().mean() / 1e3
    L = [
        "# Da eletricidade consumida à carga do SIN (gerado)",
        "",
        "Gerado por `scripts/avaliar_carga.py`. GW médios. O consumo é o final do BEN, com a "
        "autoprodução; a carga é a do ONS. A parte fora do SIN é o consumo mais as perdas menos a "
        "carga: autoprodução que não passa pela rede e sistemas isolados.",
        "",
        f"| | {' | '.join(map(str, anos))} |",
        "|---|" + "---:|" * len(anos),
        f"| consumo final | {' | '.join(_n(t.consumo[a]) for a in anos)} |",
        f"| perdas | {' | '.join(_n(t.perdas[a]) for a in anos)} |",
        f"| fora do SIN | {' | '.join(_n(t.fora[a]) for a in anos)} |",
        f"| carga | {' | '.join(_n(t.carga[a]) for a in anos)} |",
        f"| carga / consumo | {' | '.join(_n(razao[a], 3) for a in anos)} |",
        "",
        "Desde 2021 a carga inclui as usinas pequenas e, desde 2023, a geração distribuída.",
        "",
        "## Teste",
        "",
        f"Origem móvel, até {MAXIMO} anos à frente, com o consumo realizado. Erros da carga em %.",
        "",
    ]
    for nome, (ini, fim) in AMOSTRAS.items():
        L += [
            f"### {nome}",
            "",
            "| regra | erro médio | viés | a 1 ano | de 5 a 10 anos |",
            "|---|---:|---:|---:|---:|",
            *[
                f"| {r} | {_n(x.medio)} | {_n(x.vies)} | {_n(x.um)} | {_n(x.longo)} |"
                for r, x in erros(t, ini, fim).iterrows()
            ],
            "",
        ]
    L += [
        "## O que isso muda",
        "",
        f"- **Adotada: a razão de {FIM}, parada.** É a de menor erro médio nas duas amostras. A do "
        f"PDE sobe {_n(100 * (pde[2030] - 1))}% até 2030 e {_n(100 * (pde[2035] - 1))}% até 2035; "
        "no histórico, a tendência da razão é a pior regra.",
        "- As regras que separam perdas e autoprodução fazem mais sentido, mas não ganham. Se a "
        "autoprodução parar de crescer, a razão sobe, e a carga fica subestimada.",
        f"- **2026.** A carga medida até 22 de dezembro cresceu {_n(100 * (atual / c[FIM] - 1))}% "
        f"({_n(atual)} GW médios). No despacho, 2026 usa a carga medida; de 2027 em diante, a das "
        "demandas.",
    ]
    txt = "\n".join(L) + "\n"
    (RAIZ / "docs/estimacao/carga_consumo.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
