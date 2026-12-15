"""Ponte entre as regionalizações do NEMS-BR, passando pelas UFs.

Regionalização mista (decisão do plano): a eletricidade usa os subsistemas do SIN e a demanda
e o abastecimento usam as macrorregiões do IBGE. As duas se ligam pelas 27 UFs, cada uma com
uma macrorregião e um subsistema (config/dimensoes_uf.yaml).

- Somar de UF para macrorregião ou para subsistema é exato (`agregar`).
- Passar de subsistema para macrorregião, ou o contrário, exige um peso por UF, porque um
  subsistema cobre UFs de mais de uma macrorregião. `converter` recebe esse peso
  explicitamente (por exemplo, o consumo de eletricidade por UF): não há peso implícito.
"""

from __future__ import annotations

import pandas as pd

from .registro import COLUNAS, Registro


def tabela_uf(registro: Registro) -> pd.DataFrame:
    """Uma linha por UF: uf, ibge, sin."""
    if not registro.mapeamento_uf:
        raise ValueError("o registro não tem mapeamento por UF (config/dimensoes_uf.yaml)")
    return pd.DataFrame(
        [(uf, m["ibge"], m["sin"]) for uf, m in sorted(registro.mapeamento_uf.items())],
        columns=["uf", "ibge", "sin"],
    )


def incidencia(registro: Registro) -> pd.DataFrame:
    """Quantas UFs de cada macrorregião (colunas) estão em cada subsistema (linhas)."""
    t = tabela_uf(registro)
    return pd.crosstab(t["sin"], t["ibge"])


def agregar(df: pd.DataFrame, registro: Registro, para: str) -> pd.DataFrame:
    """Soma linhas por UF (regiao = UF_XX) para 'ibge' ou 'sin'."""
    if para not in {"ibge", "sin"}:
        raise ValueError("para precisa ser 'ibge' ou 'sin'")
    destino = tabela_uf(registro).set_index("uf")[para]
    fora = sorted(set(df["regiao"]) - set(destino.index))
    if fora:
        raise ValueError(f"regiões que não são UF: {fora}")
    out = df.assign(regiao=df["regiao"].map(destino))
    return out.groupby(["variavel", "regiao", "setor", "ano"], as_index=False)["valor"].sum()[
        COLUNAS
    ]


def converter(
    df: pd.DataFrame, registro: Registro, de: str, para: str, peso_uf: pd.Series
) -> pd.DataFrame:
    """Leva totais de uma regionalização para a outra, repartindo pelas UFs.

    `peso_uf` é indexado por UF (UF_XX). O total de cada região de origem é repartido entre as
    suas UFs na proporção do peso e depois somado na regionalização de destino. O total
    nacional se conserva.
    """
    if {de, para} != {"ibge", "sin"}:
        raise ValueError("converte só entre 'ibge' e 'sin'")
    t = tabela_uf(registro).set_index("uf")
    faltam = sorted(set(t.index) - set(peso_uf.index))
    if faltam:
        raise ValueError(f"peso_uf sem as UFs {faltam}")
    if (peso_uf < 0).any():
        raise ValueError("peso_uf tem valores negativos")
    pesos = t.assign(peso=peso_uf.reindex(t.index))
    pesos["fracao"] = pesos["peso"] / pesos.groupby(de)["peso"].transform("sum")
    if pesos["fracao"].isna().any():
        vazias = sorted(set(pesos.loc[pesos["fracao"].isna(), de]))
        raise ValueError(f"peso total zero nas regiões de origem {vazias}")
    por_uf = df.merge(
        pesos.reset_index()[["uf", de, para, "fracao"]], left_on="regiao", right_on=de
    )
    por_uf["valor"] = por_uf["valor"] * por_uf["fracao"]
    por_uf["regiao"] = por_uf[para]
    return por_uf.groupby(["variavel", "regiao", "setor", "ano"], as_index=False)["valor"].sum()[
        COLUNAS
    ]
