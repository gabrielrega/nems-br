"""Estimação do TDM-BR com dados públicos (ANP, IBGE, PDE 2035).

Três equações, cada uma análoga a um bloco do TDM da EIA (source/tran.f, AEO2025):

1. Demanda do ciclo Otto (análoga ao VMT por motorista, sub-rotina TVMT): ajuste parcial em
   logaritmo, com renda per capita e custo por unidade de energia.
       ln e_t = a + λ ln e_{t−1} + b_y ln y_t + b_c ln c_t + d·covid + τ·t
   e = energia Otto per capita (gasolina C + etanol hidratado), y = PIB per capita,
   c = custo médio por tep do mix Otto, em R$ de 2025.
2. Demanda de diesel B (no lugar do bloco de carga, tranfrt.f): mesma forma, com o PIB.
3. Escolha da frota flex (análoga à sub-rotina FLEXSHR): logit binomial entre etanol hidratado
   e gasolina C, com constante por UF e coeficiente comum na diferença de preço por litro de
   gasolina C equivalente em energia. Painel mensal 2010–2025, com a fração flex da série
   única (Sindipeças até 2025, PDE 2035 depois).

Tudo em R$ de 2025 (deflator: IPCA, média de 2025 = 1).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .constantes import TEP_M3, media_anual, mistura_anidro_mensal, tep_por_m3_gasolina_c

ANO_BASE = 2025


@dataclass
class Resultado:
    nome: str
    formula: str
    amostra: str
    n: int
    coef: dict[str, float]
    erro_padrao: dict[str, float]
    r2: float
    notas: list[str] = field(default_factory=list)


def _real(precos: pd.DataFrame, ipca: pd.DataFrame) -> pd.DataFrame:
    base = ipca.loc[ipca["ano"] == ANO_BASE, "ipca"].mean()
    p = precos.merge(ipca, on=["ano", "mes"])
    p["preco_real"] = p["preco_revenda"] * base / p["ipca"]
    return p


def populacao_historica(pop_ibge: pd.DataFrame, pop_pde: pd.DataFrame) -> pd.Series:
    """Estimativas do IBGE até 2009 e série do PDE 2035 (base IBGE) desde 2010."""
    a = pop_ibge[pop_ibge["ano"] < 2010].set_index("ano")["populacao"]
    b = pop_pde[pop_pde["ano"] >= 2010].set_index("ano")["populacao"]
    return pd.concat([a, b]).sort_index()


def base_anual(vendas, precos, ipca, pib, pop) -> pd.DataFrame:
    """Série anual nacional 2001–2025 para as equações 1 e 2."""
    v = vendas[vendas["ano"] <= ANO_BASE]
    q = v.groupby(["ano", "produto"])["m3"].sum().unstack() / 1e3  # mil m³
    p = _real(precos, ipca).merge(v, on=["ano", "mes", "uf", "produto"])
    pr = (
        p.groupby(["ano", "produto"])
        .apply(lambda g: np.average(g["preco_real"], weights=g["m3"]), include_groups=False)
        .unstack()
    )
    d = pd.DataFrame(index=q.index)
    d["e_gasc"] = q["gasolina_c"] * TEP_M3["gasolina_c"]
    d["e_hid"] = q["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    d["e_otto"] = d["e_gasc"] + d["e_hid"]
    d["diesel_b"] = q["diesel_b"]
    # custo por tep (R$ mil de 2025 por tep) do mix Otto
    cg = pr["gasolina_c"] / TEP_M3["gasolina_c"]
    ce = pr["etanol_hidratado"] / TEP_M3["etanol_hidratado"]
    d["custo_otto"] = (cg * d["e_gasc"] + ce * d["e_hid"]) / d["e_otto"]
    d["preco_diesel"] = pr["diesel_b"]
    d = d.join(pib.set_index("ano")).join(pop.rename("populacao"))
    return d.dropna()


def estimar_otto(d: pd.DataFrame) -> Resultado:
    import statsmodels.formula.api as smf

    x = d.copy()
    x["le"] = np.log(x["e_otto"] / x["populacao"])
    x["le1"] = x["le"].shift()
    x["ly"] = np.log(x["pib_volume"] / x["populacao"])
    x["lc"] = np.log(x["custo_otto"])
    x["covid"] = (x.index == 2020).astype(int)
    x["t"] = x.index - 2000
    x = x.dropna()
    f = "le ~ le1 + ly + lc + covid + t"
    r = smf.ols(f, data=x).fit(cov_type="HC1")
    return Resultado(
        "otto",
        f,
        f"{x.index.min()}–{x.index.max()}, anual, Brasil",
        int(r.nobs),
        r.params.to_dict(),
        r.bse.to_dict(),
        float(r.rsquared),
        [
            "Erros-padrão robustos (HC1).",
            "A tendência absorve a motorização dos anos 2000; na projeção ela fica na trajetória "
            "de referência do PDE 2035, e as elasticidades valem para os desvios.",
        ],
    )


def estimar_diesel(d: pd.DataFrame) -> Resultado:
    import statsmodels.formula.api as smf

    x = d.copy()
    x["ld"] = np.log(x["diesel_b"])
    x["ld1"] = x["ld"].shift()
    x["lpib"] = np.log(x["pib_volume"])
    x["lp"] = np.log(x["preco_diesel"])
    x["covid"] = (x.index == 2020).astype(int)
    x = x.dropna()
    f = "ld ~ ld1 + lpib + lp + covid"
    r = smf.ols(f, data=x).fit(cov_type="HC1")
    return Resultado(
        "diesel",
        f,
        f"{x.index.min()}–{x.index.max()}, anual, Brasil",
        int(r.nobs),
        r.params.to_dict(),
        r.bse.to_dict(),
        float(r.rsquared),
        [
            "Erros-padrão robustos (HC1).",
            "Vendas totais de diesel B (todos os usos), como aproximação do rodoviário.",
        ],
    )


def base_flex(vendas, precos, ipca, fracao_flex: pd.Series, anos=(2010, ANO_BASE)) -> pd.DataFrame:
    """Painel mensal por UF para o logit da frota flex."""
    p = _real(precos, ipca)
    v = vendas[vendas["ano"].between(*anos)]
    q = v.pivot_table(index=["ano", "mes", "uf"], columns="produto", values="m3").reset_index()
    pr = p.pivot_table(
        index=["ano", "mes", "uf"], columns="produto", values="preco_real"
    ).reset_index()
    d = q.merge(pr, on=["ano", "mes", "uf"], suffixes=("", "_preco"))
    d["mistura"] = [mistura_anidro_mensal(a, m) for a, m in zip(d["ano"], d["mes"], strict=True)]
    tep_gc = d["mistura"].map(tep_por_m3_gasolina_c)
    d["e_gasc"] = d["gasolina_c"] * tep_gc
    d["e_hid"] = d["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    fracao = d["ano"] + (d["mes"] - 0.5) / 12
    d["fracao_flex"] = np.interp(fracao, fracao_flex.index + 0.5, fracao_flex.to_numpy())
    d["s"] = (d["e_hid"] / (d["e_hid"] + d["e_gasc"]) / d["fracao_flex"]).clip(1e-3, 0.999)
    d["logit"] = np.log(d["s"] / (1 - d["s"]))
    # diferença de preço por litro de gasolina C equivalente em energia
    d["x"] = (
        d["gasolina_c_preco"] - d["etanol_hidratado_preco"] * tep_gc / TEP_M3["etanol_hidratado"]
    )
    d["peso"] = d["e_hid"] + d["e_gasc"]
    return d.dropna(subset=["logit", "x", "peso"]).reset_index(drop=True)


def estimar_flex(d: pd.DataFrame) -> Resultado:
    import statsmodels.formula.api as smf

    f = "logit ~ x + C(uf) + C(mes)"
    r = smf.wls(f, data=d, weights=d["peso"]).fit(cov_type="cluster", cov_kwds={"groups": d["uf"]})
    ufs = {k.split("[T.")[1].rstrip("]"): v for k, v in r.params.items() if k.startswith("C(uf)")}
    coef = {"x": float(r.params["x"]), "Intercept": float(r.params["Intercept"])}
    return Resultado(
        "flex",
        f,
        f"{int(d.ano.min())}–{int(d.ano.max())}, mensal, 27 UFs, ponderado pela energia",
        int(r.nobs),
        coef,
        {"x": float(r.bse["x"])},
        float(r.rsquared),
        [
            "Erros-padrão agrupados por UF.",
            f"Constantes por UF (relativas à primeira UF): {len(ufs)} estimadas; o modelo "
            "recalibra as constantes por macrorregião no ano base.",
        ],
    )


def fracao_flex_pde(frota: pd.DataFrame) -> pd.Series:
    """Fração flex da frota do ciclo Otto (flex / (flex + gasolina + etanol dedicado)),
    pela composição da frota circulante do PDE 2035 (caderno de transportes, figura 15)."""
    f = frota.set_index("ano")
    return f["flex"] / (f["flex"] + f["gasolina"] + f["etanol"])


def fracao_flex_unica(
    sindipecas: pd.Series, pde: pd.Series, anos, emenda: int = ANO_BASE
) -> pd.Series:
    """Série única da fração flex: a do Sindipeças até `emenda` e, depois, o nível de `emenda`
    multiplicado pela variação relativa da frota do PDE 2035 (interpolada; constante depois do
    último ano do PDE)."""
    anos = list(anos)
    p = pd.Series(np.interp(anos, pde.index, pde.to_numpy()), index=anos)
    p_emenda = float(np.interp(emenda, pde.index, pde.to_numpy()))
    return pd.Series(
        {
            a: float(sindipecas.loc[a])
            if a <= emenda
            else float(sindipecas.loc[emenda]) * p[a] / p_emenda
            for a in anos
        }
    )


def mistura_media(ano: int) -> float:
    return media_anual(mistura_anidro_mensal, ano)
