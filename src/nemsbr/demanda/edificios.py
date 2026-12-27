"""Estoques que movem a eletricidade dos edifícios (DEM-11 e DEM-12).

- Residencial: estoque de eletrodomésticos por domicílio. Acumula o volume de vendas do varejo de
  móveis e eletrodomésticos (PMC/IBGE) e retira os aparelhos por uma curva de Weibull com vida
  mediana de 15 anos. É o papel do estoque de equipamentos do RDM, sem separar os aparelhos.
- Comercial: área construída (Atlas da Eficiência Energética, EPE). A obra nova acompanha o valor
  adicionado dos serviços e uma parcela fixa da área sai de uso por ano, como no CDM.

- Casas, calor (DEM-15): cada grau-dia acima de 22 °C soma uma parcela ao consumo por domicílio, e
  essa parcela cresce com o ar-condicionado.
- Casas, solar (DEM-16): a energia do telhado usada na própria casa não passa pelo medidor e se soma
  ao consumo.

O projeto e o teste retroativo usam as mesmas funções.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from pathlib import Path

import pandas as pd

VIDA_MEDIANA = 15  # anos; hipótese, com sensibilidade em docs/estimacao/eletricidade_edificios.md
FORMA = 3  # forma da Weibull
CRESCIMENTO_ANTERIOR = 0.03  # vendas antes de 2000 (início da PMC), ao ano; hipótese
ANOS_ANTERIORES = 40
DEMOLICAO = 0.015  # parcela da área que sai de uso por ano; hipótese
JANELA_OBRA = range(2019, 2024)  # anos que dão a obra nova por unidade de valor adicionado
DEFASAGEM_PRECO = [0.5, 0.35, 0.15]  # a do RDM (DEM-9)
INDICES = ["eletrodomesticos", "area_comercial"]
ROTULOS = {
    "eletrodomesticos": "Estoque de eletrodomésticos por domicílio",
    "area_comercial": "Área construída comercial",
}


def sobrevivencia(idade: float, vida: float = VIDA_MEDIANA) -> float:
    """Parcela dos aparelhos ainda em uso com `idade` anos."""
    return math.exp(-math.log(2) * (idade / vida) ** FORMA)


def completar_vendas(
    vendas: Mapping[int, float], crescimento: float = CRESCIMENTO_ANTERIOR
) -> dict[int, float]:
    """Vendas com os anos anteriores à PMC retroprojetados."""
    ini = min(vendas)
    antes = {
        ini - i: float(vendas[ini]) / (1 + crescimento) ** i for i in range(ANOS_ANTERIORES, 0, -1)
    }
    return {**antes, **{int(a): float(v) for a, v in sorted(vendas.items())}}


def estoque(vendas: Mapping[int, float], ano: int, vida: float = VIDA_MEDIANA) -> float:
    """Aparelhos em uso no ano, na unidade das vendas."""
    return sum(v * sobrevivencia(ano - a, vida) for a, v in vendas.items() if a <= ano)


def proxima_area(area: float, servicos: float, obra: float) -> float:
    """Área do ano: a do ano anterior sem a demolição, mais a obra nova. `obra` é a área nova por
    unidade do índice de valor adicionado dos serviços."""
    return area * (1 - DEMOLICAO) + obra * servicos


def obra_por_servicos(area: pd.Series, servicos: pd.Series) -> float:
    nova = area - area.shift() * (1 - DEMOLICAO)
    anos = list(JANELA_OBRA)
    return float(nova.loc[anos].mean() / servicos.loc[anos].mean())


def prolongar_area(area: pd.Series, servicos: pd.Series, fim: int) -> pd.Series:
    """Leva a área publicada (até 2023) ao ano `fim`, com o valor adicionado realizado."""
    obra, a = obra_por_servicos(area, servicos), area.copy()
    for t in range(int(area.index.max()) + 1, fim + 1):
        a.loc[t] = proxima_area(float(a.loc[t - 1]), float(servicos.loc[t]), obra)
    return a


def carga_do_calor(c: Mapping, ano: int) -> float:
    """DEM-15: log do consumo por domicílio pedido pelo calor. `c`: a sensibilidade por grau-dia em
    2015, o que ela ganha por década, os graus-dia observados e os do clima médio, que vale nos anos
    sem dado."""
    graus = c["graus"].get(ano, c["graus_clima"])
    return (c["sensibilidade_2015"] + c["ganho_por_decada"] * (ano + 0.5 - 2015) / 10) * graus


def efeito_do_calor(c: Mapping, ano: int, base: int) -> float:
    return math.exp(carga_do_calor(c, ano) - carga_do_calor(c, base))


def solar_propria(c: Mapping, mw_inicio: float, mw_fim: float) -> float:
    """DEM-16: energia solar usada nas casas (10³ tep), pela capacidade distribuída média do ano."""
    return c["tep_por_mw"] * (mw_inicio + mw_fim) / 2000


def ler_vendas(raiz: Path) -> dict[int, float]:
    v = pd.read_parquet(raiz / "dados/base/edificios/vendas_eletrodomesticos.parquet")
    return v.set_index("ano")["indice"].astype(float).to_dict()


def ler_area(raiz: Path) -> pd.Series:
    a = pd.read_parquet(raiz / "dados/base/edificios/area_comercial.parquet")
    return a.set_index("ano")["milhoes_m2"].astype(float)


def indices_historicos(
    raiz: Path, domicilios: pd.Series, servicos: pd.Series, ano_base: int, fim: int
) -> pd.DataFrame:
    """Índices realizados (ano base = 1). A área começa em 2006 e, depois de 2023, é projetada."""
    vendas = completar_vendas(ler_vendas(raiz))
    anos = [a for a in domicilios.dropna().index if 2000 <= a <= fim]
    k = pd.Series({a: estoque(vendas, a) for a in anos}) / domicilios.reindex(anos)
    area = prolongar_area(ler_area(raiz), servicos, fim)
    d = pd.DataFrame({"eletrodomesticos": k, "area_comercial": area})
    return d / d.loc[ano_base]


class Projecao:
    """Estoques da projeção, ano a ano, a partir da calibração (`edificios`)."""

    def __init__(self, cal: dict, ano_base: int):
        self.base = ano_base
        self.elasticidade = float(cal["elasticidade_vendas"])
        self.obra = float(cal["obra_por_servicos"])
        self.vendas = {int(a): float(v) for a, v in cal["vendas"].items()}
        self.area = {ano_base: float(cal["area_ano_base"])}
        self.k_base = estoque(self.vendas, ano_base)

    def rodar(self, ano: int, domicilios: float, renda: float, servicos: float) -> dict[str, float]:
        """Índices do ano (ano base = 1). `domicilios`, `renda` (PIB per capita) e `servicos`
        são índices do ano. Os anos são rodados em ordem; repetir um ano o recalcula."""
        if ano > self.base:
            self.vendas[ano] = self.vendas[self.base] * domicilios * renda**self.elasticidade
            self.area[ano] = proxima_area(self.area[ano - 1], servicos, self.obra)
        return {
            "eletrodomesticos": estoque(self.vendas, ano) / self.k_base / domicilios,
            "area_comercial": self.area[ano] / self.area[self.base],
        }


def _preco_glp(base: Path, fim: int) -> pd.Series:
    """Preço real do GLP (ANP, desde julho de 2001), média geométrica com os pesos da DEM-9. Os anos
    anteriores à pesquisa repetem o primeiro preço."""
    from nemsbr.retro import historico as h

    p = h.precos_glp_gnv_reais(
        pd.read_parquet(base / "anp/precos_glp_gnv_mensal.parquet"),
        pd.read_parquet(base / "ibge/ipca_mensal.parquet"),
        fim,
    )["glp"]
    ln = p.map(math.log).reindex(range(2001 - len(DEFASAGEM_PRECO) + 1, fim + 1)).bfill()
    media = sum(w * ln.shift(i) for i, w in enumerate(DEFASAGEM_PRECO))
    return media.loc[2001:].map(math.exp)


def painel(raiz: Path, ben_g: dict[str, pd.DataFrame], fim: int = 2025) -> pd.DataFrame:
    """Série anual (2000–`fim`) para estimar e avaliar: consumo de eletricidade (10³ tep; o
    residencial por domicílio), PIB per capita, valor adicionado dos serviços e os dois índices;
    para a cocção, GLP e lenha das casas por habitante e o preço do GLP com a defasagem da DEM-9."""
    from nemsbr.retro import historico as h
    from nemsbr.tdm.estimacao import populacao_ibge

    base = raiz / "dados/base"
    pop = populacao_ibge(base, fim)
    anos = range(2000, fim + 1)
    pop = pop.reindex(range(2000, fim + 1)).bfill()
    dom = pop / h.habitantes_por_domicilio(h.carregar_compilado(raiz), list(anos))
    va = pd.read_parquet(base / "ibge/va_setorial.parquet")
    va = va.pivot(index="ano", columns="setor", values="valor")
    d = pd.DataFrame(
        {
            "residencial": ben_g["residencial"]["eletricidade"] / dom,
            "comercial": ben_g["comercial"]["eletricidade"],
            "publico": ben_g["publico"]["eletricidade"],
            "pib_per_capita": va["pib"] / pop,
            "servicos": va["servicos"],
            "domicilios": dom,
            "populacao": pop,
            "glp": ben_g["residencial"]["glp"] / pop,
            "lenha": ben_g["residencial"]["lenha"] / pop,
            "preco_glp": _preco_glp(base, fim),
        }
    ).loc[2000:fim]
    return d.join(indices_historicos(raiz, dom, va["servicos"], fim, fim))


def estimar(
    y: pd.Series, x: pd.Series, ini: int, fim: int, diferencas: bool = False
) -> dict[str, float]:
    """Coeficiente de ln(x) em ln(y), com dummy de 2020 e 2021 quando estão na amostra. `y` já vem
    em log e sem a parte da atividade."""
    import statsmodels.formula.api as smf

    d = pd.DataFrame({"y": y, "x": x}).loc[ini:fim].dropna()
    if diferencas:
        d = d.diff().dropna()
    d["covid"] = d.index.isin([2020, 2021]).astype(float)
    com_covid = " + covid" if d["covid"].any() else ""
    r = smf.ols("y ~ x" + com_covid, d).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    return {
        "coef": float(r.params["x"]),
        "ep": float(r.bse["x"]),
        "t": float(r.tvalues["x"]),
        "n": int(r.nobs),
    }
