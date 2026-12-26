"""Entradas do WHAM lidas do restart do IEO2023: demandas, preço do petróleo e séries fixadas.

A EIA ajusta o consumo ao STEO e ao AEO antes de chamar o WHAM. No restart convergido esse ajuste já
está nos totais (`totliqkbpd` e `totnatgastcf`), então aqui a demanda de cada região é o total menos
o consumo do próprio WHAM (refino, perdas do gás), repartido pelos produtos com a energia do
restart.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from .restart import RestartWEPS
from .wham_dados import DIAS, PETROLEO, TBTU_POR_BCFD, Dados

TIPOS_RESTART = {
    "Heavy_Sour": "heavy_sour",
    "Heavy_Sweet": "heavy_sweet",
    "Light_Sweet": "light_sweet",
    "Med_Sour": "med_sour",
    "Med_Sweet": "med_sweet",
    "Condensate": "condensate",
}
MMBTU_POR_BARRIL_BRENT = 1 / 0.172  # conversão usada pelo WHAM (wham.py, wptprc)
BCFD_POR_TCF = 1000 / DIAS
GAS_DO_WHAM = ("qngrf", "qnglgin", "qnglpin", "qgtlprod", "qngpptr")
TBTU_POR_MBD = {"stillgas": 2294.755, "catcoke": 2198.76}
BARRIL_POR_TONELADA_COQUE = 1 / 0.18144


@dataclass
class RefinoBrasil:
    """Refino e comércio do Brasil dados por outro modelo, milhões de b/d. Os derivados usam os
    nomes do WHAM, com o óleo combustível num grupo só (`resid`)."""

    petroleo_nacional: float  # produção que fica no país
    petroleo_importado: float
    exportacao: dict[str, float]
    importacao: dict[str, float]


@dataclass
class Entradas:
    demanda: pd.DataFrame  # região do IEO × produto × ano (longo): valor
    parcela: dict[str, tuple[str, float]]  # região de demanda do WHAM: (região do IEO, parcela)
    brent: pd.Series  # US$ de 2015/b
    brent_gas: pd.Series  # o de referência, que forma o preço do gás
    henry_hub: pd.Series  # milhões de US$/Bcf (= US$/MMBtu × 1,037)
    petroleo: pd.DataFrame  # (região, tipo) × ano, milhões de b/d: resultado da EIA
    ate_steo: int  # último ano em que a produção de petróleo segue o STEO
    petroleo_steo: pd.DataFrame  # região × ano
    gas: pd.DataFrame  # região do IEO × ano, Bcf/d: resultado da EIA
    gas_hist: pd.Series  # região de oferta, 2021
    lgn: pd.DataFrame
    ganho_refino: pd.DataFrame
    consumo_refino_eua: pd.DataFrame
    perdas_gas_eua: pd.Series
    perda_arrendamento: pd.Series  # parcela, por região de oferta
    precos_gas_2021: dict[str, float]  # região de demanda: milhões de US$/Bcf
    precos: dict[str, pd.DataFrame]  # do restart, para comparar: US$/MMBtu
    liquidos_exogenos: pd.DataFrame
    # produção do Brasil dada pelo NEMS-BR (WHM-17): ano -> (petróleo, milhões de b/d; gás, Bcf/d)
    brasil: dict[int, tuple[float, float]] | None = None
    # a demanda de gás do Brasil já inclui a das refinarias (a do NEMS-BR inclui; a da EIA, não)
    gas_refino_brasil_na_demanda: bool = False
    refino_brasil: dict[int, RefinoBrasil] | None = None  # do NEMS-BR (WHM-23)


def _pib(d: Dados, dat: RestartWEPS) -> pd.DataFrame:
    """Parcela de cada região de demanda do WHAM na região do IEO, pelo PIB em PPC de 2018 a 2021
    dos países que o restart traz (a EIA completa com a Oxford Economics)."""
    g = dat.ler("cn_gdp_ppp").rename(index={"CHI": "CHN", "BRZ": "BRA", "SKO": "KOR", "UAE": "ARE"})
    g = g.loc[~g.index.duplicated(), range(2018, 2022)].mean(axis=1).rename("pib")
    r = d.regioes[["ISO Country Code", "IEO Region Code", "WHAM Demand Region"]].dropna()
    r = r.merge(g, left_on="ISO Country Code", right_index=True, how="left").fillna({"pib": 0.0})
    x = r.groupby(["IEO Region Code", "WHAM Demand Region"]).pib.sum().reset_index()
    tot = x.groupby("IEO Region Code").pib.transform("sum")
    n = x.groupby("IEO Region Code").pib.transform("size")
    x["parcela"] = np.where(tot > 0, x.pib / tot.where(tot > 0, 1.0), 1.0 / n)
    return x.rename(columns={"IEO Region Code": "ieo", "WHAM Demand Region": "dem"})


def _gas_2021(base: Path, d: Dados) -> dict[str, float]:
    x = pd.read_csv(base / "History/wholesale_gas_prices.csv")
    ultimo = x.loc[x.iloc[:, 0].astype(int).idxmax()]
    par = d.regioes[["IEO Region Code", "WHAM Demand Region"]].dropna().drop_duplicates()
    return {
        "dem_" + r: float(ultimo[i]) * 1.037 for i, r in par.itertuples(index=False) if i in ultimo
    }


def carregar(raiz: Path, d: Dados, anos: list[int], caso: str = "R") -> Entradas:
    """`caso`: R (referência), HP ou LP (preço alto e baixo do petróleo)."""
    pasta = raiz / "build/weps/ieo2023/Inputs"
    base = raiz / "build/weps/ieo2023/Source/models/WHAM/Inputs"
    mapa = pd.read_excel(base / "restart_var_in.xlsx")
    fatores = pd.read_excel(base / "unit_conversion.xlsx", header=1).set_index("commodity")
    with RestartWEPS(pasta / "Restart_final_R.hdf5") as ref:
        brent_gas = ref.ler("wptprc")["val"].loc[anos] * MMBTU_POR_BARRIL_BRENT
    with RestartWEPS(pasta / f"Restart_final_{caso}.hdf5") as dat:
        ler = dat.ler
        # consumo por produto, trilhões de Btu, com o ajuste ao STEO repartido pelos líquidos
        partes: dict[str, pd.DataFrame] = {}
        for var, c in zip(mapa["var"], mapa["commodity"], strict=True):
            x = ler(var)[anos]
            if var == "qngtr":
                x = x - ler("qngpptr")[anos]
            partes[c] = partes.get(c, 0.0) + x
        liquidos = {c: x for c, x in partes.items() if c != "natgas"}
        fisico = {c: x * fatores.at[c, "barrel_bcf/trillionbtu"] for c, x in liquidos.items()}
        soma = sum(fisico.values())
        refino_mbd = (
            ler("qoprf")[anos] / TBTU_POR_MBD["stillgas"]
            + ler("qpcrf")[anos] / TBTU_POR_MBD["catcoke"]
        )
        total = ler("totliqkbpd")[anos] / 1000 - refino_mbd
        dem = {c: x / soma * total for c, x in fisico.items()}
        gas_wham = sum(ler(v)[anos] for v in GAS_DO_WHAM) / TBTU_POR_BCFD
        dem["natgas"] = ler("totnatgastcf")[anos] * BCFD_POR_TCF - gas_wham

        # líquidos que não vêm do petróleo: saem da demanda do refino
        exo: dict[str, pd.DataFrame] = {}

        def somar(c: str, x: pd.DataFrame) -> None:
            exo[c] = exo.get(c, 0.0) + x.reindex(columns=anos).fillna(0.0)

        idx = dem["gasoline"].index
        bio = {}
        for nome in ("ethanol", "biomass_based_diesel"):
            arq = {"ethanol": "ethanol_input", "biomass_based_diesel": "biomass_based_diesel_input"}
            x = pd.read_csv(base / f"Exogenous/{arq[nome]}.csv").set_index("yr").T
            x.index = [str(i).split(".")[0] for i in x.index]
            bio[nome] = x.groupby(level=0).sum().reindex(idx).fillna(0.0)
        soma_eua = bio["ethanol"].loc["USA"] + bio["biomass_based_diesel"].loc["USA"]
        for nome, c in (("ethanol", "gasoline"), ("biomass_based_diesel", "distillate")):
            x = bio[nome].reindex(columns=anos).copy()
            x.loc["USA"] = (
                ler("svbiofuel").loc["USA", anos] * bio[nome].loc["USA"] / soma_eua
            ).reindex(anos)
            somar(c, x)
        for var, pesos in (
            ("svctlprod", {"gasoline": 0.55, "distillate": 0.25, "kerojet": 0.2}),
            ("svgtlprod", {"gasoline": 0.55, "distillate": 0.25, "kerojet": 0.2}),
            ("svother", {"gasoline": 1.0}),
        ):
            arq = {"svctlprod": "ctl", "svgtlprod": "gtl", "svother": "other"}[var]
            x = pd.read_csv(base / f"Exogenous/{arq}_input.csv")
            x = x.pivot_table(index="IEO_Region_Code", columns="yr", values="QDEM") / 1000
            x = x.reindex(idx).fillna(0.0).reindex(columns=anos).fillna(0.0)
            x.loc["USA"] = ler(var).loc["USA", anos]
            for c, p in pesos.items():
                somar(c, x * p)
        for c, x in exo.items():
            dem[c] = dem[c] - x

        longo = pd.concat(
            [
                x.rename_axis(index="ieo", columns="ano")
                .stack()
                .rename("valor")
                .reset_index()
                .assign(produto=c)
                for c, x in dem.items()
            ]
        )
        if (longo.valor < -1e-6).any():
            raise ValueError(f"demanda negativa:\n{longo[longo.valor < -1e-6]}")
        demanda = longo[["ieo", "produto", "ano", "valor"]].reset_index(drop=True)
        parcela = {"dem_" + x.dem: (x.ieo, float(x.parcela)) for x in _pib(d, dat).itertuples()}

        tipos = {v: ler(f"svregionalproduction/{k}") for k, v in TIPOS_RESTART.items()}
        petroleo = pd.concat(tipos)[[*range(2021, max(anos) + 1)]]
        petroleo.index = pd.MultiIndex.from_tuples([("sup_" + r, c) for c, r in petroleo.index])
        steo = ler("svsteo/crude")[[2021, 2022, 2023, 2024]].copy()
        steo.index = "sup_" + steo.index
        reg = d.regioes[["ISO Country Code", "IEO Region Code", "WHAM Supply Region"]].dropna()
        hist = ler("svhngas")[2021].rename("v")
        hist = reg.merge(hist, left_on="ISO Country Code", right_index=True)
        hist = hist.groupby("WHAM Supply Region").v.sum() * BCFD_POR_TCF
        hist.index = "sup_" + hist.index
        perda = (ler("qnglpin")[2021] / ler("supngas")[2021]).fillna(0.0)
        par = reg[["IEO Region Code", "WHAM Supply Region"]].drop_duplicates()
        perda = pd.Series(
            {"sup_" + s: float(perda.get(i, 0.0)) for i, s in par.itertuples(index=False)}
        )
        eua = pd.DataFrame(
            {
                "gas": ler("qngrf").loc["USA", anos] / TBTU_POR_BCFD,
                "gas_combustivel": ler("qoprf").loc["USA", anos] / TBTU_POR_MBD["stillgas"],
                "coque": ler("qpcrf").loc["USA", anos] / TBTU_POR_MBD["catcoke"],
            }
        )
        perdas_eua = sum(ler(v).loc["USA", anos] for v in ("qnglgin", "qnglpin", "qngpptr"))
        return Entradas(
            demanda=demanda,
            parcela=parcela,
            brent=ler("wptprc")["val"].loc[anos] * MMBTU_POR_BARRIL_BRENT,
            brent_gas=brent_gas,
            henry_hub=ler("hhngprc")["val"].loc[anos] * 1.037,
            petroleo=petroleo,
            ate_steo=2024 if caso == "R" else 2022,
            petroleo_steo=steo,
            gas=ler("svngas")[[2021, *[a for a in anos if a != 2021]]] * BCFD_POR_TCF,
            gas_hist=hist,
            lgn=ler("svngpl")[anos],
            ganho_refino=ler("svrefinerygain")[anos],
            consumo_refino_eua=eua,
            perdas_gas_eua=perdas_eua / TBTU_POR_BCFD,
            perda_arrendamento=perda,
            precos_gas_2021=_gas_2021(base, d),
            precos={v: ler(v) for v in ("pmgtr", "pdstr", "pjftr", "plgtr", "pngpg")},
            liquidos_exogenos=pd.concat(exo),
        )


__all__ = ["PETROLEO", "Entradas", "carregar"]


def peso_do_preco(casos: dict[str, Entradas], ano: int, brent: float) -> tuple[str, float]:
    """O caso (HP ou LP) que cerca o Brent do ano (US$ de 2015/b) e o peso dele contra o R."""
    r = casos["R"].brent[ano]
    c = "HP" if brent > r else "LP"
    faixa = np.log(casos[c].brent[ano] / r)
    if abs(faixa) <= 1e-6:
        return c, 0.0
    return c, float(np.clip(np.log(brent / r) / faixa, 0.0, 1.0))


def interpolar(casos: dict[str, Entradas], brent: pd.Series) -> Entradas:
    """O mundo da EIA para outro Brent (US$ de 2015/b): interpola, no log do preço e ano a ano,
    entre a referência (R) e o caso de preço alto (HP) ou baixo (LP). Fora da faixa dos três, usa o
    extremo. O preço do gás segue o da referência, como nos casos da EIA."""
    r = casos["R"]
    outro, peso = {}, {}
    for ano, b in brent.items():
        outro[ano], peso[ano] = peso_do_preco(casos, ano, b)
    anos = list(brent.index)

    def por_coluna(campo: str) -> pd.DataFrame:
        x = getattr(r, campo).copy()
        for a in anos:
            y = getattr(casos[outro[a]], campo)[a].reindex(x.index).fillna(0.0)
            x[a] = (1 - peso[a]) * x[a] + peso[a] * y
        return x

    def por_linha(campo: str):
        x = getattr(r, campo).copy()
        for a in anos:
            x.loc[a] = (1 - peso[a]) * x.loc[a] + peso[a] * getattr(casos[outro[a]], campo).loc[a]
        return x

    chave = ["ieo", "produto", "ano"]
    dem = r.demanda.set_index(chave).valor
    outras = {c: e.demanda.set_index(chave).valor.reindex(dem.index) for c, e in casos.items()}
    nivel = dem.index.get_level_values("ano")
    w = pd.Series(nivel.map(peso), dem.index).fillna(0.0)
    alto = pd.Series(nivel.map(outro), dem.index) == "HP"
    alvo = outras["HP"].where(alto, outras["LP"])
    novo = r.brent.astype(float).copy()
    novo.loc[anos] = brent
    return replace(
        r,
        demanda=((1 - w) * dem + w * alvo).rename("valor").reset_index(),
        brent=novo,
        henry_hub=por_linha("henry_hub"),
        petroleo=por_coluna("petroleo"),
        gas=por_coluna("gas"),
        lgn=por_coluna("lgn"),
        ganho_refino=por_coluna("ganho_refino"),
        consumo_refino_eua=por_linha("consumo_refino_eua"),
        perdas_gas_eua=por_linha("perdas_gas_eua"),
    )
