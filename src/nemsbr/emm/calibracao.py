"""Parâmetros do despacho tirados do histórico do ONS (dados/base/ons/sin_mensal.parquet).

Usados na projeção (scripts/calibrar_eletricidade.py) e no teste retroativo
(`nemsbr.retro.eletricidade`), sempre só com os anos até o ano base. `m` é a série mensal com
índice (variavel, subsistema, ano, mes).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

JANELA = 5  # anos até o ano base, para a água não usada (ELE-8) e o piso térmico (ELE-4)
INICIO_AFLUENCIA = 2013  # começo da média que dá a afluência padrão (ELE-9)
DESPACHAVEIS = ["gas", "carvao", "oleo"]
REAIS_DE = 2025
FIXAS = ("carga", "eolica", "solar", "nuclear", "biomassa")  # medidas no ano em curso
INICIO_MOTIVO = 2013
JANELA_PISO = 3  # anos da geração fora do mérito (ELE-4)
DEGRAUS = 4  # do custo do gás em cada subsistema (ELE-11)
# ELE-10: com 20, o CMO saltava 21% de uma faixa para a outra; com 100, 5%
FAIXAS_AGUA = 100
SOMA_CMO = 10.0  # R$/MWh somados ao CMO antes do log, porque há meses com zero


def ler_mensal(raiz: Path) -> pd.Series:
    m = pd.read_parquet(raiz / "dados/base/ons/sin_mensal.parquet")
    return m.set_index(["variavel", "subsistema", "ano", "mes"])["valor"].sort_index()


def _media(m: pd.Series, var: str) -> pd.DataFrame:
    return m[var].groupby(["ano", "subsistema"]).mean().unstack()


def agua_nao_usada(m: pd.Series) -> pd.DataFrame:
    """Parcela da ENA bruta que não virou geração nem armazenamento, por subsistema (colunas) e
    ano: vertimento, perdas e água abaixo do mínimo das usinas a fio d'água."""
    ganho = m["ear_final"].xs(12, level="mes") - m["ear_inicial"].xs(1, level="mes")
    return 1 - (_media(m, "hidro") + ganho.unstack("subsistema") / 12) / _media(m, "ena")


def aproveitamento(perda: pd.DataFrame, ano: int) -> dict[str, float]:
    """1 − mediana da água não usada nos `JANELA` anos terminados em `ano`."""
    x = perda.loc[ano - JANELA + 1 : ano]
    if len(x) < JANELA:
        raise ValueError(f"faltam anos na janela até {ano}: {list(x.index)}")
    return {s: round(float(v), 6) for s, v in (1 - x.median().clip(lower=0)).items()}


def piso_minimo(m: pd.Series, subsistema: str, ano: int) -> dict[str, list[float]]:
    """Menor geração de cada grupo despachável em cada mês do ano, na mesma janela."""
    return {
        g: [
            round(float(x), 3)
            for x in m[g, subsistema].loc[ano - JANELA + 1 : ano].groupby("mes").min()
        ]
        for g in DESPACHAVEIS
    }


def afluencia_relativa(m: pd.Series, ano: int) -> dict[str, float]:
    """ENA média sobre a MLT, por subsistema, de `INICIO_AFLUENCIA` a `ano`."""
    r = (_media(m, "ena") / _media(m, "mlt")).loc[INICIO_AFLUENCIA:ano]
    return {s: round(float(v), 6) for s, v in r.mean().items()}


def ler_termicas(raiz: Path) -> dict:
    """Geração por motivo, usinas a gás e a carvão e deflator (scripts/montar_base_termicas.py)."""
    from nemsbr.retro.historico import deflator

    d = raiz / "dados/base"
    t = pd.read_parquet(d / "ons/termica_motivo_mensal.parquet")
    t = t.set_index(["grupo", "subsistema", "ano", "mes"]).sort_index()
    return {
        "motivo": t.fora,
        "geracao": t.geracao,
        "usinas": pd.read_parquet(d / "ons/usinas_termicas_anual.parquet"),
        "deflator": deflator(pd.read_parquet(d / "ibge/ipca_mensal.parquet"), REAIS_DE),
    }


def piso_fora_do_merito(
    motivo: pd.Series, subsistema: str, ano: int
) -> dict[str, list[float]] | None:
    """ELE-4: geração média de cada mês fora da ordem de mérito nos `JANELA_PISO` anos até `ano`.
    A série começa em 2013; antes dela, None."""
    if ano < INICIO_MOTIVO:
        return None
    out = {}
    for g in DESPACHAVEIS:
        if subsistema in motivo[g].index.get_level_values("subsistema"):
            x = motivo[g, subsistema].loc[ano - JANELA_PISO + 1 : ano].groupby("mes").mean()
        else:
            x = pd.Series(dtype=float)
        out[g] = [round(float(x.get(k, 0.0)), 3) for k in range(1, 13)]
    return out


def degraus_gas(
    usinas: pd.DataFrame, subsistema: str, ano: int, deflator: float
) -> list[list[float]]:
    """ELE-11: usinas a gás do subsistema em até `DEGRAUS` partes de potência parecida, da mais
    barata à mais cara: [parcela da potência, custo variável em reais do deflator]."""
    u = usinas[usinas.grupo == "gas"]
    u = u[(u.subsistema == subsistema) & (u.ano == ano)].sort_values("cvu")
    if u.empty:
        return []
    parcela = u.mw / u.mw.sum()
    k = ((parcela.cumsum() - parcela / 2) * DEGRAUS).astype(int).clip(upper=DEGRAUS - 1)
    return [
        [
            round(float(x.mw.sum() / u.mw.sum()), 6),
            round(float((x.cvu * x.mw).sum() / x.mw.sum() * deflator), 3),
        ]
        for _, x in u.groupby(k)
    ]


def valor_agua(m: pd.Series, deflator: pd.Series, ano: int) -> list[list[float]]:
    """ELE-10: valor da água que fica no reservatório, por faixa do armazenamento máximo:
    [largura da faixa, R$/MWh]. Sai da regressão do log do CMO mensal do SIN no armazenamento do fim
    do mês, com todos os meses até `ano`."""
    nivel = (
        m["ear_final"].groupby(["ano", "mes"]).sum() / m["ear_max"].groupby(["ano", "mes"]).sum()
    )
    carga = m["carga"]
    cmo = (m["cmo"] * carga).groupby(["ano", "mes"]).sum() / carga.groupby(["ano", "mes"]).sum()
    d = pd.DataFrame({"x": nivel, "c": cmo}).loc[:ano]
    d["c"] *= d.index.get_level_values("ano").map(deflator)
    b, a = np.polyfit(d.x, np.log(d.c + SOMA_CMO), 1)
    meio = (np.arange(FAIXAS_AGUA) + 0.5) / FAIXAS_AGUA
    v = np.clip(np.exp(a + b * meio) - SOMA_CMO, 0.0, None)
    return [[1 / FAIXAS_AGUA, round(float(x), 3)] for x in v]


def ano_corrente(
    m: pd.Series, corrente: pd.DataFrame, geracao: pd.Series, ano: int
) -> dict[str, dict]:
    """Ano já observado: afluência de cada mês que virou geração ou armazenamento, o nível no
    fim, a carga e a geração que o modelo não decide (eólica, solar, nuclear e biomassa), por
    subsistema. A biomassa é o que sobra da térmica total."""
    t = corrente[corrente.ano == ano].pivot(index=["subsistema", "mes"], columns="variavel")[
        "valor"
    ]
    out = {}
    for s, x in t.groupby(level="subsistema"):
        x = x.droplevel("subsistema")
        g = geracao[geracao.index.get_level_values("subsistema") == s].xs(ano, level="ano")
        g = g.groupby(["mes", "grupo"]).sum().unstack(fill_value=0.0).reindex(x.index).fillna(0.0)
        x["nuclear"] = g.get("nuclear", 0.0)
        x["biomassa"] = (x.termica - g.sum(axis=1)).clip(lower=0.0)
        ganho = (x.ear_final.iloc[-1] - m["ear_final", s, ano - 1, 12]) / len(x)
        usa = float((x.hidro.mean() + ganho) / x.ena.mean())
        out[s] = {
            "ena": {ano: [round(float(v) * usa, 3) for v in x.ena]},
            "armazenamento": {ano: round(float(x.ear_final.iloc[-1]), 3)},
            **{f: {ano: [round(float(v), 3) for v in x[f]]} for f in FIXAS},
        }
    return out


def corrigir(
    subsistemas: dict, m: pd.Series, ano: int, termicas: dict, ano_piso: int | None = None
) -> list[list[float]]:
    """Põe em cada subsistema `aproveitamento_ena`, `piso_termico` e `degraus_gas`; devolve o valor
    da água. `ano_piso`: último ano da geração fora do mérito, se houver dado depois do ano base."""
    usa = aproveitamento(agua_nao_usada(m), ano)
    for s, c in subsistemas.items():
        c["aproveitamento_ena"] = usa[s]
        piso = piso_fora_do_merito(termicas["motivo"], s, ano_piso or ano)
        c["piso_termico"] = piso or piso_minimo(m, s, ano)
        c["degraus_gas"] = degraus_gas(termicas["usinas"], s, ano, float(termicas["deflator"][ano]))
    return valor_agua(m, termicas["deflator"], ano)
