"""Eletricidade realizada para o teste retroativo (fase 5, etapa 3): EMM-BR.

Calibração do despacho num ano base do passado, com as mesmas definições de
scripts/calibrar_eletricidade.py, e séries realizadas do ONS por ano.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from nemsbr.emm.despacho import SUBSISTEMAS, TERMICAS, Despacho

FOLGA_INTERCAMBIO = 1.2  # ELE-5
FONTES = ["hidro", "eolica", "solar", *TERMICAS, "biomassa"]
# A solar entra numa base de 1 MWmédio no SIN, com o perfil por subsistema e mês do ano base. Em
# 2010 e 2012 ela não existia, e o perfil é o do primeiro ano cheio. Como nas refinarias novas, é
# dado de projeto e não previsão.
ANO_PERFIL_SOLAR = 2018


def ler(raiz: Path) -> tuple[pd.Series, pd.DataFrame, pd.DataFrame]:
    """Série mensal (índice: variavel, subsistema, ano, mes), capacidade e CVU."""
    d = raiz / "dados/base/ons"
    m = pd.read_parquet(d / "sin_mensal.parquet")
    m = m.set_index(["variavel", "subsistema", "ano", "mes"])["valor"].sort_index()
    return (
        m,
        pd.read_parquet(d / "capacidade_anual.parquet"),
        pd.read_parquet(d / "cvu_anual.parquet"),
    )


def anual(m: pd.Series) -> pd.DataFrame:
    """Média anual do SIN por fonte, MWmédios (média dos meses, como no modelo)."""
    fluxos = [*FONTES, "termica", "carga", "ena", "mlt"]
    x = m[m.index.get_level_values("variavel").isin(fluxos)]
    return (
        x.groupby(["variavel", "subsistema", "ano"])
        .mean()
        .groupby(["ano", "variavel"])
        .sum()
        .unstack()
    )


def armazenamento_final(m: pd.Series) -> pd.Series:
    """Energia armazenada no SIN em 31/12, MWmês."""
    return m["ear_final"].xs(12, level="mes").groupby("ano").sum()


def cmo(m: pd.Series, deflator: pd.Series) -> pd.Series:
    """CMO médio do ano ponderado pela carga dos subsistemas, em reais do ano do deflator."""
    peso = m["carga"].groupby(["subsistema", "ano"]).mean()
    c = m["cmo"].groupby(["subsistema", "ano"]).mean()
    return (c * peso).groupby("ano").sum() / peso.groupby("ano").sum() * deflator


def capacidade_sin(capacidade: pd.DataFrame) -> pd.DataFrame:
    return capacidade.pivot_table(
        index="ano", columns="fonte", values="mw", aggfunc="sum", fill_value=0.0
    )


def _perfil_solar(m: pd.Series, ano: int) -> pd.Series:
    x = m["solar"].xs(max(ano, ANO_PERFIL_SOLAR), level="ano")
    return x / x.groupby("subsistema").mean().sum()


def _armazenamento(m: pd.Series, s: str, ano: int) -> list[float]:
    """Energia armazenada no primeiro e no último dia do ano e o máximo, MWmês. Em 2015 o Sul ficou
    acima do máximo cadastrado; o limite acompanha."""
    e0, e1 = float(m["ear_inicial", s, ano, 1]), float(m["ear_final", s, ano, 12])
    return [round(x, 3) for x in (e0, e1, max(e0, e1, float(m["ear_max", s, ano].max())))]


def subsistemas(m: pd.Series, capacidade: pd.DataFrame, ano: int, anos: list[int]) -> dict:
    """Bloco `subsistemas` da calibração no ano base, com a afluência e o armazenamento realizados
    em `anos`."""

    def meses(var: str, s: str, a: int = ano) -> list[float]:
        return [round(float(x), 3) for x in m[var, s, a]]

    cap = capacidade[capacidade.ano == ano].set_index(["subsistema", "fonte"]).mw
    solar = _perfil_solar(m, ano)
    out = {}
    for s in SUBSISTEMAS:
        limite = float(FOLGA_INTERCAMBIO * m["intercambio", s, ano].abs().max())
        out[s] = {
            "carga": meses("carga", s),
            "geracao": {
                **{f: meses(f, s) for f in ("hidro", "termica", "eolica")},
                "solar": [round(float(x), 6) for x in solar[s]],
            },
            "ena": meses("ena", s),
            "mlt": meses("mlt", s),
            "armazenamento_max": round(float(m["ear_max", s, ano].max()), 3),
            "armazenamento_inicial": round(float(m["ear_inicial", s, ano, 1]), 3),
            "armazenamento_final": round(float(m["ear_final", s, ano, 12]), 3),
            "capacidade": {f: round(float(cap.get((s, f), 0.0)), 3) for f in FONTES},
            "geracao_termica": {g: meses(g, s) for g in [*TERMICAS, "biomassa"]},
            "limite_intercambio_com_se": None if s == "SE" else round(limite, 3),
            "ena_realizada": {a: meses("ena", s, a) for a in anos},
            "armazenamento_realizado": {a: _armazenamento(m, s, a) for a in anos},
        }
    return out


def calibrar(
    m: pd.Series,
    capacidade: pd.DataFrame,
    cvu: pd.DataFrame,
    deflator: pd.Series,
    projecao: dict,
    ano: int,
    anos: list[int],
) -> dict:
    """Calibração do EMM-BR em `ano`; da projeção vêm só o déficit e a disponibilidade."""
    custo = cvu[cvu.ano == ano].set_index("grupo").cvu * deflator[ano]
    return {
        "ano_base": ano,
        "unidades": projecao["unidades"],
        "subsistemas": subsistemas(m, capacidade, ano, anos),
        "custo_variavel": {**{g: round(float(custo[g]), 3) for g in TERMICAS}, "biomassa": 0.0},
        "custo_deficit": projecao["custo_deficit"],
        "disponibilidade": projecao["disponibilidade"],
        "capacidade_inflexivel_max": 0.0,
    }


def indices_capacidade(
    m: pd.Series, capacidade: pd.DataFrame, ano_base: int, anos: list[int], renovaveis: str
) -> pd.DataFrame:
    """`eletricidade_indice_capacidade` por fonte (ano base = 1). Eólica, solar e biomassa têm duas
    variantes: `capacidade` (o que o modelo faz: a geração do ano base cresce com a potência) e
    `geracao` (a geração observada). Na solar a base é 1 MWmédio, e o índice é a geração."""
    cap, ger = capacidade_sin(capacidade).loc[anos], anual(m).loc[anos]
    t = cap.reindex(columns=FONTES, fill_value=0.0)
    t = t / t.loc[ano_base].where(t.loc[ano_base] > 0)
    fator = anual(m).solar[ANO_PERFIL_SOLAR] / capacidade_sin(capacidade).solar[ANO_PERFIL_SOLAR]
    t["solar"] = cap.get("solar", 0.0) * fator
    if renovaveis == "geracao":
        t["solar"] = ger.solar
        for f in ("eolica", "biomassa"):
            t[f] = ger[f] / ger.loc[ano_base, f]
    elif renovaveis != "capacidade":
        raise ValueError(f"variante desconhecida: {renovaveis}")
    return t


def agua_nao_usada(m: pd.Series) -> pd.DataFrame:
    """Parcela da ENA bruta que não virou geração nem armazenamento, por subsistema (colunas) e
    ano: vertimento, perdas e água abaixo do mínimo das usinas a fio d'água."""

    def media(var: str) -> pd.DataFrame:
        return m[var].groupby(["ano", "subsistema"]).mean().unstack()

    ganho = (m["ear_final"].xs(12, level="mes") - m["ear_inicial"].xs(1, level="mes")).unstack(
        "subsistema"
    ) / 12
    return 1 - (media("hidro") + ganho) / media("ena")


class _Estado:
    """O que o despacho lê do barramento, num dicionário (variavel, setor, ano)."""

    def __init__(self, valores: dict):
        self.v, self.ano = valores, 0

    def tem(self, var: str, regiao: str, setor: str = "total", ano: int | None = None) -> bool:
        return (var, regiao, setor, self.ano if ano is None else ano) in self.v

    def valor(self, var: str, regiao: str, setor: str = "total", ano: int | None = None) -> float:
        return self.v[var, regiao, setor, self.ano if ano is None else ano]


def simular(
    calibracao: dict,
    indices: pd.DataFrame,
    carga: pd.Series,
    combustivel: pd.Series,
    entradas: dict,
) -> pd.DataFrame:
    """Roda o EMM-BR ano a ano fora do integrador, com a calibração em memória. Devolve a geração do
    SIN por fonte (MWmédios; linhas: anos)."""
    contrato = SimpleNamespace(parametros={}, le=("eletricidade_indice_combustivel",))
    d = Despacho(contrato, Path("."), {"hidrologia": "realizada", **entradas})
    d.configurar(calibracao)
    v = {}
    for a in indices.index:
        v["eletricidade_indice_carga", "BR", "total", a] = float(carga[a])
        for f in indices:
            v["eletricidade_indice_capacidade", "BR", f, a] = float(indices.loc[a, f])
        for g in ("gas", "oleo"):
            v["eletricidade_indice_combustivel", "BR", g, a] = float(combustivel[a])
    e, out = _Estado(v), {}
    for a in indices.index:
        e.ano = a
        r = d.rodar(e, a)
        v.update({(x.variavel, x.regiao, x.setor, a): x.valor for x in r.itertuples()})
        g = r[(r.regiao == "BR") & (r.variavel == "eletricidade_geracao")]
        out[a] = g.set_index("setor").valor
    return pd.DataFrame(out).T
