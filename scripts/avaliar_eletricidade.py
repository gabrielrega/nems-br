"""De onde vem o erro da eletricidade no teste retroativo e o que foi tentado para corrigi-lo.

Testa a elasticidade de longo prazo dos prédios públicos (adotada), a temperatura e a conta de luz
(não adotadas) e outros motores para o campo e o segmento industrial "outros" (não adotados).

Grava docs/estimacao/eletricidade_setores.md.

    python scripts/avaliar_eletricidade.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

import avaliar_edificios as ae  # noqa: E402
from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.demanda import edificios as ed  # noqa: E402

FIM = 2025
PARTIDAS = range(2010, FIM)
CURTO = 0.503  # elasticidade dos prédios públicos em primeiras diferenças, a de antes
HORIZONTES = (1, 3, 5, 8, 10, 15)


def _dif(y: pd.Series, x: pd.Series, fim: int) -> float:
    return ed.estimar(y, x, 2001, fim, diferencas=True)["coef"]


def _nivel(y: pd.Series, x: pd.Series, fim: int) -> float:
    return ed.estimar(y, x, 2001, fim)["coef"]


def origem_movel(y, x, eps, partidas=PARTIDAS, fim=FIM, horizontes=None) -> pd.DataFrame:
    """Erro de y[b]·(x/x[b])^eps(b) contra y, em log de entrada e razão na saída."""
    L = []
    for b in partidas:
        for a in range(b + 1, fim + 1):
            if horizontes is None or a - b in horizontes:
                L.append((b, a, a - b, np.exp(y[b] + eps(b) * (x[a] - x[b]) - y[a]) - 1))
    return pd.DataFrame(L, columns=["b", "a", "h", "e"])


def publico(d: pd.DataFrame) -> list[str]:
    y, x = d["publico"], d["servicos"]
    casos = {
        "variações anuais (antes)": lambda b: CURTO,
        "variações anuais, só o passado": lambda b: _dif(y, x, b),
        "níveis (adotada)": lambda b: _nivel(y, x, FIM),
        "níveis, só o passado": lambda b: _nivel(y, x, b),
    }
    r = {k: origem_movel(y, x, f) for k, f in casos.items()}
    ref = r["variações anuais (antes)"]
    L = [
        "| elasticidade | valor em 2010 | valor em 2025 | erro médio | viés | em 2025, partindo de "
        "2010 | p, 8 anos à frente |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for k, t in r.items():
        p = "–"
        if t is not ref:
            p = _n(dm(t[t.h == 8].e.to_numpy(), ref[ref.h == 8].e.to_numpy(), 8), 2)
        fim = 100 * float(t[(t.b == 2010) & (t.a == FIM)].e.iloc[0])
        L.append(
            f"| {k} | {_n(casos[k](2010), 2)} | {_n(casos[k](FIM), 2)} | "
            f"{_n(100 * t.e.abs().mean())}% | {_n(100 * t.e.mean())}% | {_n(fim)}% | {p} |"
        )
    return L


def clima(d: pd.DataFrame, c: pd.DataFrame) -> list[str]:
    eps = ae.elasticidades()
    L = [
        "| setor | temperatura, % por °C | conta de luz, elasticidade |",
        "|---|---:|---:|",
    ]
    luz = np.log(c.luz)
    luz = 0.5 * luz + 0.35 * luz.shift() + 0.15 * luz.shift(2)
    for s, nome in (("residencial", "casas"), ("comercial", "comércio"), ("publico", "público")):
        ativ, estoque, ini = ae.CASOS[s]
        q = pd.DataFrame({"y": d[s] - eps[s] * d[ativ], "k": d[estoque]})
        q = q.join(pd.DataFrame({"t": c.temperatura, "luz": luz})).loc[ini:]
        q["covid"] = q.index.isin([2020, 2021]).astype(float)
        a = smf.ols("y ~ k + t + covid", q).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
        b = smf.ols("y ~ k + luz + covid", q.dropna()).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
        L.append(
            f"| {nome} | {_n(100 * a.params['t'])} ({_n(100 * a.bse['t'])}) | "
            f"{_n(b.params['luz'], 2)} ({_n(b.bse['luz'], 2)}) |"
        )
    return L


def outros_motores() -> list[str]:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    e = ben[ben.fonte_id == "eletricidade"].pivot_table(
        index="ano", columns="conta_id", values="valor"
    )
    va = pd.read_parquet(RAIZ / "dados/base/ibge/va_setorial.parquet")
    x = va.pivot(index="ano", columns="setor", values="valor")
    area = pd.read_parquet(RAIZ / "dados/base/ibge/atividade_regional.parquet")
    x["area"] = area[area.variavel == "area_plantada"].groupby("ano").valor.sum()
    x, y = np.log(x), np.log(e[["agropecuario", "outros"]])
    casos = [
        ("campo: valor adicionado, ε = 1 (em uso)", "agropecuario", "agropecuaria", 1.0),
        ("campo: valor adicionado, ε = 1,5", "agropecuario", "agropecuaria", 1.5),
        ("campo: área plantada, ε = 1", "agropecuario", "area", 1.0),
        ('indústria "outros": PIB, ε = 1 (em uso)', "outros", "pib", 1.0),
        ('indústria "outros": serviços, ε = 1', "outros", "servicos", 1.0),
        ('indústria "outros": PIB, ε = 1,5', "outros", "pib", 1.5),
    ]
    L = [
        "| motor | partidas de 1996 a 2007, até 2010 | partidas de 2010 a 2024 | viés |",
        "|---|---:|---:|---:|",
    ]
    for nome, s, m, eps in casos:
        a = origem_movel(y[s], x[m], lambda b, v=eps: v, range(1996, 2008), 2010, HORIZONTES)
        b = origem_movel(y[s], x[m], lambda b, v=eps: v, PARTIDAS, FIM, HORIZONTES)
        L.append(
            f"| {nome} | {_n(100 * a.e.abs().mean())}% | {_n(100 * b.e.abs().mean())}% | "
            f"{_n(100 * b.e.mean())}% |"
        )
    return L


def main() -> int:
    d = ae.dados()
    c = pd.read_csv(
        RAIZ / "dados/base/edificios/clima_e_conta_de_luz.csv", comment="#", index_col="ano"
    )
    L = [
        "# O erro da eletricidade, setor por setor (gerado)",
        "",
        "Gerado por `scripts/avaliar_eletricidade.py`. O tamanho do erro de cada setor está em "
        "`../comparacao/retro2010.md`; a leitura, em `../retro.md`.",
        "",
        "## Prédios públicos: elasticidade de longo prazo (adotada)",
        "",
        "O consumo segue o valor adicionado dos serviços. A elasticidade vinha das variações "
        "anuais, que só captam o curto prazo. Em níveis, ela já era bem maior com dados até 2010.",
        "",
        *publico(d),
        "",
        "O erro médio quase não muda; o que cai é o viés. A constante e a dummy de 2020 e 2021 "
        "são as das outras estimações em níveis.",
        "",
        "## Temperatura e conta de luz (não adotadas)",
        "",
        "Efeito sobre o que sobra do consumo depois da atividade e do estoque, em níveis; "
        "erro-padrão Newey-West entre parênteses.",
        "",
        *clima(d, c),
        "",
        "- **Casas:** nem o calor nem o preço explicam o salto de 2023 a 2025. Em 2025 a "
        f"temperatura ({_n(c.temperatura[FIM], 2)} °C) voltou a ficar perto da de 2010 "
        f"({_n(c.temperatura[2010], 2)} °C), e o consumo não voltou. A conta de luz real era "
        f"{_n(c.luz[FIM], 0)} em 2025, com 2010 = 100.",
        "- **Comércio:** o calor pesa, mas o erro do setor já é pequeno, e na projeção o ano é "
        "sempre de clima médio.",
        "- É uma média anual do país inteiro, que mistura a Amazônia com onde as pessoas moram. "
        "Graus-dia por cidade, pesados pela população, seriam o teste certo.",
        "",
        "## Campo e indústria (não adotados)",
        "",
        "Sem efeito de preço.",
        "",
        *outros_motores(),
        "",
        "- **Campo:** nenhum motor testado ganha nos dois períodos.",
        '- **Indústria "outros":** o consumo cresceu 47% de 2020 a 2025, com o PIB em 18%. Antes '
        "de 2010 os dois andavam juntos: quem estivesse em 2010 não teria como escolher uma "
        "elasticidade maior. O BEN não diz que atividade está por trás do salto.",
    ]
    (RAIZ / "docs/estimacao/eletricidade_setores.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
