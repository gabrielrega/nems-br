"""Utilização das refinarias por origem móvel (fase 5, etapa 3), contra os benchmarks.

A projeção leva a utilização de cada refinaria do nível do ano base para o fator do PDE; no teste
retroativo ela fica no nível do ano base, o que é um passeio aleatório na utilização. Aqui, de cada
ano de partida b (2010 a 2024), regras simples projetam a utilização das refinarias até 2025 com os
motores realizados: demanda de derivados sobre a capacidade e preço do diesel na refinaria sobre a
paridade de importação. Os coeficientes são estimados com a amostra toda (2005–2025) ou só com os
anos até b.

Grava docs/estimacao/utilizacao_refino.md.

    python scripts/avaliar_refino.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import FIM, PARTIDAS, _n, _tabela, medir  # noqa: E402

from nemsbr.lfmm import calibracao as cr  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402
from nemsbr.tdm.constantes import BBL_POR_M3, LITROS_POR_BARRIL  # noqa: E402

INICIO = 2005  # começo da tabela de capacidade da ANP
CLAROS = [
    "gasolina_a",
    "oleo_diesel",
    "querosene_de_aviacao",
    "glp",
    "nafta",
    "oleo_combustivel",
]
REGRAS = {
    "demanda/capacidade": ["demanda"],
    "preço/paridade": ["preco"],
    "demanda e preço": ["demanda", "preco"],
}


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def dados() -> pd.DataFrame:
    """Logs, 2005–2025: utilização das refinarias do modelo, demanda dos principais derivados sobre
    a capacidade e preço do diesel do produtor (com tributos federais) sobre o de importação."""
    d = of.ler_dados(RAIZ)
    anos = list(range(INICIO, FIM + 1))
    cap = of.capacidade_efetiva(_ler("anp/refino_capacidade_anual.parquet"), d, anos)
    cap = cap[of.refinarias_modelo(RAIZ)].sum(axis=1)
    carga = of.carga_realizada(d, of.refinarias_modelo(RAIZ), anos).sum(axis=1)
    dem = of.consumo_aparente(d, anos)[CLAROS].sum(axis=1)
    dem = dem * pd.Series({a: BBL_POR_M3 / cr.dias(a) for a in anos})
    prod = _ler("precos/produtor_anual.parquet").pivot(
        index="ano", columns="produto", values="preco"
    )
    fx = _ler("bcb/cambio_mensal.parquet").groupby("ano").cambio.mean()
    c = d.comercio
    imp = c[(c.produto_id == "oleo_diesel") & (c.operacao == "importacao")].set_index("ano")
    paridade = imp.usd_por_bbl * fx / LITROS_POR_BARRIL
    out = pd.DataFrame(
        {
            "utilizacao": carga / cap,
            "demanda": dem / cap,
            "preco": (prod.oleo_diesel / paridade).reindex(anos),
        }
    )
    return np.log(out)


def _ar1_nivel(y: pd.Series, b: int) -> pd.Series:
    """AR(1) no nível, estimado até b. Com raiz estimada de 1 ou mais (amostras curtas e em alta),
    vira o passeio aleatório: sem isso a previsão explode."""
    v = y.loc[:b].to_numpy()
    k, c = np.polyfit(v[:-1], v[1:], 1)
    if k >= 1:
        k, c = 1.0, 0.0
    out, x = {}, float(v[-1])
    for a in range(b + 1, FIM + 1):
        x = c + k * x
        out[a] = x
    return pd.Series(out)


def estimar(d: pd.DataFrame, xs: list[str], fim: int) -> np.ndarray:
    """Mínimos quadrados em primeiras diferenças, sem constante."""
    g = d.loc[:fim, ["utilizacao", *xs]].diff().dropna()
    return np.linalg.lstsq(g[xs].to_numpy(), g["utilizacao"].to_numpy(), rcond=None)[0]


def prever(d: pd.DataFrame, xs: list[str], recursivo: bool) -> dict[int, pd.Series]:
    cheio, out = estimar(d, xs, FIM), {}
    for b in PARTIDAS:
        beta = estimar(d, xs, b) if recursivo else cheio
        p = d.utilizacao[b] + (d[xs] - d.loc[b, xs]) @ beta
        out[b] = np.minimum(p, np.log(cr.UTILIZACAO_MAXIMA)).loc[b + 1 : FIM]
    return out


def avaliar(d: pd.DataFrame) -> pd.DataFrame:
    y = d.utilizacao
    ref = {
        "rw": {b: pd.Series(y[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS},
        "ar": {b: _ar1_nivel(y, b) for b in PARTIDAS},
    }
    v = {
        "utilização do ano de partida (modelo; passeio aleatório)": ref["rw"],
        "AR(1)": ref["ar"],
        "média até a partida": {
            b: pd.Series(np.log(np.exp(y.loc[:b]).mean()), index=range(b + 1, FIM + 1))
            for b in PARTIDAS
        },
    }
    for nome, xs in REGRAS.items():
        v[f"{nome}, amostra toda"] = prever(d, xs, False)
        v[f"{nome}, só o passado"] = prever(d, xs, True)
    return pd.DataFrame({k: medir(y, p, ref) for k, p in v.items()}).T


def main() -> int:
    d = dados()
    t = avaliar(d)
    nivel = np.exp(d)
    anos = (2005, 2010, 2012, 2014, 2016, 2018, 2020, 2022, 2025)
    linhas = [f"| | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
    for k, nome in {
        "utilizacao": "utilização",
        "demanda": "demanda dos principais derivados / capacidade",
        "preco": "diesel: preço do produtor / importação",
    }.items():
        linhas.append(f"| {nome} | {' | '.join(_n(nivel.loc[a, k], 2) for a in anos)} |")
    coef = ["| regra | até 2012 | até 2016 | até 2020 | até 2025 |", "|---|---:|---:|---:|---:|"]
    for nome, xs in REGRAS.items():
        v = ["; ".join(_n(x, 2) for x in estimar(d, xs, b)) for b in (2012, 2016, 2020, FIM)]
        coef.append(f"| {nome} | {' | '.join(v)} |")
    txt = f"""# Utilização das refinarias (gerado)

Gerado por `scripts/avaliar_refino.py`. De cada ano de partida ({PARTIDAS[0]} a {PARTIDAS[-1]}),
projeta a utilização das refinarias que o LFMM-BR otimiza até {FIM}, com os motores realizados. RMSE
relativo ao passeio aleatório (PA) e ao AR(1) no nível (AR); entre parênteses, o p-valor do
Diebold-Mariano (perda quadrática, Newey-West). Com 8 anos de horizonte sobram 8 previsões, que se
sobrepõem: esses p-valores dizem pouco.

O modelo mantém a utilização do ano base, que é o próprio passeio aleatório.

## Séries

{chr(10).join(linhas)}

- **Utilização:** carga (petróleo e outras cargas) sobre a capacidade nominal da ANP, com a Rnest
  limitada pela licença ambiental.
- **Demanda:** consumo aparente de gasolina A, diesel A, QAV, GLP, nafta e óleo combustível. Inclui
  a produção das próprias refinarias, então o erro de estoque aparece dos dois lados e favorece um
  pouco a regra.
- **Preço:** preço dos produtores e importadores de diesel (com Cide e PIS/Cofins) sobre o preço
  médio de importação em reais.

## Coeficientes

Mínimos quadrados em primeiras diferenças dos logs, desde {INICIO}.

{chr(10).join(coef)}

## Origem móvel

{_tabela(t)}
"""
    (RAIZ / "docs/estimacao/utilizacao_refino.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
