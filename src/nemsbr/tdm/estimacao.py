"""Estimação do TDM-BR com dados públicos (ANP, IBGE, PDE 2035).

Três equações, cada uma análoga a um bloco do TDM da EIA (source/tran.f, AEO2025):

1. Demanda do ciclo Otto (análoga ao VMT por motorista, sub-rotina TVMT): ajuste parcial em
   logaritmo, com renda per capita e custo por unidade de energia.
       ln e_t = a + λ ln e_{t−1} + b_y ln y_t + b_c ln c_t + d·covid + τ·t
   e = energia Otto per capita (gasolina C + etanol hidratado), y = PIB per capita,
   c = custo médio por tep do mix Otto, em R$ de 2025.
2. Demanda de diesel B (no lugar do bloco de carga, tranfrt.f): mesma forma, com o PIB.
3. Escolha da frota flex (análoga à sub-rotina FLEXSHR): logit entre etanol hidratado e
   gasolina C, com constante por UF, coeficiente comum na diferença de preço por litro de
   gasolina C equivalente em energia e o logit do ano anterior (inércia). Painel anual por UF,
   2010–2025, com as parcelas dos flex e dos carros a etanol no uso da frota (FRT-4).

Tudo em R$ de 2025 (deflator: IPCA, média de 2025 = 1).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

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


def populacao_ibge(base: Path, fim: int = ANO_BASE) -> pd.Series:
    """População do IBGE, milhões, todo ano até `fim`: estimativas até 2009 e a revisão de 2024 das
    projeções desde 2010, com os anos que faltam interpolados em log. Não usa o PDE."""
    est = pd.read_parquet(base / "ibge/populacao_estimada.parquet").set_index("ano").populacao
    rev = pd.read_parquet(base / "macro/populacao_idade.parquet")
    rev = rev[rev.revisao == 2024].groupby("ano").pessoas.sum() / 1e6
    s = pd.concat([est[est.index < 2010], rev])
    s[ANO_BASE] = est[ANO_BASE]  # já da mesma revisão
    s = s.sort_index()
    s = np.log(s).reindex(range(int(s.index.min()), int(s.index.max()) + 1)).interpolate()
    return np.exp(s).loc[:fim]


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


def participacao_flex(h, fracao_flex, fracao_etanol):
    """Participação do etanol no consumo dos flex: tira da parcela `h` do hidratado na energia
    Otto o que os carros só a etanol consomem e divide pela parcela dos flex."""
    return (h - fracao_etanol) / fracao_flex


ANOS_PRE_FLEX = [2001, 2002]


def intensidade_etanol_dedicado(
    vendas: pd.DataFrame, parcelas: pd.DataFrame, grupo: str = "uf"
) -> pd.Series:
    """Peso dos carros só a etanol em cada UF (ou outra coluna `grupo`), em relação à parcela
    nacional da FRT-4: a parcela do hidratado na energia Otto em 2001–2002 sobre a da FRT-4 nos
    mesmos anos. Antes dos flex (2003), só esses carros usavam hidratado. Anidro: 24% (o teor
    variou de 20% a 25%; o efeito na energia da gasolina C é menor que 2%)."""
    v = vendas[vendas["ano"].isin(ANOS_PRE_FLEX)]
    q = v.groupby([grupo, "produto"])["m3"].sum().unstack()
    e_hid = q["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    h = e_hid / (e_hid + q["gasolina_c"] * tep_por_m3_gasolina_c(0.24))
    return h / float(parcelas.loc[ANOS_PRE_FLEX, "etanol"].mean())


def base_flex(
    vendas, precos, ipca, parcelas: pd.DataFrame, anos=(2009, ANO_BASE), grupo: str = "uf"
) -> pd.DataFrame:
    """Painel anual por UF (ou outra coluna `grupo` de `vendas`) para o logit da frota flex.
    `parcelas`: índice ano, colunas flex e etanol (FRT-4), com 2001–2002 para a distribuição dos
    carros só a etanol (`intensidade_etanol_dedicado`). Preços: médias dos meses e UFs pesadas
    pela energia. Colunas: grupo, ano, h, x, peso, s, logit, logit_ant."""
    p = _real(precos, ipca)
    v = vendas[vendas["ano"].between(*anos)]
    grupos = v.drop_duplicates("uf").set_index("uf")[grupo] if grupo != "uf" else None
    q = v.pivot_table(index=["ano", "mes", "uf"], columns="produto", values="m3").reset_index()
    pr = p.pivot_table(
        index=["ano", "mes", "uf"], columns="produto", values="preco_real"
    ).reset_index()
    d = q.merge(pr, on=["ano", "mes", "uf"], suffixes=("", "_preco"))
    d["mistura"] = [mistura_anidro_mensal(a, m) for a, m in zip(d["ano"], d["mes"], strict=True)]
    tep_gc = d["mistura"].map(tep_por_m3_gasolina_c)
    d["e_gasc"] = d["gasolina_c"] * tep_gc
    d["e_hid"] = d["etanol_hidratado"] * TEP_M3["etanol_hidratado"]
    # diferença de preço por litro de gasolina C equivalente em energia
    d["x"] = (
        d["gasolina_c_preco"] - d["etanol_hidratado_preco"] * tep_gc / TEP_M3["etanol_hidratado"]
    )
    d["peso"] = d["e_hid"] + d["e_gasc"]
    d = d.dropna(subset=["x", "peso"])
    if grupos is not None:
        d[grupo] = d["uf"].map(grupos)
    d["xp"] = d["x"] * d["peso"]
    a = d.groupby([grupo, "ano"])[["e_hid", "xp", "peso"]].sum().reset_index()
    w = intensidade_etanol_dedicado(vendas, parcelas, grupo)
    a["h"], a["x"] = a["e_hid"] / a["peso"], a["xp"] / a["peso"]
    s = participacao_flex(
        a["h"], a["ano"].map(parcelas["flex"]), a["ano"].map(parcelas["etanol"]) * a[grupo].map(w)
    )
    a["s"] = s.clip(3e-3, 0.997)
    a["logit"] = np.log(a["s"] / (1 - a["s"]))
    a["logit_ant"] = a.groupby(grupo)["logit"].shift()
    return a[[grupo, "ano", "h", "x", "peso", "s", "logit", "logit_ant"]]


def estimar_flex(d: pd.DataFrame) -> Resultado:
    import statsmodels.formula.api as smf

    f = "logit ~ x + logit_ant + C(uf)"
    d = d.dropna().reset_index(drop=True)
    r = smf.wls(f, data=d, weights=d["peso"]).fit(cov_type="cluster", cov_kwds={"groups": d["uf"]})
    ufs = {k.split("[T.")[1].rstrip("]"): v for k, v in r.params.items() if k.startswith("C(uf)")}
    coef = {k: float(r.params[k]) for k in ("x", "logit_ant", "Intercept")}
    return Resultado(
        "flex",
        f,
        f"{int(d.ano.min())}–{int(d.ano.max())}, anual, 27 UFs, ponderado pela energia",
        int(r.nobs),
        coef,
        {k: float(r.bse[k]) for k in ("x", "logit_ant")},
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


def estoque_historico(vendas: pd.DataFrame, curvas: dict, anos) -> pd.DataFrame:
    """Estoque de leves por combustível no fim de cada ano (FRT-1 e FRT-2)."""
    from .frota import estoque

    return pd.DataFrame({a: estoque(vendas, a, curvas) for a in anos}).T


def parcelas_historicas(
    vendas: pd.DataFrame, curvas: dict, peso_eletrificado: float, anos
) -> pd.DataFrame:
    """Parcelas dos flex e dos carros só a etanol no uso da frota Otto (FRT-4), por ano."""
    from .frota import parcelas_uso

    p = {a: parcelas_uso(vendas, a, curvas, peso_eletrificado) for a in anos}
    return pd.DataFrame(p, index=["flex", "etanol"]).T


def constante_flex(s: float, s_ant: float, x: float, gama: float, inercia: float) -> float:
    """Constante do logit que reproduz `s` no ano base, dada a participação do ano anterior."""
    k = math.log(s / (1 - s)) - inercia * math.log(s_ant / (1 - s_ant)) - gama * x
    return float(k)


def calibrar_sucateamento(
    vendas: pd.DataFrame, frota: pd.DataFrame, a: dict[str, float]
) -> dict[str, float]:
    """`b` da curva de sobrevivência de cada categoria, com o `a` do inventário do MMA fixo,
    que minimiza o erro quadrático em log contra a frota estimada pela Anfavea."""
    from scipy.optimize import minimize_scalar

    from .frota import sobrevivencia

    out = {}
    for c, a_c in a.items():
        v = vendas[vendas.categoria == c].groupby("ano").unidades.sum()
        obs = frota[frota.categoria == c].set_index("ano").frota

        def erro(b, v=v, obs=obs, a_c=a_c):
            tot = 0.0
            for ano, n in obs.items():
                s = v.loc[:ano]
                est = float((s.to_numpy() * sobrevivencia(ano - s.index.to_numpy(), a_c, b)).sum())
                tot += (math.log(est) - math.log(n)) ** 2
            return tot

        out[c] = float(minimize_scalar(erro, bounds=(-0.3, -0.03), method="bounded").x)
    return out


def estimar_vendas(d: pd.DataFrame) -> Resultado:
    """FRT-3, vendas de leves por habitante, por mínimos quadrados não lineares:
        ln v = a + λ ln v₋₁ + c·(k·exp(β·(Y − 1)) − ln p₋₁) + d·covid,
    com v = vendas por habitante, p = frota por habitante e Y = PIB per capita (2025 = 1). O
    termo k·exp(β·(Y − 1)) é o log da posse desejada (forma de Gompertz, Dargay e Gately), a
    menos de uma constante que fica em `a`: a posse desejada cresce com a renda e satura.
    `d`: índice ano, colunas vendas, frota (fim do ano), populacao (milhões) e Y."""
    from scipy.optimize import least_squares

    x = d.copy()
    x["lv"] = np.log(x["vendas"] / (x["populacao"] * 1e6))
    x["lp"] = np.log(x["frota"] / (x["populacao"] * 1e6))
    x["lv1"], x["lp1"] = x["lv"].shift(), x["lp"].shift()
    x["covid"] = (x.index == 2020).astype(float)
    x = x.dropna()
    nomes = ["a", "lambda", "c", "k", "beta", "covid"]

    def residuo(q):
        a, lam, c, k, be, dc = q
        alvo = k * np.exp(be * (x["Y"] - 1))
        return a + lam * x["lv1"] + c * (alvo - x["lp1"]) + dc * x["covid"] - x["lv"]

    r = least_squares(residuo, [-2.0, 0.5, 0.8, -0.3, -5.0, -0.1])
    gl = len(x) - len(nomes)
    cov = np.linalg.inv(r.jac.T @ r.jac) * float(np.sum(r.fun**2)) / gl
    ep = np.sqrt(np.diag(cov))
    return Resultado(
        "vendas",
        "ln v = a + λ·ln v₋₁ + c·(k·exp(β·(Y − 1)) − ln p₋₁) + d·covid",
        f"{x.index.min()}–{x.index.max()}, anual, Brasil",
        len(x),
        {n: float(v) for n, v in zip(nomes, r.x, strict=True)},
        {n: float(v) for n, v in zip(nomes, ep, strict=True)},
        float(1 - np.var(r.fun) / np.var(x["lv"])),
        [
            "Mínimos quadrados não lineares; erros-padrão pela jacobiana.",
            "v: vendas de leves por habitante; p: frota de leves por habitante (FRT-2); Y: PIB "
            "per capita, 2025 = 1. O juro real (Selic deflacionada pelo IPCA) não saiu "
            "significativo numa versão log-linear e ficou de fora.",
            "Sem o termo de Gompertz (ln Y no lugar), a elasticidade-renda de longo prazo das "
            "vendas sai 5,4 e a frota explode na projeção.",
        ],
    )


def estimar_intensidade(d: pd.DataFrame) -> Resultado:
    """Intensidade de uso do Otto (energia por veículo da frota Otto efetiva), ajuste parcial:
    ln i = a + λ ln i₋₁ + b_y ln y + b_c ln c + d·covid. `d`: índice ano, colunas e_otto,
    frota_otto, pib_volume, populacao, custo_otto."""
    import statsmodels.formula.api as smf

    x = d.copy()
    x["li"] = np.log(x["e_otto"] / x["frota_otto"])
    x["li1"] = x["li"].shift()
    x["ly"] = np.log(x["pib_volume"] / x["populacao"])
    x["lc"] = np.log(x["custo_otto"])
    x["covid"] = (x.index == 2020).astype(int)
    x = x.dropna()
    f = "li ~ li1 + ly + lc + covid"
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
            "Energia Otto por veículo da frota Otto efetiva (FRT-2). A motorização está na "
            "frota; a equação não tem tendência (o termo de tendência sai não significativo).",
        ],
    )


def mistura_media(ano: int) -> float:
    return media_anual(mistura_anidro_mensal, ano)
