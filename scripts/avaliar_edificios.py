"""Motores da eletricidade dos edifícios (fase 5): origem móvel, passeio aleatório e AR(1).

De cada ano de partida b (2010 a 2024), projeta o consumo de eletricidade até 2025 com os motores
realizados e compara com o BEN. No residencial, por domicílio. A elasticidade da atividade é a do
modelo; o coeficiente do estoque é estimado com a amostra toda ou só com os anos até b. A versão
"tendência" troca o estoque por uma reta no tempo: é o teste de que o estoque diz algo além de
crescer.

Grava docs/estimacao/eletricidade_edificios.md.

    python scripts/avaliar_edificios.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_flex import dm  # noqa: E402
from calibrar_demandas import _ben_grupos  # noqa: E402

from nemsbr.demanda import edificios as ed  # noqa: E402

FIM = 2025
PARTIDAS = range(2010, FIM)
HORIZONTES = (1, 3, 5, 8)
CASOS = {  # setor: (atividade, índice do estoque, início da amostra)
    "residencial": ("pib_per_capita", "eletrodomesticos", 2002),
    "comercial": ("servicos", "area_comercial", 2006),
    "publico": ("servicos", "area_comercial", 2006),
}
ADOTADOS = ("residencial", "comercial")


def elasticidades() -> dict[str, float]:
    cal = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    return {s: cal["setores"][s]["grupos"]["eletricidade"]["elasticidade"] for s in CASOS}


def dados() -> pd.DataFrame:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    d = np.log(ed.painel(RAIZ, _ben_grupos(ben), FIM))
    d["tempo"] = (d.index - FIM).astype(float)
    return d


def _ar1(y: pd.Series, b: int) -> pd.Series:
    """AR(1) na taxa de crescimento, estimado de 2001 até b."""
    g = y.loc[:b].diff().dropna().to_numpy()
    k, c = np.polyfit(g[:-1], g[1:], 1)
    out, v, x = {}, float(y[b]), float(g[-1])
    for a in range(b + 1, FIM + 1):
        x = c + k * x
        v += x
        out[a] = v
    return pd.Series(out)


def prever(d: pd.DataFrame, setor: str, eps: float, extra: str | None, recursivo: bool) -> dict:
    """Previsões do log do consumo, por ano de partida."""
    ativ, _, ini = CASOS[setor]
    y, a = d[setor], d[ativ]
    z = y - eps * a
    cheio = ed.estimar(z, d[extra], ini, FIM)["coef"] if extra else 0.0
    out = {}
    for b in PARTIDAS:
        theta = ed.estimar(z, d[extra], ini, b)["coef"] if extra and recursivo else cheio
        p = y[b] + eps * (a - a[b])
        if extra:
            p = p + theta * (d[extra] - d[extra][b])
        out[b] = p.loc[b + 1 : FIM]
    return out


def medir(y: pd.Series, prev: dict[int, pd.Series], ref: dict[str, dict]) -> dict[str, float]:
    r = {"mape": np.mean([np.abs(np.exp(p - y.loc[p.index]) - 1).mean() for p in prev.values()])}
    p10 = np.exp(prev[2010] - y.loc[2011:]) - 1
    r |= {"base_2010": p10.abs().mean(), "fim_2010": p10[FIM]}
    for h in HORIZONTES:
        bs = [b for b in PARTIDAS if b + h <= FIM]
        e = np.array([prev[b][b + h] - y[b + h] for b in bs])
        for nome, q in ref.items():
            f = np.array([q[b][b + h] - y[b + h] for b in bs])
            r[f"rmse_{nome}_{h}"] = np.sqrt((e**2).mean() / (f**2).mean())
            r[f"p_{nome}_{h}"] = dm(e, f, h)
    return {k: float(v) for k, v in r.items()}


def avaliar(d: pd.DataFrame, setor: str, eps: float) -> pd.DataFrame:
    y, indice = d[setor], CASOS[setor][1]
    ref = {
        "rw": {b: pd.Series(y[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS},
        "ar": {b: _ar1(y, b) for b in PARTIDAS},
    }
    v = {
        "passeio aleatório": ref["rw"],
        "AR(1)": ref["ar"],
        "só atividade (antes)": prever(d, setor, eps, None, False),
        "com estoque, amostra toda": prever(d, setor, eps, indice, False),
        "com estoque, só o passado": prever(d, setor, eps, indice, True),
        "com tendência, amostra toda": prever(d, setor, eps, "tempo", False),
        "com tendência, só o passado": prever(d, setor, eps, "tempo", True),
    }
    return pd.DataFrame({k: medir(y, p, ref) for k, p in v.items()}).T


def sensibilidade(d: pd.DataFrame, eps: float) -> pd.DataFrame:
    """Residencial com outras vidas medianas e outro crescimento das vendas antes de 2000."""
    linhas = []
    for vida in (10, 15, 20):
        for g in (0.0, 0.03, 0.06):
            vendas = ed.completar_vendas(ed.ler_vendas(RAIZ), g)
            k = pd.Series({a: np.log(ed.estoque(vendas, a, vida)) for a in d.index})
            x = d.assign(eletrodomesticos=k - d["domicilios"])
            theta = ed.estimar(
                x["residencial"] - eps * x["pib_per_capita"], x["eletrodomesticos"], 2002, FIM
            )["coef"]
            m = {}
            for rec in (False, True):
                p = prever(x, "residencial", eps, "eletrodomesticos", rec)
                m[rec] = medir(x["residencial"], p, {})["mape"]
            linhas.append({"vida": vida, "g": g, "theta": theta, "toda": m[False], "rec": m[True]})
    return pd.DataFrame(linhas)


def _n(x: float, casas: int = 1) -> str:
    return "–" if x != x else f"{x:.{casas}f}".replace(".", ",")


def _tabela(t: pd.DataFrame) -> str:
    cab = [f"{n}, {h} ano{'s' * (h > 1)}" for h in (1, 5, 8) for n in ("PA", "AR")]
    L = [
        f"| versão | erro médio (%) | desde 2010 (%) | em 2025 (%) | {' | '.join(cab)} |",
        "|---|---:|---:|---:|" + "---:|" * len(cab),
    ]
    for nome, r in t.iterrows():
        c = [
            f"{_n(r[f'rmse_{k}_{h}'], 2)} ({_n(r[f'p_{k}_{h}'], 2)})"
            for h in (1, 5, 8)
            for k in ("rw", "ar")
        ]
        v = [_n(100 * r[k]) for k in ("mape", "base_2010", "fim_2010")]
        L.append(f"| {nome} | {' | '.join(v + c)} |")
    return "\n".join(L)


def main() -> int:
    d, eps = dados(), elasticidades()
    tab = {s: avaliar(d, s, eps[s]) for s in CASOS}
    sens = sensibilidade(d, eps["residencial"])
    s_txt = ["| vida mediana (anos) | vendas antes de 2000 (% a.a.) | θ | amostra toda (%) | só o "
             "passado (%) |", "|---:|---:|---:|---:|---:|"]  # fmt: skip
    for r in sens.itertuples():
        s_txt.append(
            f"| {r.vida:.0f} | {100 * r.g:.0f} | {_n(r.theta, 2)} | {_n(100 * r.toda)} | "
            f"{_n(100 * r.rec)} |"
        )
    nivel = np.exp(d - d.loc[FIM])
    anos = (2002, 2006, 2010, 2015, 2020, 2025)
    n_txt = [f"| índice (2025 = 1) | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
    for k, nome in {
        "residencial": "eletricidade por domicílio",
        "pib_per_capita": "PIB per capita",
        "eletrodomesticos": "eletrodomésticos por domicílio",
        "comercial": "eletricidade do comércio",
        "servicos": "valor adicionado dos serviços",
        "area_comercial": "área comercial",
    }.items():
        v = " | ".join(_n(nivel.loc[a, k], 2) for a in anos)
        n_txt.append(f"| {nome} | {v} |")
    txt = f"""# Eletricidade dos edifícios: escolha dos motores (gerado)

Gerado por `scripts/avaliar_edificios.py`. De cada ano de partida ({PARTIDAS[0]} a {PARTIDAS[-1]}),
projeta o consumo até {FIM} com os motores realizados. RMSE relativo ao passeio aleatório (PA) e ao
AR(1) da taxa de crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). "Só o passado" estima o coeficiente do estoque com os anos até a partida;
a elasticidade da atividade é sempre a do modelo.

## Motores

{chr(10).join(n_txt)}

- **Eletrodomésticos por domicílio:** volume de vendas da PMC acumulado, com sucateamento de Weibull
  (vida mediana de {ed.VIDA_MEDIANA} anos).
- **Área comercial:** Atlas da Eficiência Energética 2024 da EPE, 2006–2023; 2024 e 2025 são
  estimados pela regra da projeção. É uma estimativa do modelo da EPE. Se esse modelo usar o consumo
  de eletricidade para chegar à área, o ajuste não é evidência independente.

## Residencial, por domicílio (adotado)

{_tabela(tab["residencial"])}

## Comercial (adotado)

{_tabela(tab["comercial"])}

## Público (não adotado)

{_tabela(tab["publico"])}

A área é a do comércio, não a dos prédios públicos. O ganho com coeficiente só do passado é pequeno,
e não há base física para o motor.

## Sensibilidade do estoque de eletrodomésticos

Erro médio do residencial, com outras hipóteses de vida útil e de vendas anteriores à PMC.

{chr(10).join(s_txt)}
"""
    (RAIZ / "docs/estimacao/eletricidade_edificios.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
