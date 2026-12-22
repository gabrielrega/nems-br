"""Séries históricas dos motores do teste retroativo (fase 5).

O teste retroativo recalibra o modelo num ano base do passado e roda até o último ano do BEN
com os motores realizados. Este módulo monta esses motores a partir da base Brasil
(`dados/base/`) e das séries compiladas em `dados/base/retro/historico_motores.yaml`.

Convenção de preços: R$ do último ano do BEN (2025), deflacionados pelo IPCA médio do ano,
como no resto do modelo.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from nemsbr.dados.mercado import _sem_acento
from nemsbr.tdm.constantes import BBL_POR_M3, TEP_M3, media_anual, mistura_anidro_mensal

REGIOES = ["N", "NE", "CO", "SE", "S"]

# GLP em R$/13 kg e GNV em R$/m³ -> R$/GJ (mesmos fatores de scripts/calibrar_precos.py).
GLP_GJ_POR_KG = 0.04647  # PCI 11.100 kcal/kg (ANP)
GNV_GJ_POR_M3 = 0.0373 * 1.055056  # PCS de 9.400 kcal/m³, como no gás do EFP-BR
GJ_POR_UNIDADE = {"glp": 13.0 * GLP_GJ_POR_KG, "gnv": GNV_GJ_POR_M3}


def carregar_compilado(raiz: Path) -> dict:
    caminho = raiz / "dados/base/retro/historico_motores.yaml"
    return yaml.safe_load(caminho.read_text("utf-8"))


def interpolar_pontos(pontos: dict[int, float], anos: list[int]) -> pd.Series:
    """Interpolação linear entre os pontos; fora deles, extrapola com a inclinação do par de
    pontos mais próximo."""
    x = np.array(sorted(pontos), dtype=float)
    y = np.array([pontos[int(a)] for a in x], dtype=float)
    out = {}
    for a in anos:
        if a <= x[0]:
            i = 0
        elif a >= x[-1]:
            i = len(x) - 2
        else:
            out[a] = float(np.interp(a, x, y))
            continue
        incl = (y[i + 1] - y[i]) / (x[i + 1] - x[i])
        out[a] = float(y[i] + incl * (a - x[i]))
    return pd.Series(out)


def mistura_anidro_anual(anos: list[int]) -> pd.Series:
    """Média anual do teor de anidro, pela vigência mês a mês."""
    return pd.Series({a: media_anual(mistura_anidro_mensal, a) for a in anos})


def mistura_biodiesel_ben(ben: pd.DataFrame, fatores_ben: dict, anos: list[int]) -> pd.Series:
    """Teor de biodiesel em volume implícito no consumo rodoviário do BEN."""
    rod = ben[ben.conta == "RODOVIÁRIO"].pivot_table(index="ano", columns="fonte", values="valor")
    bio = rod["BIODIESEL"] / (TEP_M3["biodiesel"] * fatores_ben["biodiesel"])
    dz = rod["ÓLEO DIESEL"] / (TEP_M3["diesel_a"] * fatores_ben["diesel_a"])
    return (bio / (bio + dz)).reindex(anos)


def fracao_flex(compilado: dict, anos: list[int]) -> pd.Series:
    pontos = {int(a): float(v["valor"]) for a, v in compilado["frota_flex"]["pontos"].items()}
    return interpolar_pontos(pontos, anos)


def habitantes_por_domicilio(compilado: dict, anos: list[int]) -> pd.Series:
    p = compilado["habitantes_por_domicilio"]["pontos"]
    return interpolar_pontos({int(a): float(v["valor"]) for a, v in p.items()}, anos)


def participacao_regional(compilado: dict, pop25: dict, anos: list[int]) -> pd.DataFrame:
    """Participação de cada macrorregião na população (linhas: anos; colunas: regiões)."""
    c10 = compilado["populacao_regional"]["pontos"][2010]
    s10 = pd.Series({r: float(c10[r]) for r in REGIOES})
    s10 = s10 / s10.sum()
    s25 = pd.Series({r: float(pop25[r]) for r in REGIOES})
    s25 = s25 / s25.sum()
    linhas = {}
    for a in anos:
        w = min(max((a - 2010) / 15, 0.0), 1.0)
        linhas[a] = (1 - w) * s10 + w * s25
    return pd.DataFrame(linhas).T


def deflator(ipca: pd.DataFrame, ano_precos: int) -> pd.Series:
    """Fator que leva R$ correntes do ano a R$ de `ano_precos` (IPCA médio anual)."""
    media = ipca.groupby("ano")["ipca"].mean()
    return media.loc[ano_precos] / media


def ler_precos_glp_gnv(caminhos: list[Path]) -> pd.DataFrame:
    """Preço médio mensal ao consumidor de GLP (R$/13 kg) e GNV (R$/m³) no Brasil, ponderado
    pelo número de postos pesquisados em cada UF. Colunas: ano, mes, produto, preco."""
    partes = []
    for caminho in caminhos:
        bruto = pd.read_excel(caminho, header=None)
        i = next(i for i in range(60) if "PRODUTO" in [str(v).strip() for v in bruto.iloc[i]])
        x = bruto.iloc[i + 1 :].copy()
        x.columns = [_sem_acento(c) for c in bruto.iloc[i]]
        x = x[x["PRODUTO"].isin(["GLP", "GNV"])]
        datas = pd.to_datetime(x["MES"])
        partes.append(
            pd.DataFrame(
                {
                    "ano": datas.dt.year,
                    "mes": datas.dt.month,
                    "produto": x["PRODUTO"].str.lower(),
                    "preco": pd.to_numeric(x["PRECO MEDIO REVENDA"], errors="coerce"),
                    "postos": pd.to_numeric(x["NUMERO DE POSTOS PESQUISADOS"], errors="coerce"),
                }
            )
        )
    d = pd.concat(partes).dropna()
    d = d[d.postos > 0]
    out = d.groupby(["ano", "mes", "produto"]).apply(
        lambda g: float((g.preco * g.postos).sum() / g.postos.sum()), include_groups=False
    )
    return out.rename("preco").reset_index()


def precos_glp_gnv_reais(mensal: pd.DataFrame, ipca: pd.DataFrame, ano_precos: int) -> pd.DataFrame:
    """Média anual em R$ de `ano_precos` por GJ. Colunas: ano, glp, gnv."""
    m = mensal.merge(ipca, on=["ano", "mes"])
    base = ipca.loc[ipca.ano == ano_precos, "ipca"].mean()
    m["real"] = m.preco * base / m.ipca / m.produto.map(GJ_POR_UNIDADE)
    return m.groupby(["ano", "produto"])["real"].mean().unstack()


def precos_consumidor_reais(
    precos: pd.DataFrame,
    vendas: pd.DataFrame,
    ipca: pd.DataFrame,
    uf_regiao: dict[str, str],
    ano_precos: int,
) -> pd.DataFrame:
    """Preço ao consumidor anual por macrorregião e Brasil, em R$ de `ano_precos`/l,
    ponderado pelas vendas mensais de cada UF (como na calibração da fase 2).
    Colunas: ano, regiao, produto, preco."""
    base = ipca.loc[ipca.ano == ano_precos, "ipca"].mean()
    p = precos.merge(ipca, on=["ano", "mes"])
    p["real"] = p.preco_revenda * base / p.ipca
    pv = p.merge(vendas, on=["ano", "mes", "uf", "produto"]).dropna(subset=["real", "m3"])
    pv["regiao"] = pv.uf.map(uf_regiao)
    pv["rm"] = pv.real * pv.m3
    reg = pv.groupby(["ano", "regiao", "produto"])[["rm", "m3"]].sum()
    br = pv.groupby(["ano", "produto"])[["rm", "m3"]].sum()
    br["regiao"] = "BR"
    br = br.set_index("regiao", append=True).reorder_levels(["ano", "regiao", "produto"])
    t = pd.concat([reg, br])
    return (t.rm / t.m3).rename("preco").reset_index()


def volumes_regionais(vendas: pd.DataFrame, uf_regiao: dict[str, str]) -> pd.DataFrame:
    """Vendas anuais por macrorregião, mil m³. Colunas: ano, regiao, produto, volume."""
    v = vendas.assign(regiao=vendas.uf.map(uf_regiao))
    return (v.groupby(["ano", "regiao", "produto"]).m3.sum() / 1e3).rename("volume").reset_index()


def carga_refino(proc: pd.DataFrame, refinarias: list[str], anos: list[int]) -> pd.DataFrame:
    """Carga processada (petróleo e outras cargas) por refinaria, mil b/d (linhas: anos).
    Ano de 365 dias, como em scripts/calibrar_refino.py."""
    c = proc[proc.ano.isin(anos) & proc.refinaria.isin(refinarias)]
    c = c.pivot_table(index="ano", columns="refinaria", values="m3", aggfunc="sum")
    return c.reindex(index=anos, columns=refinarias).fillna(0.0) / 1e3 * BBL_POR_M3 / 365


def cana_destilada_ben(ben: pd.DataFrame) -> pd.Series:
    """Produtos da cana que entram nas destilarias, 10³ tep: a medida do etanol de cana. O BEN
    separa o milho desde 2021; antes, o etanol de milho (pouco) está junto."""
    x = ben[(ben.conta == "DESTILARIAS") & (ben.fonte_id == "produtos_da_cana")]
    return -x.set_index("ano")["valor"].astype(float)


def etanol_consumo_ben(ben: pd.DataFrame) -> pd.Series:
    """Consumo final de etanol, 10³ tep."""
    x = ben[(ben.conta == "CONSUMO FINAL") & (ben.fonte == "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO")]
    return x.set_index("ano")["valor"].astype(float)


def producao_petroleo(ep: pd.DataFrame, anos: list[int]) -> pd.Series:
    """Produção nacional de petróleo, mil b/d (mesma soma de scripts/calibrar_refino.py)."""
    p = ep[ep.variavel == "petroleo_m3"].groupby("ano").valor.sum()
    return (p.reindex(anos) / 1e3 * BBL_POR_M3 / 365).astype(float)
