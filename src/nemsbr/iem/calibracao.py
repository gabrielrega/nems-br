"""Calibração do IEM-BR.

Preços (IEM-8 e IEM-14, adaptados): para cada fluxo de comércio exterior (petróleo e
derivados, importação e exportação), a razão entre o preço implícito da ANP e o Brent no
ano base. A decisão do plano é calibrar no BEN mais recente (ano base); a média e a faixa
históricas ficam registradas para comparação.

Petróleo segue a forma do IEM da EIA: com o preço do pesado ácido `P_hs = r_hs·Brent`, o
preço de um tipo de petróleo é `P = (P_hs − a·Brent)/(1 − a)`. Dado o `k = P/Brent`
observado no ano base, o coeficiente é `a = (r_hs − k)/(1 − k)`.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

VOLUME_MINIMO = 1.0  # mil bbl/d no ano base: fluxos menores ficam fora do MVP


@dataclass
class Calibracao:
    ano_base: int
    fluxos: pd.DataFrame  # fluxo, produto, operacao, volume, preco, k, k_media, k_min, k_max
    excluidos: pd.DataFrame  # fluxos abaixo do volume mínimo
    cobertura_valor: float  # fração do valor do ano base coberta pelos fluxos incluídos


def coeficiente_tipo(k: float, r_hs: float) -> float:
    """`a` do IEM-8 que reproduz `P/Brent = k` com `P_hs = r_hs·Brent`."""
    if k == 1.0:
        raise ValueError("k = 1 não tem coeficiente: o tipo seria o próprio Brent")
    return (r_hs - k) / (1 - k)


# Produtos que o refino (fase 3) troca com o exterior: entram nos dois sentidos, qualquer que
# seja o volume do ano base, para que o modelo linear tenha preço de importação e de exportação.
PRODUTOS_REFINO = [
    "asfalto",
    "coque",
    "gasolina_a",
    "glp",
    "lubrificante",
    "nafta",
    "parafina",
    "querosene_de_aviacao",
    "solvente",
    "oleo_combustivel",
    "oleo_diesel",
]


def calibrar(
    anual_anp: pd.DataFrame, brent: pd.DataFrame, ano_base: int, janela_historica: tuple[int, int]
) -> Calibracao:
    b = brent.set_index("ano")["valor"]
    a = anual_anp.copy()
    a["fluxo"] = a["produto_id"] + "_" + a["operacao"]
    a["k"] = a["usd_por_bbl"] / a["ano"].map(b)

    base = a[a["ano"] == ano_base].set_index("fluxo")
    if base.empty:
        raise ValueError(f"sem dados da ANP para o ano base {ano_base}")
    hist = a[a["ano"].between(*janela_historica) & (a["mil_bbl_dia"] > 0)]
    estat = hist.groupby("fluxo")["k"].agg(k_media="mean", k_min="min", k_max="max")

    dentro = (base["mil_bbl_dia"] >= VOLUME_MINIMO) | (
        base["produto_id"].isin(PRODUTOS_REFINO) & (base["mil_bbl_dia"] > 0)
    )
    fluxos = base[dentro].join(estat)
    fluxos = pd.DataFrame(
        {
            "fluxo": fluxos.index,
            "produto": fluxos["produto"],
            "operacao": fluxos["operacao"],
            "volume": fluxos["mil_bbl_dia"],
            "preco": fluxos["usd_por_bbl"],
            "k": fluxos["k"],
            "k_media": fluxos["k_media"],
            "k_min": fluxos["k_min"],
            "k_max": fluxos["k_max"],
        }
    ).reset_index(drop=True)
    excl = base[~dentro]
    excluidos = pd.DataFrame(
        {"fluxo": excl.index, "volume": excl["mil_bbl_dia"], "valor_usd": excl["valor_usd"]}
    ).reset_index(drop=True)
    cobertura = base.loc[dentro, "valor_usd"].sum() / base["valor_usd"].sum()
    return Calibracao(ano_base, fluxos, excluidos, float(cobertura))
