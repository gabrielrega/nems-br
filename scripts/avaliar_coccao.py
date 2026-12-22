"""GLP, lenha e gás das casas por origem móvel (fase 5), contra passeio aleatório e AR(1).

De cada ano de partida b (2010 a 2024), projeta o consumo até 2025 com população, domicílios, renda
e preço do GLP realizados e compara com o BEN. As elasticidades-preço são as do modelo (DEM-9). A
elasticidade-renda da lenha é estimada com a amostra toda ou só com os anos até b. "Tendência"
troca a renda por uma reta no tempo. "Resíduo" calcula a lenha como a EPE descreve: energia útil
para cozinhar por habitante constante, menos o que o GLP e o gás entregam.

Grava docs/estimacao/coccao_residencial.md.

    python scripts/avaliar_coccao.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import PARTIDAS, _ar1, _tabela, medir  # noqa: E402
from calibrar_demandas import ELASTICIDADES_PRECO, INICIO_COCCAO, _ben_grupos  # noqa: E402

from nemsbr.demanda import edificios as ed  # noqa: E402

FIM = 2025
ETA = {g: ELASTICIDADES_PRECO[("residencial", g)]["glp"] for g in ("glp", "lenha")}
RENDIMENTO = {"glp": 0.5, "gas_natural": 0.5, "lenha": 0.1}  # fogões; hipótese do teste


def dados() -> pd.DataFrame:
    """Logs do consumo total (10³ tep) e dos motores, 2001–2025."""
    ben_g = _ben_grupos(pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet"))
    p = ed.painel(RAIZ, ben_g, FIM)
    d = p[["populacao", "domicilios", "pib_per_capita", "preco_glp"]]
    d = np.log(d.join(ben_g["residencial"][["glp", "lenha", "gas_natural"]]).loc[2001:FIM])
    d["tempo"] = (d.index - FIM).astype(float)
    return d


def prever(d: pd.DataFrame, g: str, escala: str, coef: dict[str, float]) -> dict[int, pd.Series]:
    v = d[escala] + sum((c * d[k] for k, c in coef.items()), 0.0 * d[escala])
    return {b: (d[g][b] + v - v[b]).loc[b + 1 : FIM] for b in PARTIDAS}


def elasticidade_lenha(d: pd.DataFrame, x: str, fim: int = FIM) -> float:
    y = d["lenha"] - d["populacao"] - ETA["lenha"] * d["preco_glp"]
    return ed.estimar(y, d[x], INICIO_COCCAO, fim)["coef"]


def lenha_estimada(d: pd.DataFrame, x: str, recursivo: bool) -> dict[int, pd.Series]:
    out, cheio = {}, elasticidade_lenha(d, x)
    for b in PARTIDAS:
        c = elasticidade_lenha(d, x, b) if recursivo else cheio
        out[b] = prever(d, "lenha", "populacao", {x: c, "preco_glp": ETA["lenha"]})[b]
    return out


def lenha_residual(d: pd.DataFrame) -> dict[int, pd.Series]:
    """Com o GLP realizado."""
    n = np.exp(d)
    gas = RENDIMENTO["glp"] * n["glp"] + RENDIMENTO["gas_natural"] * n["gas_natural"]
    util = (gas + RENDIMENTO["lenha"] * n["lenha"]) / n["populacao"]
    return {
        b: np.log((util[b] * n["populacao"] - gas) / RENDIMENTO["lenha"]).loc[b + 1 : FIM]
        for b in PARTIDAS
    }


def avaliar(d: pd.DataFrame) -> dict[str, pd.DataFrame]:
    preco = {g: {"preco_glp": ETA[g]} for g in ETA}
    versoes = {
        "glp": {
            "por domicílio (antes)": prever(d, "glp", "domicilios", preco["glp"]),
            "por habitante (adotada)": prever(d, "glp", "populacao", preco["glp"]),
        },
        "lenha": {
            "por domicílio (antes)": prever(d, "lenha", "domicilios", preco["lenha"]),
            "por habitante": prever(d, "lenha", "populacao", preco["lenha"]),
            "por habitante e renda, amostra toda (adotada)": lenha_estimada(
                d, "pib_per_capita", False
            ),
            "por habitante e renda, só o passado": lenha_estimada(d, "pib_per_capita", True),
            "por habitante e tendência, amostra toda": lenha_estimada(d, "tempo", False),
            "por habitante e tendência, só o passado": lenha_estimada(d, "tempo", True),
            "resíduo do GLP e do gás realizados": lenha_residual(d),
        },
        "gas_natural": {
            "por domicílio (mantida)": prever(d, "gas_natural", "domicilios", {}),
            "por habitante": prever(d, "gas_natural", "populacao", {}),
        },
    }
    out = {}
    for g, v in versoes.items():
        y = d[g]
        rw = {b: pd.Series(y[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS}
        ref = {"rw": rw, "ar": {b: _ar1(y, b) for b in PARTIDAS}}
        v = {"passeio aleatório": ref["rw"], "AR(1)": ref["ar"], **v}
        out[g] = pd.DataFrame({k: medir(y, p, ref) for k, p in v.items()}).T
    return out


def _n(x: float, casas: int = 2) -> str:
    return f"{x:.{casas}f}".replace(".", ",")


def main() -> int:
    d = dados()
    tab = avaliar(d)
    y = d["lenha"] - d["populacao"] - ETA["lenha"] * d["preco_glp"]
    dif = ed.estimar(y, d["pib_per_capita"], INICIO_COCCAO, FIM, diferencas=True)
    pc = np.exp(d.sub(d["populacao"], axis=0))[["glp", "lenha"]]
    pc = pc.join(np.exp(d[["pib_per_capita", "preco_glp"]]))
    pc["moradores"] = np.exp(d["populacao"] - d["domicilios"])
    pc = pc / pc.loc[2010]
    anos = (2002, 2006, 2010, 2014, 2018, 2021, 2025)
    niveis = [f"| 2010 = 1 | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
    for k, nome in {
        "glp": "GLP por habitante",
        "lenha": "lenha por habitante",
        "pib_per_capita": "PIB per capita",
        "preco_glp": "preço real do GLP",
        "moradores": "moradores por domicílio",
    }.items():
        niveis.append(f"| {nome} | {' | '.join(_n(pc.loc[a, k]) for a in anos)} |")
    pnad = pd.read_parquet(RAIZ / "dados/base/edificios/domicilios_lenha.parquet")
    pnad = pnad.set_index("ano")["domicilios_pct"]
    ben = np.exp(d["lenha"] - d["domicilios"]).reindex(pnad.index)
    corr = float(np.log(pnad).corr(np.log(ben)))
    p_txt = [f"| | {' | '.join(map(str, pnad.index))} |", "|---|" + "---:|" * len(pnad)]
    p_txt.append(
        f"| domicílios que usam lenha ou carvão (%) | {' | '.join(_n(v, 1) for v in pnad)} |"
    )
    b16 = ben / ben.iloc[0] * pnad.iloc[0]
    p_txt.append(
        f"| BEN, lenha por domicílio, na escala de {pnad.index[0]} | "
        f"{' | '.join(_n(v, 1) for v in b16)} |"
    )
    txt = f"""# Cocção nas casas: GLP e lenha (gerado)

Gerado por `scripts/avaliar_coccao.py`. De cada ano de partida ({PARTIDAS[0]} a {PARTIDAS[-1]}),
projeta o consumo até {FIM} com os motores realizados. RMSE relativo ao passeio aleatório (PA) e ao
AR(1) da taxa de crescimento (AR); entre parênteses, o p-valor do Diebold-Mariano (perda
quadrática, Newey-West). Elasticidades ao preço do GLP fixas nas do modelo: GLP {_n(ETA["glp"])},
lenha {_n(ETA["lenha"])}. "Lenha" inclui o carvão vegetal.

## O que os dados medem

{chr(10).join(niveis)}

- Cozinha-se para pessoas, não para casas. As famílias encolheram, e o GLP por domicílio caiu sem
  que o consumo por habitante mudasse muito.
- **A lenha do BEN é uma estimativa.** Segundo a EPE (Nota Técnica DEA-SEE 016/2021), o balanço
  supõe estável a energia útil para cozinhar por habitante e obtém a lenha por correlação com o GLP
  e o gás natural, com apoio em dados do IBGE. O erro da lenha mede a distância a essa estimativa, e
  GLP e lenha não são evidências independentes.

## GLP

{_tabela(tab["glp"])}

A versão adotada não tem coeficiente estimado: muda só a escala.

## Lenha e carvão vegetal

{_tabela(tab["lenha"])}

Elasticidade-renda com a amostra toda: {_n(elasticidade_lenha(d, "pib_per_capita"))} em níveis. Em
primeiras diferenças é {_n(dif["coef"])} (erro-padrão {_n(dif["ep"])}):
a resposta em um ano é menor.

## Gás natural

{_tabela(tab["gas_natural"])}

Depende da rede de distribuição, não do tamanho da família: fica por domicílio.

## Conferência com a PNAD Contínua

{chr(10).join(p_txt)}

Correlação dos logs: {_n(corr)}, em {len(pnad)} anos. As duas séries sobem até 2018 e caem depois. A
EPE pode usar a própria PNAD no balanço, então a conferência é parcial.
"""
    (RAIZ / "docs/estimacao/coccao_residencial.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
