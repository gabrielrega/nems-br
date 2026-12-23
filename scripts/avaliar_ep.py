"""O PDE como referência do E&P, edição por edição (fase 5, etapa 3), contra os benchmarks.

O HSM-BR leva a produção do ano base adiante com as taxas de crescimento do PDE. Aqui cada edição
publicada desde 2010 faz esse papel no seu primeiro ano: o nível da ANP naquele ano vezes o
crescimento que a edição previa, contra o que aconteceu até 2025. Compara com o passeio aleatório,
o AR(1) na taxa de crescimento e a tendência dos dez anos anteriores, e testa dois descontos que
só usam o que se sabia na partida.

Grava docs/estimacao/referencia_pde.md.

    python scripts/avaliar_ep.py
"""

from __future__ import annotations

import calendar
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.hsm import calibracao as ce  # noqa: E402
from nemsbr.hsm.ep import CLASSES  # noqa: E402
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

FIM = 2025
HORIZONTES = (1, 3, 5, 8)
SERIES = {  # nome, variável da referência na projeção, série e fator da ANP, unidade, casas
    "petroleo": (
        "petróleo",
        "ep_referencia_petroleo",
        ("petroleo_m3", BBL_POR_M3 / 1e3),
        "mil b/d",
        0,
    ),
    "gas_liquido": (
        "gás disponível",
        "ep_referencia_gas",
        ("gas_disponivel_mil_m3", 1e-3),
        "milhões de m³/d",
        1,
    ),
}
# O PDE 2030 e o 2031 começam em 2021; fica o mais novo, que é o que o modelo usaria.
REPETIDA = 2030
MODELO = "PDE da época (o modelo)"


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def dados() -> tuple[dict[str, pd.Series], dict[str, dict[int, pd.Series]]]:
    """Logs da produção da ANP e, por edição, do crescimento previsto desde o primeiro ano."""
    ep = _ler("anp/ep_nacional_mensal.parquet")
    obs = np.log(ce.realizado(ep, list(range(2000, FIM + 1))))
    y = {"petroleo": obs.petroleo, "gas_liquido": obs.gas}
    p = _ler("pde_edicoes/producao.parquet")
    p = p[p.classe == "total"]
    g: dict[str, dict[int, pd.Series]] = {}
    for produto in SERIES:
        t = np.log(p[p.produto == produto].pivot(index="edicao", columns="ano", values="valor"))
        g[produto] = {e: (s := t.loc[e].dropna()) - s.iloc[0] for e in t.index}
    return y, g


def desconto(y: pd.Series, g: dict[int, pd.Series], b: int) -> float:
    """Crescimento realizado sobre o previsto, com as edições anteriores a `b` e os dados até `b`
    (mínimos quadrados sem constante). Sem edição anterior, 1."""
    num = den = 0.0
    for s in g.values():
        b0 = s.index[0]
        if b0 < b:
            x = s.loc[b0 + 1 : b]
            num += float((x * (y[x.index] - y[b0])).sum())
            den += float((x**2).sum())
    return num / den if den else 1.0


def _ar1(y: pd.Series, b: int, anos: pd.Index) -> pd.Series:
    v = y.loc[:b].diff().dropna().to_numpy()
    k, c = np.polyfit(v[:-1], v[1:], 1)
    out, x, nivel = {}, float(v[-1]), float(y[b])
    for a in range(b + 1, anos.max() + 1):
        x = c + k * x
        nivel += x
        out[a] = nivel
    return pd.Series(out)[anos]


def previsoes(y: pd.Series, g: dict[int, pd.Series]) -> dict[str, dict[int, pd.Series]]:
    out: dict[str, dict[int, pd.Series]] = {}
    for e, s in g.items():
        b = s.index[0]
        x = s.loc[b + 1 : FIM]
        if e == REPETIDA:
            continue
        h = pd.Series(x.index - b, index=x.index)
        ini = max(b - 10, y.index[0])
        for nome, v in {
            "passeio aleatório": 0.0 * x,
            "AR(1)": _ar1(y, b, x.index) - y[b],
            "tendência dos dez anos anteriores": h * (y[b] - y[ini]) / (b - ini),
            MODELO: x,
            "PDE com o desconto das edições anteriores": desconto(y, g, b) * x,
            "média do PDE com o passeio aleatório": x / 2,
        }.items():
            out.setdefault(nome, {})[b] = y[b] + v
    return out


def medir(y: pd.Series, prev: dict[str, dict[int, pd.Series]]) -> pd.DataFrame:
    linhas = {}
    for nome, p in prev.items():
        erro = pd.concat([np.exp(v - y[v.index]) - 1 for v in p.values()])
        r = {"mape": erro.abs().mean(), "vies": erro.mean()}
        for h in HORIZONTES:
            bs = [b for b in p if b + h <= FIM and b + h in p[b].index]
            e = np.array([p[b][b + h] - y[b + h] for b in bs])
            for k, ref in (("rw", "passeio aleatório"), ("ar", "AR(1)")):
                f = np.array([prev[ref][b][b + h] - y[b + h] for b in bs])
                r[f"rmse_{k}_{h}"] = np.sqrt((e**2).mean() / (f**2).mean())
                r[f"p_{k}_{h}"] = dm(e, f, h)
            r[f"n_{h}"] = len(bs)
        linhas[nome] = r
    return pd.DataFrame(linhas).T.astype(float)


def _tabela(t: pd.DataFrame) -> list[str]:
    hs = (1, 3, 5, 8)
    cab = [f"{n}, {h} ano{'s' * (h > 1)}" for h in hs for n in ("PA", "AR")]
    L = [f"| versão | erro médio (%) | viés (%) | {' | '.join(cab)} |"]
    L.append("|---|---:|---:|" + "---:|" * len(cab))
    for nome, r in t.iterrows():
        c = [
            f"{_n(r[f'rmse_{k}_{h}'], 2)} ({_n(r[f'p_{k}_{h}'], 2)})"
            for h in hs
            for k in ("rw", "ar")
        ]
        L.append(f"| {nome} | {_n(100 * r.mape)} | {_n(100 * r.vies)} | {' | '.join(c)} |")
    n = ", ".join(f"{int(t[f'n_{h}'].iloc[0])} a {h} ano{'s' * (h > 1)}" for h in hs)
    return [*L, "", f"Previsões: {n}."]


def por_edicao(y: pd.Series, g: dict[int, pd.Series]) -> list[str]:
    L = [
        "| edição | primeiro ano | erro a 1 ano | a 3 | a 5 | a 8 | "
        "crescimento realizado / previsto |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for e, s in g.items():
        b = s.index[0]
        x = s.loc[b + 1 : FIM]
        z = y[x.index] - y[b]
        erro = 100 * (np.exp(x - z) - 1)
        c = [_n(erro.get(b + h, np.nan), 0) for h in HORIZONTES]
        L.append(f"| PDE {e} | {b} | {' | '.join(c)} | {_n((x * z).sum() / (x**2).sum(), 2)} |")
    return L


def por_classe(y: pd.Series) -> list[str]:
    """Petróleo: a reserva sozinha contra o total, na escala da ANP do primeiro ano."""
    p = _ler("pde_edicoes/producao.parquet")
    p = p[(p.produto == "petroleo") & (p.classe != "total")]
    L = [
        "| edição | ano | realizado | reserva | demais classes | total |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for e, d in p.groupby("edicao"):
        t = d.pivot(index="ano", columns="classe", values="valor").reindex(columns=CLASSES)
        t, b = t.fillna(0.0), int(d.ano.min())
        t *= np.exp(y[b]) / t.loc[b].sum()
        a = min(e, FIM)
        r, tot = t.reserva[a], t.loc[a].sum()
        L.append(
            f"| PDE {e} | {a} | {_n(np.exp(y[a]), 0)} | {_n(r, 0)} | {_n(tot - r, 0)} | "
            f"{_n(tot, 0)} |"
        )
    return L


def projecao(y: pd.Series, g: dict[int, pd.Series], produto: str) -> list[str]:
    """O que cada regra daria para a projeção atual, e o que 2026 mostra até aqui."""
    nome, var, (serie, fator), unidade, casas = SERIES[produto]
    ref = pd.read_parquet(RAIZ / "dados/espelhos/premissas_ep.parquet")
    ref = ref[ref.variavel == var].groupby("ano").valor.sum()
    base, anos = np.exp(y[FIM]), (2026, 2028, 2030, 2035)
    todas = desconto(y, g, FIM)
    novas = desconto(y, {e: s for e, s in g.items() if s.index[0] >= 2020}, FIM)
    tend = (y[FIM] - y[FIM - 10]) / 10
    L = [f"| {nome}, {unidade} | {FIM} | {' | '.join(map(str, anos))} |"]
    L.append("|---|" + "---:|" * (len(anos) + 1))
    for rot, f in {
        "PDE 2035 (a projeção, com o Brent do PDE)": lambda a: ref[a],
        f"desconto de todas as edições ({_n(todas, 2)})": lambda a: base * (ref[a] / base) ** todas,
        f"desconto das edições desde 2020 ({_n(novas, 2)})": lambda a: (
            base * (ref[a] / base) ** novas
        ),
        "tendência de 2015 a 2025": lambda a: base * np.exp(tend * (a - FIM)),
    }.items():
        L.append(f"| {rot} | {_n(base, casas)} | {' | '.join(_n(f(a), casas) for a in anos)} |")
    m = _ler("anp/ep_nacional_mensal.parquet")
    m = m[(m.ano == FIM + 1) & (m.variavel == serie)].groupby("mes").valor.sum()
    m = m[m > 0]  # os meses ainda sem dado vêm com zero
    media = m.sum() * fator / sum(calendar.monthrange(FIM + 1, k)[1] for k in m.index)
    L += [
        "",
        f"Realizado em {FIM + 1} até o mês {m.index.max()}: média de {_n(media, casas)}, "
        f"{_n(100 * (media / ref[FIM + 1] - 1))}% em relação à projeção do ano.",
        "",
    ]
    return L


def gas_bruto() -> list[str]:
    """Quanto do erro do gás é produção e quanto é a parte que chega ao mercado."""
    p = _ler("pde_edicoes/producao.parquet")
    t = p[p.classe == "total"].set_index(["edicao", "produto", "ano"]).valor
    ep = _ler("anp/ep_nacional_mensal.parquet")
    ep = ep.pivot_table(index="ano", columns="variavel", values="valor", aggfunc="sum") / 1e3
    L = [
        "| edição | ano | bruto previsto | bruto realizado | disponível / bruto: previsto | "
        "realizado |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for e in sorted(p[p.produto == "gas_bruto"].edicao.unique()):
        for a in (e - 9, e):
            b, x = t[e, "gas_bruto", a], ep.loc[a]
            r = x.gas_producao_mil_m3 / (366 if calendar.isleap(a) else 365)
            L.append(
                f"| PDE {e} | {a} | {_n(b, 0)} | {_n(r, 0)} | "
                f"{_n(100 * t[e, 'gas_liquido', a] / b, 0)}% | "
                f"{_n(100 * x.gas_disponivel_mil_m3 / x.gas_producao_mil_m3, 0)}% |"
            )
    x = ep.loc[FIM]
    L += [
        "",
        f"Em {FIM}, a parte disponível foi de "
        f"{_n(100 * x.gas_disponivel_mil_m3 / x.gas_producao_mil_m3, 0)}%.",
    ]
    return L


def main() -> int:
    y, g = dados()
    L = [
        "# O PDE como referência do E&P (gerado)",
        "",
        "Gerado por `scripts/avaliar_ep.py`. Cada edição do PDE publicada desde 2010 parte do "
        "nível da ANP no seu primeiro ano e segue o crescimento que previa, como a projeção faz "
        "com o PDE 2035. RMSE do log relativo ao passeio aleatório (PA) e ao AR(1) na taxa de "
        "crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda quadrática, "
        "Newey-West). São poucas edições, com horizontes que se sobrepõem e sem edição começando "
        "em 2018, 2019 e 2023: os p-valores dizem pouco, sobretudo a 8 anos. O PDE 2030 fica fora "
        "das tabelas de origem móvel porque começa no mesmo ano que o PDE 2031.",
        "",
        "O desconto multiplica o crescimento previsto (em log) pela razão entre o realizado e o "
        "previsto nas edições anteriores, com os dados até a partida.",
        "",
    ]
    for produto, (nome, *_) in SERIES.items():
        L += [f"## {nome.capitalize()}", ""]
        L += _tabela(medir(y[produto], previsoes(y[produto], g[produto])))
        L += ["", "Erro de cada edição, em %:", "", *por_edicao(y[produto], g[produto]), ""]
    L += [
        "## Petróleo por classe",
        "",
        "Último ano da edição, ou 2025. Mil b/d, na escala da ANP do primeiro ano.",
        "",
        *por_classe(y["petroleo"]),
        "",
        "As classes mudam de edição para edição: o que era contingente vira reserva quando a "
        "empresa declara o campo comercial. Em 2010 o pré-sal era quase todo contingente.",
        "",
        "## Gás: produção e reinjeção",
        "",
        "Milhões de m³ por dia, na escala da própria EPE. O disponível é o que sobra depois da "
        "reinjeção, da queima e do consumo próprio.",
        "",
        *gas_bruto(),
        "",
        "## O que isso diz da projeção",
        "",
    ]
    for produto in SERIES:
        L += projecao(y[produto], g[produto], produto)
    txt = "\n".join(L).rstrip("\n") + "\n"
    (RAIZ / "docs/estimacao/referencia_pde.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
