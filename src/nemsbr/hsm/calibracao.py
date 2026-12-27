"""Contas comuns à calibração do E&P na projeção e no teste retroativo."""

from __future__ import annotations

import pandas as pd

from nemsbr.hsm.ep import CLASSES
from nemsbr.lfmm.calibracao import dias
from nemsbr.tdm.constantes import BBL_POR_M3


def estender(classes: pd.DataFrame, ano_base: int, ultimo: int, fim: int) -> pd.DataFrame:
    """Depois do último ano do PDE: a reserva segue a taxa de declínio dos cinco anos finais; as
    classes novas crescem pelo incremento médio anual desses anos, sem passar do dobro do nível do
    último ano. Linhas: anos, de `ano_base` a `fim`."""
    out = {}
    anos = range(ultimo + 1, fim + 1)
    for c in classes.columns:
        s = classes[c]
        if c == "reserva":
            taxa = (s.loc[ultimo] / s.loc[ultimo - 5]) ** (1 / 5)
            ext = {a: s.loc[ultimo] * taxa ** (a - ultimo) for a in anos}
        else:
            inc = (s.loc[ultimo] - s.loc[ultimo - 5]) / 5
            ext = {a: min(s.loc[ultimo] + inc * (a - ultimo), 2 * s.loc[ultimo]) for a in anos}
        out[c] = pd.concat([s.loc[ano_base:ultimo], pd.Series(ext)])
    return pd.DataFrame(out)


def realizado(ep: pd.DataFrame, anos: list[int]) -> pd.DataFrame:
    """Produção medida pela ANP: petróleo em mil b/d e gás disponível em milhões de m³/d."""
    t = ep.pivot_table(index="ano", columns="variavel", values="valor", aggfunc="sum").loc[anos]
    d = pd.Series({a: dias(a) for a in anos})
    return pd.DataFrame(
        {
            "petroleo": t.petroleo_m3 / 1e3 * BBL_POR_M3 / d,
            "gas": t.gas_disponivel_mil_m3 / 1e3 / d,
        }
    )


def destino_realizado(ep: pd.DataFrame, anos: list[int]) -> pd.DataFrame:
    """Destino do gás produzido segundo a ANP, em milhões de m³/d. A reinjeção é a que fecha a
    produção: a série própria da ANP difere dela em até 1%."""
    t = ep.pivot_table(index="ano", columns="variavel", values="valor", aggfunc="sum").loc[anos]
    t = t.div([1e3 * dias(a) for a in anos], axis=0)
    g = pd.DataFrame(
        {
            "bruta": t.gas_producao_mil_m3,
            "consumo_proprio": t.gas_consumo_proprio_mil_m3,
            "queima": t.gas_queima_perda_mil_m3,
            "disponivel": t.gas_disponivel_mil_m3,
        }
    )
    g["reinjetado"] = g.bruta - g.consumo_proprio - g.queima - g.disponivel
    return g


def edicao(producao: pd.DataFrame, ano: int) -> dict[str, pd.DataFrame]:
    """Uma edição do PDE por classe: petróleo em mil b/d e gás líquido em milhões de m³/d. O gás
    líquido por classe é o total líquido repartido como o gás bruto, que é o que as edições antigas
    publicam por classe; as que não têm o bruto trazem o próprio líquido por classe."""
    p = producao[producao.edicao == ano]
    t = {k: g.pivot(index="ano", columns="classe", values="valor") for k, g in p.groupby("produto")}
    bruto = t.get("gas_bruto", t["gas_liquido"]).reindex(columns=CLASSES).fillna(0.0)
    return {
        "petroleo": t["petroleo"].reindex(columns=CLASSES).fillna(0.0) * 1e3,
        "gas": bruto.div(bruto.sum(axis=1), axis=0).mul(t["gas_liquido"].total, axis=0),
    }
