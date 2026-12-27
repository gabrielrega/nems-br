"""Duas regras que faltavam nas demandas da fase 5: divisão regional do Otto e segmento "outros".

- TDM-10: a parcela de cada macrorregião no consumo Otto segue a tendência dos dez anos anteriores,
  amortecida. O amortecimento e a janela são escolhidos com partidas até 2007 e alvos até 2010; o
  teste usa de 2010 em diante.
- DEM-14: o segmento industrial "outros" segue o PIB, e não a produção física.

Grava dados/parametros/calibracao_otto_regional.yaml e docs/estimacao/demandas_fase5.md.

    python scripts/avaliar_demandas_fase5.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.demanda import segmentos as sg  # noqa: E402

REGIOES = ["N", "NE", "CO", "SE", "S"]
FIM = 2025
BASES = (2010, 2012, 2015, FIM)
EQUIVALENCIA = 0.7  # litro de gasolina por litro de etanol hidratado
JANELAS, FIS, FRACOES = (5, 10), (0.8, 0.9, 1.0), (0.5, 1.0)
SELECAO = range(1999, 2008)  # dez anos de vendas antes de cada partida
HORIZONTES = (1, 3, 5, 8, 10, 15)
AVISO = "# Gerado por scripts/avaliar_demandas_fase5.py. Não edite à mão.\n"


def parcelas() -> dict[str, pd.DataFrame]:
    v = pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet")
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    v = v[v.ano <= FIM].assign(
        regiao=v.uf.map({k: x["ibge"] for k, x in uf["mapeamento_uf"].items()})
    )
    t = v.groupby(["ano", "regiao", "produto"]).m3.sum().unstack("produto")
    otto = (t.gasolina_c + EQUIVALENCIA * t.etanol_hidratado).unstack("regiao")
    diesel = t.diesel_b.unstack("regiao")
    return {k: q.div(q.sum(axis=1), axis=0)[REGIOES] for k, q in (("otto", otto), ("d", diesel))}


def inclinacao(p: pd.DataFrame, base: int, janela: int) -> pd.Series:
    w = np.log(p.loc[base - janela + 1 : base])
    return pd.Series(np.polyfit(range(len(w)), w.to_numpy(), 1)[0], index=p.columns)


def prever(p: pd.DataFrame, base: int, h: int, janela: int, fi: float, c: float) -> pd.Series:
    soma = sum(fi**i for i in range(1, h + 1))
    x = p.loc[base] * np.exp(c * inclinacao(p, base, janela) * soma)
    return x / x.sum()


def erros(p: pd.DataFrame, partidas, fim: int, regra: tuple) -> pd.DataFrame:
    return pd.DataFrame(
        [
            (b, h, float((prever(p, b, h, *regra) / p.loc[b + h] - 1).abs().mean()))
            for b in partidas
            for h in HORIZONTES
            if b + h <= fim
        ],
        columns=["b", "h", "e"],
    )


def outros() -> pd.DataFrame:
    """ln do consumo do segmento e dos motores candidatos."""
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    d = ben[(ben.conta_id == "outros") & (ben.fonte_id == "total")].set_index("ano").valor
    seg = sg.indices_historicos(
        pd.read_parquet(RAIZ / "dados/base/industria/producao_segmentos.parquet"), FIM
    )
    pib = pd.read_parquet(RAIZ / "dados/base/ibge/pib_anual.parquet").set_index("ano").pib_volume
    t = pd.DataFrame({"consumo": d, "produção física": seg["ind_outros"], "PIB": pib}).dropna()
    t["constante"] = 1.0
    return np.log(t)


def main() -> int:
    p = parcelas()
    grade = [(j, f, c) for j in JANELAS for f in FIS for c in FRACOES]
    fixa = (10, 0.0, 0.0)
    sel = {k: {r: erros(q, SELECAO, 2010, r).e.mean() for r in grade} for k, q in p.items()}
    sel0 = {k: erros(q, SELECAO, 2010, fixa).e.mean() for k, q in p.items()}
    regra = {k: min(s, key=s.get) for k, s in sel.items()}
    teste = {k: erros(q, range(2010, FIM), FIM, regra[k]) for k, q in p.items()}
    teste0 = {k: erros(q, range(2010, FIM), FIM, fixa) for k, q in p.items()}

    janela, fi, c = regra["otto"]
    cal = {
        "janela": janela,
        "amortecimento": fi,
        "fracao": c,
        "inclinacao": {
            b: {r: round(float(v), 6) for r, v in inclinacao(p["otto"], b, janela).items()}
            for b in BASES
        },
    }
    (RAIZ / "dados/parametros/calibracao_otto_regional.yaml").write_text(
        AVISO + yaml.safe_dump(cal, sort_keys=False), "utf-8"
    )

    t = outros()
    e_out = {m: [] for m in ("produção física", "PIB", "constante")}
    for b in range(2010, FIM):
        for a in range(b + 1, FIM + 1):
            for m, x in e_out.items():
                x.append(abs(np.exp(t.consumo[b] + t[m][a] - t[m][b] - t.consumo[a]) - 1))
    antes = t.loc[2010] - t.loc[2002]
    nomes = {"otto": "Otto", "d": "diesel"}
    L = [
        "# Duas regras que faltavam nas demandas (gerado)",
        "",
        "Gerado por `scripts/avaliar_demandas_fase5.py`.",
        "",
        "## Divisão regional (TDM-10)",
        "",
        "O modelo repartia o consumo Otto pela população de cada região. O Nordeste e o Norte "
        "ganharam participação bem além disso: foram de "
        f"{_n(100 * p['otto'].loc[2010, ['N', 'NE']].sum(), 1)}% em 2010 para "
        f"{_n(100 * p['otto'].loc[FIM, ['N', 'NE']].sum(), 1)}% em {FIM}. A nova regra leva "
        "adiante a tendência da parcela de cada região, perdendo força a cada ano.",
        "",
        "A janela, o amortecimento e a fração foram escolhidos só com partidas de 1999 a 2007 e "
        "alvos até 2010. O teste usa partidas de 2010 em diante.",
        "",
        "| erro médio das parcelas | regra escolhida (janela, amortecimento, fração) | seleção: "
        "fixa | seleção: regra | teste: fixa | teste: regra | p, 5 anos à frente |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for k in p:
        a, b = (x[k][x[k].h == 5].e.to_numpy() for x in (teste, teste0))
        r = dm(a, b, 5)
        pv = r[1] if isinstance(r, tuple) else r
        j, f, g = regra[k]
        L.append(
            f"| {nomes[k]} | {j} anos, {_n(f, 1)}, {_n(g, 1)} | {_n(100 * sel0[k], 1)}% | "
            f"{_n(100 * sel[k][regra[k]], 1)}% | {_n(100 * teste0[k].e.mean(), 1)}% | "
            f"{_n(100 * teste[k].e.mean(), 1)}% | {_n(pv, 2)} |"
        )
    L += [
        "",
        "**Entra só no ciclo Otto.** No diesel ela não reduz o erro do teste, e a "
        "divisão fica como estava.",
        "",
        '## Segmento industrial "outros" (DEM-14)',
        "",
        f"De 2010 a {FIM} a produção física atribuída ao segmento caiu "
        f"{_n(100 * (1 - np.exp(t['produção física'][FIM] - t['produção física'][2010])), 0)}% e o "
        f"consumo subiu {_n(100 * (np.exp(t.consumo[FIM] - t.consumo[2010]) - 1), 0)}%. O segmento "
        "reúne o que o BEN não classifica nos outros dez, e por isso passa a seguir o PIB, sem "
        "coeficiente estimado.",
        "",
        f"| motor | erro médio, partidas de 2010 a {FIM - 1} |",
        "|---|---:|",
        *(f"| {m} | {_n(100 * float(np.mean(x)), 1)}% |" for m, x in e_out.items()),
        "",
        "- **A escolha foi feita depois de ver o erro.** De 2002 a 2010 os dois motores não se "
        f"distinguiam: o consumo subiu {_n(100 * (np.exp(antes.consumo) - 1), 0)}%, a produção "
        f"{_n(100 * (np.exp(antes['produção física']) - 1), 0)}% e o PIB "
        f"{_n(100 * (np.exp(antes.PIB) - 1), 0)}%. Quem estivesse em 2010 não saberia qual usar.",
        "- O PIB ainda fica abaixo do consumo, que cresce mais que a economia desde 2020.",
    ]
    (RAIZ / "docs/estimacao/demandas_fase5.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
