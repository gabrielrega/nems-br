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
from nemsbr.lfmm.calibracao import dias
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
    """Carga processada (petróleo e outras cargas) por refinaria, mil b/d (linhas: anos),
    com os dias de cada ano, como no LFMM-BR."""
    c = proc[proc.ano.isin(anos) & proc.refinaria.isin(refinarias)]
    c = c.pivot_table(index="ano", columns="refinaria", values="m3", aggfunc="sum")
    c = c.reindex(index=anos, columns=refinarias).fillna(0.0) / 1e3 * BBL_POR_M3
    return c.div([dias(a) for a in anos], axis=0)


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
    """Produção nacional de petróleo, mil b/d (mesma soma da calibração do LFMM-BR)."""
    p = ep[ep.variavel == "petroleo_m3"].groupby("ano").valor.sum()
    return (p.reindex(anos) / 1e3 * BBL_POR_M3 / [dias(a) for a in anos]).astype(float)


# --- preços endógenos (etapa 2) -----------------------------------------------------------
PRODUTOS_PRODUTOR = {
    "gasolina a": "gasolina_a",
    "gasolina a comum": "gasolina_a",
    "oleo diesel": "oleo_diesel",
    "biodiesel b-": "biodiesel",
}
INICIO_ETANOL_MILHO = 2017  # antes, a diferença entre BEN e Conab é ano civil contra safra


def ler_precos_produtor(caminhos: list[Path]) -> pd.DataFrame:
    """Preço dos produtores e importadores (ANP, semanal, Brasil), média do ano em R$ correntes por
    litro, com tributos federais e sem ICMS. Só gasolina A comum, óleo diesel automotivo (todos os
    tipos) e biodiesel (só desde 2022). Colunas: ano, produto, preco, semanas."""
    partes = []
    for caminho in caminhos:
        x = pd.read_excel(caminho, header=None).iloc[:, [0, 1, 8]]
        x.columns = ["nome", "inicio", "preco"]
        nome = x["nome"].astype(str).str.split("(").str[0].map(_sem_acento)
        nome = nome.str.lower().str.replace(r"[^a-z -]", "", regex=True).str.strip()
        x["produto"] = nome.map(PRODUTOS_PRODUTOR)
        x["inicio"] = pd.to_datetime(x["inicio"], errors="coerce", format="mixed", dayfirst=True)
        x["preco"] = pd.to_numeric(x["preco"], errors="coerce")
        partes.append(x.dropna(subset=["produto", "inicio", "preco"]))
    d = pd.concat(partes)
    d["ano"] = (d["inicio"] + pd.Timedelta(days=3)).dt.year  # o meio da semana decide o ano
    return d.groupby(["ano", "produto"])["preco"].agg(preco="mean", semanas="size").reset_index()


def oferta_etanol(cana: pd.DataFrame, ben: pd.DataFrame, ano_fim: int) -> pd.DataFrame:
    """Oferta de etanol, mil m³ (ATR em mil t). Milho: produção do BEN menos o etanol de cana da
    Conab, desde 2017. Exportação líquida do BEN. O BEN mede em tep; o volume usa a proporção de
    anidro e hidratado da safra. Índice: ano."""
    c = cana.loc[:ano_fim]
    x = ben[ben.fonte == "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"].pivot_table(
        index="ano", columns="conta", values="valor"
    )
    anidro = c["anidro_cana"] / c["etanol_cana"]
    tep = anidro * TEP_M3["etanol_anidro"] + (1 - anidro) * TEP_M3["etanol_hidratado"]
    milho = (x["TOTAL TRANSFORMAÇÃO"] / tep - c["etanol_cana"]).clip(lower=0.0).loc[c.index]
    return pd.DataFrame(
        {
            "atr": c["atr"],
            "etanol_cana": c["etanol_cana"],
            "etanol_milho": milho.where(c.index >= INICIO_ETANOL_MILHO, 0.0),
            "exportacao_liquida": -(x["EXPORTAÇÃO"] + x["IMPORTAÇÃO"]) / tep,
        }
    ).loc[c.index]


def indice_oferta_etanol(oferta: pd.DataFrame, ano_base: int) -> pd.Series:
    """Oferta interna de etanol ao preço do ano base (ano base = 1), a `S_ref` da ETN-1: o ATR da
    safra com a divisão entre açúcar e etanol do ano base, mais o milho, menos a exportação líquida.
    A divisão realizada fica de fora: ela responde ao preço, e a elasticidade a representa."""
    por_atr = oferta["etanol_cana"] / oferta["atr"]
    cana = oferta["atr"] * por_atr[ano_base]
    s = cana + oferta["etanol_milho"] - oferta["exportacao_liquida"]
    return s / s[ano_base]


def razao_importacao(comercio: pd.DataFrame, brent: pd.Series, produto: str, ano: int) -> float:
    """`k` da IEM-14 no ano: preço implícito de importação da ANP sobre o Brent."""
    x = comercio[
        (comercio.produto_id == produto)
        & (comercio.operacao == "importacao")
        & (comercio.ano == ano)
        & (comercio.volume_m3 > 0)
    ]
    if len(x) != 1:
        raise ValueError(f"sem importação de {produto} em {ano}")
    return float(x["usd_por_bbl"].iloc[0]) / float(brent.loc[ano])


def cambio_real(cambio: pd.DataFrame, ipca: pd.DataFrame, ano_precos: int) -> pd.Series:
    """R$ de `ano_precos` por US$ corrente: com o Brent corrente, dá preços em R$ constantes."""
    return cambio.groupby("ano")["cambio"].mean() * deflator(ipca, ano_precos)


# --- oferta (etapa 3) ---------------------------------------------------------------------
# Nome na tabela da ANP (sem a UF e a nota de rodapé) -> refinaria do modelo.
REFINARIAS_ANP = {
    "riograndense": "riograndense",
    "lubnor": "lubnor",
    "manguinhos": "refit",
    "recap": "recap",
    "reduc": "reduc",
    "refap": "refap",
    "regap": "regap",
    "reman": "ream",
    "ream": "ream",
    "repar": "repar",
    "replan": "replan",
    "revap": "revap",
    "rlam": "refmat",
    "refmat": "refmat",
    "rpbc": "rpbc",
    "rpcc": "potiguar",
    "3r potiguar": "potiguar",
    "rnest": "rnest",
    "dax oil": "dax",
    "ssoil": "ssoil",
    # sem processamento separado na base, ou que não refinam petróleo
    "univen": "univen",
    "fasf": "fasf",
    "six": "six",
    "parana xisto": "six",
}


def ler_capacidade_refino(caminho: Path) -> pd.DataFrame:
    """Capacidade nominal por refinaria (ano, refinaria, mil b/d), da tabela "Evolução da
    capacidade de refino" do Anuário da ANP. Confere a soma com o total da tabela."""
    x = pd.read_excel(caminho, header=None)
    anos = {c: int(x.iloc[3, c]) for c in range(1, x.shape[1]) if pd.notna(x.iloc[3, c])}
    linhas, totais = [], None
    for _, r in x.iloc[4:].iterrows():
        nome = _sem_acento(str(r[0])).strip().lower() if pd.notna(r[0]) else ""
        if nome.startswith("total") and totais is None:
            totais = r
        elif nome.startswith("total"):  # total em barris por dia-calendário: fim das refinarias
            break
        elif nome:
            chave = nome.split("(")[0].strip()
            if chave not in REFINARIAS_ANP:
                raise ValueError(f"{caminho.name}: refinaria desconhecida: {r[0]!r}")
            linhas += [(a, REFINARIAS_ANP[chave], float(r[c]) / 1e3) for c, a in anos.items()]
    d = pd.DataFrame(linhas, columns=["ano", "refinaria", "capacidade"])
    soma = d.groupby("ano").capacidade.sum()
    for c, a in anos.items():
        if abs(soma[a] - float(totais[c]) / 1e3) > 0.01 * soma[a]:
            raise ValueError(f"{caminho.name}: soma {soma[a]:.1f} difere do total em {a}")
    return d
