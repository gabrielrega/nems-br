"""Produção de petróleo e gás pelas reservas da ANP (fase 5), contra as regras simples e o PDE.

Origem móvel: partidas de 2010 a 2024, até dez anos à frente, com os dados até 2025. Cada regra só
usa o que se sabia na partida. Grava docs/estimacao/petroleo_reservas.md.

    python scripts/avaliar_reservas.py
"""

from __future__ import annotations

import sys
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_ep import REPETIDA  # noqa: E402
from avaliar_ep import dados as dados_pde  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.hsm import calibracao as ce  # noqa: E402
from nemsbr.hsm.reservas import (  # noqa: E402
    DIAS,
    adicoes,
    pelas_reservas,
    tendencia_e_reservas,
)
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

FIM = 2025
PARTIDAS = range(2010, FIM)
MAXIMO = 10
HORIZONTES = (1, 3, 5, 8, 10)
JANELA = 10  # anos da tendência
TRECHO = 4  # anos que a previsão das empresas cobre depois do ano base
PA = "passeio aleatório (produção parada)"
ADOTADA = f"tendência por {TRECHO} anos, depois reservas"
Regra = Callable[[int, int], np.ndarray]


def series() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Produção (petróleo em mil b/d, gás em milhões de m³/d) e reservas em milhões de barris."""
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    r = pd.read_parquet(RAIZ / "dados/base/anp/reservas_petroleo.parquet")
    r = r.pivot(index="ano", columns="medida", values="milhoes_barris")
    return ce.realizado(ep, list(range(2000, FIM + 1))), r


def previsao_empresas() -> pd.DataFrame:
    """Petróleo em mil b/d e gás, produção menos reinjeção, em milhões de m³/d."""
    p = pd.read_parquet(RAIZ / "dados/base/anp/previsao_empresas.parquet").groupby("ano")
    p = p[["petroleo_m3_dia", "gas_mil_m3_dia", "injecao_gas_mil_m3_dia"]].sum()
    return pd.DataFrame(
        {
            "petroleo": p.petroleo_m3_dia * BBL_POR_M3 / 1e3,
            "gas_sem_reinjecao": (p.gas_mil_m3_dia - p.injecao_gas_mil_m3_dia) / 1e3,
        }
    )


def _tendencia(y: pd.Series, b: int) -> float:
    return float(y[b] - y[b - JANELA]) / JANELA


def regras_petroleo(prod: pd.DataFrame, res: pd.DataFrame) -> dict[str, Regra]:
    """Crescimento do log da produção em cada um dos `h` anos seguintes à partida `b`."""
    y, q = np.log(prod.petroleo), prod.petroleo * DIAS
    d1, d3 = adicoes(res["1P"], q), adicoes(res["3P"], q)
    t1, t3 = q / res["1P"].shift(), q / res["3P"].shift()

    def ar1(b: int, h: int) -> np.ndarray:
        v = y.loc[:b].diff().dropna().to_numpy()
        k, c = np.polyfit(v[:-1], v[1:], 1)
        x, s, out = float(v[-1]), 0.0, []
        for _ in range(h):
            x = c + k * x
            s += x
            out.append(s)
        return np.array(out)

    def mista(b: int, h: int, d: float) -> np.ndarray:
        z = tendencia_e_reservas(q[b], _tendencia(y, b), res["3P"][b], d, h, TRECHO)
        return np.log(z / q[b])

    return {
        PA: lambda b, h: np.zeros(h),
        "AR(1) no crescimento": ar1,
        f"tendência de {JANELA} anos": lambda b, h: np.arange(1, h + 1) * _tendencia(y, b),
        "só reservas provadas (1P)": lambda b, h: np.log(
            pelas_reservas(res["1P"][b], t1[b], d1.loc[:b].mean(), h) / q[b]
        ),
        "só reservas totais (3P)": lambda b, h: np.log(
            pelas_reservas(res["3P"][b], t3[b], d3.loc[:b].mean(), h) / q[b]
        ),
        ADOTADA: lambda b, h: mista(b, h, d3.loc[:b].mean()),
        f"{ADOTADA}, sem adições": lambda b, h: mista(b, h, 0.0),
        f"tendência por {TRECHO} anos, depois parada": lambda b, h: (
            np.minimum(np.arange(1, h + 1), TRECHO) * _tendencia(y, b)
        ),
    }


def erros(y: pd.Series, regra: Regra, partidas) -> pd.DataFrame:
    linhas = []
    for b in partidas:
        prev = regra(b, min(MAXIMO, FIM - b))
        linhas += [(b, i, x - (y[b + i] - y[b])) for i, x in enumerate(prev, 1)]
    return pd.DataFrame(linhas, columns=["b", "h", "e"]).dropna()


def medir(y: pd.Series, regras: dict[str, Regra], partidas) -> pd.DataFrame:
    base = erros(y, regras[PA], partidas).set_index(["b", "h"]).e
    out = {}
    for nome, f in regras.items():
        e = erros(y, f, partidas).set_index(["b", "h"]).e
        r = {"mae": 100 * e.abs().mean(), "vies": 100 * e.mean()}
        for h in HORIZONTES:
            x = e[e.index.get_level_values("h") == h]
            r[f"rmse_{h}"] = 100 * np.sqrt((x**2).mean()) if len(x) else np.nan
            r[f"p_{h}"] = (
                dm(x.to_numpy(), base[x.index].to_numpy(), h)
                if nome != PA and len(x) > h
                else np.nan
            )
        out[nome] = r
    return pd.DataFrame(out).T.astype(float)


def tabela(t: pd.DataFrame) -> list[str]:
    cab = " | ".join(f"RMSE, {h} ano{'s' * (h > 1)}" for h in HORIZONTES)
    L = [f"| regra | erro médio | viés | {cab} |", "|---|---:|---:|" + "---:|" * len(HORIZONTES)]
    for nome, r in t.iterrows():
        c = []
        for h in HORIZONTES:
            p = r[f"p_{h}"]
            x = "–" if np.isnan(r[f"rmse_{h}"]) else _n(r[f"rmse_{h}"])
            c.append(x + ("" if np.isnan(p) else f" ({_n(p, 2)})"))
        L.append(f"| {nome} | {_n(r.mae)} | {_n(r.vies)} | {' | '.join(c)} |")
    return L


def regras_gas(prod: pd.DataFrame, petroleo: Regra) -> dict[str, Regra]:
    y = np.log(prod.gas)
    return {
        PA: lambda b, h: np.zeros(h),
        f"tendência de {JANELA} anos": lambda b, h: np.arange(1, h + 1) * _tendencia(y, b),
        "acompanha o petróleo previsto, γ = 0,5 (adotada)": lambda b, h: 0.5 * petroleo(b, h),
        "acompanha o petróleo previsto, γ = 1": petroleo,
    }


def resumo_adicoes(prod: pd.DataFrame, res: pd.DataFrame) -> dict[str, float]:
    """Entrada anual nas reservas totais, em milhões de barris: a média de 2001 a 2025 e os quartis
    das médias de dez anos."""
    d = adicoes(res["3P"], prod.petroleo * DIAS)
    m = d.rolling(10).mean().dropna()
    return {
        "tendencia": float(d.mean()),
        "alto": float(m.quantile(0.75)),
        "baixo": float(m.quantile(0.25)),
    }


def main() -> int:
    prod, res = series()
    y, yg = np.log(prod.petroleo), np.log(prod.gas)
    regras = regras_petroleo(prod, res)
    t = medir(y, regras, PARTIDAS)
    _, g = dados_pde()
    com_pde = {}
    for k in ("petroleo", "gas_liquido"):
        e = {s.index[0]: s for ed, s in g[k].items() if ed != REPETIDA and s.index[0] < FIM}
        com_pde[k] = (
            e,
            lambda b, h, e=e: np.array([e[b].get(b + i, np.nan) for i in range(1, h + 1)]),
        )
    ep, f = com_pde["petroleo"]
    tp = medir(y, {**regras, "PDE da época": f}, sorted(ep))
    gas = regras_gas(prod, regras[ADOTADA])
    tg = medir(yg, gas, PARTIDAS)
    eg, fg = com_pde["gas_liquido"]
    tgp = medir(yg, {**gas, "PDE da época": fg}, sorted(eg))
    d = resumo_adicoes(prod, res)
    q = prod.petroleo * DIAS
    d3 = adicoes(res["3P"], q)
    prev = previsao_empresas()
    crescimento = 100 * (np.exp(_tendencia(y, FIM)) - 1)

    L = [
        "# Petróleo e gás pelas reservas (gerado)",
        "",
        "Gerado por `scripts/avaliar_reservas.py`. Teste de origem móvel: partidas de 2010 a 2024, "
        "até dez anos à frente, com os dados até 2025. Erros em %, aproximados pelo logaritmo; "
        "entre parênteses, o p-valor do Diebold-Mariano contra o passeio aleatório. As previsões "
        "se sobrepõem e são poucas: os p-valores dizem pouco. O PDE só entra na comparação.",
        "",
        "## 1. Petróleo",
        "",
        *tabela(t),
        "",
        "### Contra o PDE da época",
        "",
        f"Só as {len(ep)} partidas que têm edição do PDE.",
        "",
        *tabela(tp),
        "",
        "Leitura:",
        "",
        f"- **As reservas sozinhas não preveem bem.** Erram {_n(t.mae['só reservas totais (3P)'])}"
        f"% com as totais e {_n(t.mae['só reservas provadas (1P)'])}% com as provadas, contra "
        f"{_n(t.mae[PA])}% da produção parada e {_n(t.mae[f'tendência de {JANELA} anos'])}% da "
        "tendência. A primeira previsão já erra, porque a razão entre produção e reserva muda "
        "de um ano para o outro.",
        f"- **Adotada: um trecho curto fora das reservas e, depois, as reservas totais.** Erra "
        f"{_n(t.mae[ADOTADA])}%, quase o mesmo que a tendência, e tem um limite físico que ela "
        f"não tem: mantida desde {FIM}, a tendência levaria a "
        f"{_n(prod.petroleo[FIM] * np.exp(25 * _tendencia(y, FIM)) / 1e3)} milhões de barris por "
        "dia em 2050.",
        f"- **Sem reservas novas, o erro sobe para {_n(t.mae[f'{ADOTADA}, sem adições'])}%.** O "
        "que decide a projeção longa é quanto entra nas reservas por ano.",
        f"- **O teste não é o da projeção.** No trecho curto, o teste usa a tendência de {JANELA} "
        "anos; a projeção usa a previsão que as empresas entregam à ANP, que não tem edições "
        "antigas públicas. Não dá para saber quanto ela costuma errar.",
        "- As reservas são as publicadas em cada ano. A regra foi escolhida conhecendo os anos do "
        "teste, e o período é quase todo de crescimento do pré-sal: ele não mostra como a regra "
        "se sai numa queda.",
        "",
        "## 2. Quanto entra nas reservas",
        "",
        "Entrada nas reservas totais: variação do estoque mais a produção do ano, em milhões de "
        "barris. Junta descobertas, recursos contingentes que viraram reserva e reavaliações, por "
        "preço ou por técnica.",
        "",
        "| | entrada por ano | produção por ano |",
        "|---|---:|---:|",
        *[
            f"| {a}–{b} | {_n(d3.loc[a:b].mean(), 0)} | {_n(q.loc[a:b].mean(), 0)} |"
            for a, b in ((2001, 2005), (2006, 2010), (2011, 2015), (2016, 2020), (2021, 2025))
        ],
        f"| 2001–{FIM} | {_n(d3.mean(), 0)} | {_n(q.loc[2001:].mean(), 0)} |",
        "",
        f"Os anos variam muito: o desvio-padrão é de {_n(d3.std(), 0)}. Em 2010 entraram "
        f"{_n(d3[2010], 0)}; em 2015, com o preço baixo e a mudança de regulamento, saíram "
        f"{_n(-d3[2015], 0)}.",
        "",
        f"Cenários da projeção (`cenario_recursos`): **tendencia**, a média desde 2001 "
        f"({_n(d['tendencia'], 0)}); **alto** ({_n(d['alto'], 0)}) e **baixo** "
        f"({_n(d['baixo'], 0)}), os quartis das médias de dez anos. Manter a média até 2050 supõe "
        "que o país continue a achar e a desenvolver petróleo no ritmo do período do pré-sal.",
        "",
        "## 3. Previsão das empresas",
        "",
        "Soma dos programas anuais de produção entregues à ANP, uma edição só. O gás é a produção "
        "menos a reinjeção, antes do consumo próprio e da queima.",
        "",
        f"| | {' | '.join(map(str, prev.index))} |",
        "|---|" + "---:|" * len(prev),
        f"| petróleo, mil b/d | {' | '.join(_n(x, 0) for x in prev.petroleo)} |",
        f"| gás sem reinjeção, milhões de m³/d | "
        f"{' | '.join(_n(x) for x in prev.gas_sem_reinjecao)} |",
        "",
        f"Em {FIM}, a produção foi de {_n(prod.petroleo[FIM], 0)} mil b/d. A tendência de "
        f"{JANELA} anos daria {_n(crescimento)}% ao ano.",
        "",
        "## 4. Gás disponível",
        "",
        "Produção menos reinjeção, queima e consumo próprio.",
        "",
        *tabela(tg),
        "",
        f"Só as {len(eg)} partidas que têm edição do PDE:",
        "",
        *tabela(tgp),
        "",
        "O gás disponível cresce menos do que o petróleo porque a parte reinjetada aumenta. Com γ "
        "= 0,5, cada 1% de petróleo a mais traz 0,5% de gás. É um valor redondo, escolhido pelo "
        "erro, e não estimado. A tendência é a pior regra, e nenhuma acerta o vaivém da "
        "reinjeção.",
    ]
    txt = "\n".join(L) + "\n"
    (RAIZ / "docs/estimacao/petroleo_reservas.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
