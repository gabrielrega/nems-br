"""Oferta realizada para o teste retroativo (fase 5, etapa 3): refino.

Capacidade, carga, consumo aparente, comércio e preços dos derivados por ano, na mesma definição da
calibração do LFMM-BR (`nemsbr.lfmm.calibracao`).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from nemsbr.iem.calibracao import PRODUTOS_REFINO
from nemsbr.lfmm import calibracao as cr
from nemsbr.tdm.constantes import BBL_POR_M3

# Até 2018 a ANP separa a exportação para navios e aeronaves estrangeiros; desde 2019 ela está nos
# próprios derivados. Somá-la ao derivado principal deixa a série com uma definição só.
CONSUMO_DE_BORDO = {
    "combustiveis_para_aeronaves": "querosene_de_aviacao",
    "combustiveis_para_navios": "oleo_combustivel",
}
# Carga máxima da Rnest pela licença ambiental, mil b/d (notas da tabela de capacidade do Anuário da
# ANP: 70 na partida; 100 desde a renovação da licença, em 2016).
LICENCA_RNEST = {2014: 70.0, 2015: 70.0}
LICENCA_RNEST_DEPOIS = 100.008


def ler_dados(raiz: Path) -> cr.DadosRefino:
    def ler(nome: str) -> pd.DataFrame:
        return pd.read_parquet(raiz / "dados/base" / nome)

    return cr.DadosRefino(
        processamento=ler("anp/refino_processamento_mensal.parquet"),
        producao=ler("anp/refino_producao_mensal.parquet"),
        outros=ler("anp/producao_outros_mensal.parquet"),
        comercio=somar_consumo_de_bordo(ler("anp/comercio_exterior_anual.parquet")),
        producao_nacional=ler("anp/ep_nacional_mensal.parquet"),
        ben=ler("ben/ben_consolidado.parquet"),
    )


def somar_consumo_de_bordo(comercio: pd.DataFrame) -> pd.DataFrame:
    c = comercio.assign(produto_id=comercio.produto_id.replace(CONSUMO_DE_BORDO))
    c = c.groupby(["ano", "produto_id", "operacao"], as_index=False)[
        ["volume_m3", "valor_usd", "mil_bbl_dia"]
    ].sum()
    c["usd_por_bbl"] = c.valor_usd / (c.volume_m3 * BBL_POR_M3).where(c.volume_m3 > 0)
    return c


def refinarias_modelo(raiz: Path) -> list[str]:
    """As refinarias que o LFMM-BR otimiza (as formuladoras de 2025 ficam com produção fixa)."""
    cal = yaml.safe_load((raiz / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    return list(cal["refinarias"])


def formuladoras(raiz: Path) -> list[str]:
    cal = yaml.safe_load((raiz / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    return list(cal["formuladoras"])


def carga_realizada(d: cr.DadosRefino, refinarias: list[str], anos: list[int]) -> pd.DataFrame:
    """Carga por refinaria, mil b/d (linhas: anos)."""
    t = pd.DataFrame({a: cr.cargas(d, a)["carga"] * BBL_POR_M3 / cr.dias(a) for a in anos}).T
    return t.reindex(columns=refinarias).fillna(0.0)


def capacidade_efetiva(
    capacidade: pd.DataFrame, d: cr.DadosRefino, anos: list[int]
) -> pd.DataFrame:
    """Capacidade por refinaria, mil b/d (linhas: anos): a nominal da ANP, a Rnest limitada pela
    licença e, no ano de entrada, proporcional aos meses com carga."""
    t = capacidade.pivot(index="ano", columns="refinaria", values="capacidade").fillna(0.0)
    p = d.processamento.groupby(["refinaria", "ano", "mes"]).m3.sum()
    meses = p[p > 0].groupby(["refinaria", "ano"]).size().unstack(0).fillna(0)
    for a in t.index[t["rnest"] > 0]:
        t.loc[a, "rnest"] = min(t.loc[a, "rnest"], LICENCA_RNEST.get(a, LICENCA_RNEST_DEPOIS))
    for r in t.columns:
        entrada = t.index[t[r] > 0].min()
        if entrada > t.index.min() and r in meses:
            t.loc[entrada, r] *= meses[r].get(entrada, 0) / 12
    return t.loc[anos]


def consumo_aparente(d: cr.DadosRefino, anos: list[int]) -> pd.DataFrame:
    """Produção (refinarias e outros) mais importação menos exportação, mil m³ (linhas: anos)."""
    out = {}
    for a in anos:
        m3 = cr.dias(a) / BBL_POR_M3
        y, (o, _), f = cr.producoes(d, a).sum(), cr.outros_produtores(d, a), cr.fluxos(d, a)
        out[a] = {
            p: float(
                y.get(p, 0.0)
                + o[p]
                + (f.get((p, "importacao"), 0.0) - f.get((p, "exportacao"), 0.0)) * m3
            )
            for p in PRODUTOS_REFINO
        }
    return pd.DataFrame(out).T


# Refinarias que entraram depois do ano base: ano dos rendimentos. Na Rnest, o primeiro ano cheio
# com o balanço completo (em 2015, na partida, os derivados somam 0,89 da carga). Na Ssoil, o da
# projeção (antes ela formulava mais do que refinava).
ANO_RENDIMENTO_ENTRANTES = {"rnest": 2016, "ssoil": 2025}
# Abaixo desta soma de rendimentos, parte da produção não está na ANP (Potiguar até 2013: 0,41 em
# 2010). O valor dos derivados fica menor que o do petróleo e o problema fecharia a refinaria; ela
# passa a operar sempre no limite, com os rendimentos registrados.
SOMA_RENDIMENTOS_INCOMPLETA = 0.85
VOLUME_MINIMO = 1.0  # mil b/d; abaixo disso o preço médio do fluxo não é representativo


def calibrar(
    d: cr.DadosRefino,
    ano: int,
    capacidade: pd.DataFrame,
    refinarias: list[str],
    formulam: list[str],
    gasolina_a: float,
    diesel_a: float,
) -> dict:
    """Calibração do LFMM-BR no ano base do teste, com as refinarias da projeção. A utilização do
    ano base é a observada, sem o teto (para o ano base fechar)."""
    carga = cr.cargas(d, ano)["carga"]
    cap = capacidade.loc[ano]
    com_carga = [r for r in refinarias + formulam if carga.get(r, 0.0) > 0]
    formulam = [r for r in formulam if r in com_carga]
    cal, _, _ = cr.calibrar_ano(d, ano, cap[com_carga], gasolina_a, diesel_a, formulam)
    for v in cal["refinarias"].values():
        v["utilizacao"] = round(v["carga"] / v["capacidade"], 6)
        if sum(v["rendimentos"].values()) < SOMA_RENDIMENTOS_INCOMPLETA:
            v["sempre_opera"] = True
    media = sum(v["carga"] for v in cal["refinarias"].values()) / sum(
        v["capacidade"] for v in cal["refinarias"].values()
    )
    for r in refinarias:
        if r in cal["refinarias"]:
            continue
        a = ANO_RENDIMENTO_ENTRANTES[r]
        x, y = cr.cargas(d, a).loc[r], cr.producoes(d, a).loc[r]
        cal["refinarias"][r] = {
            "capacidade": 0.0,
            "carga": 0.0,
            "utilizacao": round(media, 6),
            "fracao_petroleo_na_carga": round(float(x["petroleo"] / x["carga"]), 6),
            "rendimentos": {p: round(float(y.get(p, 0.0) / x["carga"]), 6) for p in cr.PRODUTOS},
            "ano_dos_rendimentos": a,
        }
    # O GLP das plantas de gás segue o índice do espelho (gas_upgn, ano base = 1).
    cal["absorcao_upgn"] = 1.0
    return cal


def razoes_iem(comercio: pd.DataFrame, brent: pd.Series, ano: int) -> dict[str, float]:
    """Preço sobre o Brent por fluxo (IEM-14), no ano base. Fluxo pequeno no ano base usa a média
    ponderada pelo volume até ele; sem comércio nenhum, a razão do sentido oposto."""
    c = comercio[(comercio.ano <= ano) & (comercio.volume_m3 > 0)].copy()
    c["barris_brent"] = c.volume_m3 * BBL_POR_M3 * c.ano.map(brent)
    k: dict[str, float] = {}
    for p in ["petroleo", *PRODUTOS_REFINO]:
        achados = {}
        for op in ("importacao", "exportacao"):
            x = c[(c.produto_id == p) & (c.operacao == op)]
            base = x[(x.ano == ano) & (x.mil_bbl_dia >= VOLUME_MINIMO)]
            x = base if len(base) else x
            if len(x):
                achados[op] = float(x.valor_usd.sum() / x.barris_brent.sum())
        if not achados:
            raise ValueError(f"sem comércio de {p} até {ano}")
        for op in ("importacao", "exportacao"):
            k[f"{p}_{op}"] = achados.get(op, next(iter(achados.values())))
    return k


def realizado(
    d: cr.DadosRefino, refinarias: list[str], anos: list[int]
) -> dict[tuple[str, str], pd.Series]:
    """O que a ANP mediu, com os nomes de variável e setor do modelo."""
    out: dict[tuple[str, str], pd.Series] = {}
    carga = carga_realizada(d, refinarias, anos)
    for r in refinarias:
        out["refino_carga", r] = carga[r]
    out["refino_carga", "total"] = carga.sum(axis=1)
    mat = pd.DataFrame(
        {
            a: cr.cargas(d, a).reindex(refinarias).fillna(0.0).sum() * BBL_POR_M3 / cr.dias(a)
            for a in anos
        }
    ).T
    for m in ("petroleo_nacional", "petroleo_importado"):
        out["refino_carga", m] = mat[m]
    prod = pd.DataFrame(
        {
            a: cr.producoes(d, a).sum().add(pd.Series(cr.outros_produtores(d, a)[0]), fill_value=0)
            for a in anos
        }
    ).T.fillna(0.0)
    dem = consumo_aparente(d, anos)
    c = d.comercio.set_index(["produto_id", "operacao", "ano"])["mil_bbl_dia"]
    for p in PRODUTOS_REFINO:
        out["refino_producao", p] = prod[p]
        out["derivados_demanda", p] = dem[p]
    for p in ["petroleo", *PRODUTOS_REFINO]:
        for op in ("importacao", "exportacao"):
            out["comercio_volume", f"{p}_{op}"] = pd.Series(
                {a: float(c.get((p, op, a), 0.0)) for a in anos}
            )
    return out


def comparar(estado: pd.DataFrame, obs: dict[tuple[str, str], pd.Series]) -> pd.DataFrame:
    """Modelo e realizado lado a lado. Colunas: variavel, setor, ano, modelo, observado. O comércio
    ganha o saldo de cada derivado (importação menos exportação) em `comercio_liquido`."""
    e = estado[estado.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"]
    linhas = [
        (v, s, a, float(e[v, s, a]), float(x)) for (v, s), o in obs.items() for a, x in o.items()
    ]
    df = pd.DataFrame(linhas, columns=["variavel", "setor", "ano", "modelo", "observado"])
    c = df[df.variavel == "comercio_volume"].copy()
    c["sinal"] = c.setor.str.endswith("_importacao").map({True: 1.0, False: -1.0})
    c["setor"] = c.setor.str.replace(r"_(importacao|exportacao)$", "", regex=True)
    c["modelo"], c["observado"] = c.modelo * c.sinal, c.observado * c.sinal
    c = c.groupby(["setor", "ano"], as_index=False)[["modelo", "observado"]].sum()
    return pd.concat([df, c.assign(variavel="comercio_liquido")], ignore_index=True)


def erros(df: pd.DataFrame, ano_base: int) -> pd.DataFrame:
    """Por série, depois do ano base: erro absoluto médio na unidade da série (`mae`) e em % da
    média do realizado (`pct`), viés, erro no último ano e os mesmos do passeio aleatório (o valor
    realizado no ano base mantido). Índice: (variavel, setor)."""
    out = {}
    for k, g in df.groupby(["variavel", "setor"], sort=False):
        g = g.set_index("ano").sort_index()
        x = g.loc[ano_base + 1 :]
        e, rw = x.modelo - x.observado, g.observado[ano_base] - x.observado
        media = x.observado.abs().mean()
        out[k] = {
            "observado_base": g.observado[ano_base],
            "observado_ultimo": x.observado.iloc[-1],
            "modelo_ultimo": x.modelo.iloc[-1],
            "mae": e.abs().mean(),
            "vies": e.mean(),
            "mae_rw": rw.abs().mean(),
            "pct": 100 * e.abs().mean() / media if media else float("nan"),
            "pct_rw": 100 * rw.abs().mean() / media if media else float("nan"),
        }
    return pd.DataFrame(out).T
