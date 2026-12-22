"""Equações de preço da projeção por origem móvel (fase 5, etapa 2), contra os benchmarks.

De cada ano de partida b (2010 a 2024), projeta o preço real ao consumidor até 2025 com Brent,
câmbio, misturas e oferta de etanol realizados e compara com a ANP, com o passeio
aleatório e com o AR(1). Também separa o preço da
gasolina e do diesel em refinaria e resto da cadeia, com os preços dos produtores.

Grava docs/estimacao/precos_consumidor.md.

    python scripts/avaliar_precos.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import PARTIDAS, _ar1, _tabela, medir  # noqa: E402

from nemsbr.retro import historico as h  # noqa: E402
from nemsbr.tdm.constantes import LITROS_POR_BARRIL, TEP_M3  # noqa: E402

FIM = 2025
INICIO = 2002
GJ_POR_BBL_GLP = 4.078245  # como em scripts/calibrar_precos.py
EPS_ETANOL = 0.75  # elasticidade da oferta, ETN-1
PRODUTO_IEM = {"gasolina": "gasolina_a", "diesel": "oleo_diesel"}


def _ler(nome: str) -> pd.DataFrame:
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def dados() -> pd.DataFrame:
    """Preços em R$ de 2025 (R$/l; GLP em R$/GJ) e motores, 2002–2025. `imp_*` é a paridade com a
    razão de importação (`k`) de cada ano; `brent_brl` é o Brent em R$ de 2025 por litro."""
    ipca, ben = _ler("ibge/ipca_mensal.parquet"), _ler("ben/ben_consolidado.parquet")
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    f2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    pc = h.precos_consumidor_reais(
        _ler("anp/precos_uf_mensal.parquet"),
        _ler("anp/vendas_uf_mensal.parquet"),
        ipca,
        {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()},
        FIM,
    )
    pc = pc[pc.regiao == "BR"].pivot(index="ano", columns="produto", values="preco")
    d = pd.DataFrame(index=range(INICIO, FIM + 1))
    d["gasolina"], d["etanol"], d["diesel"] = pc.gasolina_c, pc.etanol_hidratado, pc.diesel_b
    d["glp"] = h.precos_glp_gnv_reais(_ler("anp/precos_glp_gnv_mensal.parquet"), ipca, FIM)["glp"]
    prod = _ler("precos/produtor_anual.parquet").pivot(
        index="ano", columns="produto", values="preco"
    )
    prod = prod.mul(h.deflator(ipca, FIM), axis=0)
    d["ref_gasolina"], d["ref_diesel"] = prod.gasolina_a, prod.oleo_diesel
    d["biodiesel"] = prod.biodiesel
    brent = _ler("eia/brent_historico.parquet").set_index("ano")["valor"]
    fx = h.cambio_real(_ler("bcb/cambio_mensal.parquet"), ipca, FIM)
    d["brent_brl"] = brent * fx / LITROS_POR_BARRIL
    comercio = _ler("anp/comercio_exterior_anual.parquet")
    for p in ("gasolina_a", "oleo_diesel", "glp"):
        d[f"k_{p}"] = pd.Series(
            {a: h.razao_importacao(comercio, brent, p, a) for a in range(PARTIDAS[0], FIM + 1)}
        )
    anos = list(range(2008, FIM + 1))
    d["m"] = h.mistura_anidro_anual(anos)
    d["b"] = h.mistura_biodiesel_ben(ben, f2["fatores_ben"], anos)
    x = ben[ben.fonte == "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO"]
    d["demanda_etanol"] = (
        x[x.conta == "CONSUMO FINAL"].set_index("ano")["valor"] / TEP_M3["etanol_hidratado"]
    )
    return d


def estimar_repasse(d: pd.DataFrame, p: str, ini: int, fim: int) -> dict[str, float]:
    """MQO: refinaria(t) = c + λ·refinaria(t−1) + β·paridade(t), com o `k` de 2025."""
    y, q = d[f"ref_{p}"], d.brent_brl * d[f"k_{PRODUTO_IEM[p]}"][FIM]
    a = np.arange(max(ini, INICIO + 1), fim + 1)
    x = np.c_[np.ones(len(a)), y[a - 1], q[a]]
    c = np.linalg.lstsq(x, y[a].to_numpy(), rcond=None)[0]
    r = y[a].to_numpy() - x @ c
    ep = np.sqrt(np.diag(np.linalg.inv(x.T @ x)) * (r @ r) / (len(a) - 3))
    return {"lambda": c[1], "beta": c[2], "ep": ep[2], "longo": c[2] / (1 - c[1]), "n": len(a)}


def _log(s: dict[int, pd.Series]) -> dict[int, pd.Series]:
    return {b: np.log(v.loc[b + 1 : FIM]) for b, v in s.items()}


def prever_paridade(d: pd.DataFrame, p: str, repasse: float = 1.0, biodiesel=None) -> dict:
    """PRC-1 e PRC-3 (e PRE-4 no GLP): componente fixo do ano de partida mais a paridade. Com
    `biodiesel` (R$/l), soma o custo do biodiesel na mistura."""
    out = {}
    for b in PARTIDAS:
        if p == "glp":
            v = d.brent_brl * d.k_glp[b] * LITROS_POR_BARRIL / GJ_POR_BBL_GLP * repasse
        else:
            par = d.brent_brl * d[f"k_{PRODUTO_IEM[p]}"][b] * repasse
            v = (1 - d.m) * par + d.m * d.etanol if p == "gasolina" else (1 - d.b) * par
            if repasse != 1:  # o resto do preço na refinaria fica no valor da partida
                resto = d[f"ref_{p}"][b] - par[b]
                v = v + (1 - (d.m if p == "gasolina" else d.b)) * resto
            if biodiesel is not None:
                v = v + d.b * biodiesel
        out[b] = d[p][b] + v - v[b]
    return _log(out)


def prever_ajuste(d: pd.DataFrame, p: str, recursivo: bool) -> dict:
    """Ajuste parcial da refinaria à paridade; o resto da cadeia fica no valor da partida."""
    out, q = {}, d.brent_brl * d[f"k_{PRODUTO_IEM[p]}"][FIM]
    mist = d.m if p == "gasolina" else d.b
    for b in PARTIDAS:
        c = estimar_repasse(d, p, INICIO, b if recursivo else FIM)
        ref, dev = {b: d[f"ref_{p}"][b]}, 0.0
        for a in range(b + 1, FIM + 1):
            dev = c["lambda"] * dev + c["beta"] * (q[a] - q[b])
            ref[a] = ref[b] + dev
        v = (1 - mist) * pd.Series(ref) + (d.m * d.etanol if p == "gasolina" else 0.0)
        out[b] = d[p][b] + v - v[b]
    return _log(out)


def prever_etanol(d: pd.DataFrame, eps: float) -> dict:
    """ETN-1 com a demanda realizada."""
    of = _ler("precos/oferta_etanol.parquet").set_index("ano")
    out = {}
    for b in PARTIDAS:
        s = h.indice_oferta_etanol(of, b)
        out[b] = d.etanol[b] * (d.demanda_etanol / d.demanda_etanol[b] / s) ** (1 / eps)
    return _log(out)


def avaliar(d: pd.DataFrame) -> dict[str, pd.DataFrame]:
    bio = float(d.biodiesel[FIM])
    versoes = {
        "gasolina": {
            "repasse integral (modelo)": prever_paridade(d, "gasolina"),
            "metade do repasse": prever_paridade(d, "gasolina", 0.5),
            "ajuste parcial, amostra toda": prever_ajuste(d, "gasolina", False),
            "ajuste parcial, só o passado": prever_ajuste(d, "gasolina", True),
        },
        "diesel": {
            "repasse integral (modelo)": prever_paridade(d, "diesel"),
            "repasse integral, com o custo do biodiesel": prever_paridade(
                d, "diesel", biodiesel=bio
            ),
            "metade do repasse": prever_paridade(d, "diesel", 0.5),
            "ajuste parcial, amostra toda": prever_ajuste(d, "diesel", False),
            "ajuste parcial, só o passado": prever_ajuste(d, "diesel", True),
        },
        "glp": {
            "repasse integral (modelo)": prever_paridade(d, "glp"),
            "metade do repasse": prever_paridade(d, "glp", 0.5),
        },
        "etanol": {
            "elasticidade 0,75 (modelo)": prever_etanol(d, EPS_ETANOL),
            "elasticidade 1,5": prever_etanol(d, 1.5),
            "elasticidade 3": prever_etanol(d, 3.0),
            "razão fixa com a gasolina realizada": _log(
                {b: d.gasolina * d.etanol[b] / d.gasolina[b] for b in PARTIDAS}
            ),
        },
    }
    out = {}
    for p, v in versoes.items():
        y = np.log(d[p])
        ref = {
            "rw": {b: pd.Series(y[b], index=range(b + 1, FIM + 1)) for b in PARTIDAS},
            "ar": {b: _ar1(y, b) for b in PARTIDAS},
        }
        v = {"passeio aleatório": ref["rw"], "AR(1)": ref["ar"], **v}
        out[p] = pd.DataFrame({k: medir(y, x, ref) for k, x in v.items()}).T
    return out


def _n(x: float, casas: int = 2) -> str:
    return "–" if pd.isna(x) else f"{x:.{casas}f}".replace(".", ",")


def main() -> int:
    d = dados()
    tab = avaliar(d)
    anos = (2010, 2012, 2014, 2016, 2018, 2020, 2022, 2024, FIM)
    x = pd.DataFrame(
        {
            "gasolina A na refinaria": d.ref_gasolina,
            "paridade da gasolina A": d.brent_brl * d.k_gasolina_a[FIM],
            "resto do preço da gasolina C": d.gasolina
            - (1 - d.m) * d.ref_gasolina
            - d.m * d.etanol,
            "diesel A na refinaria": d.ref_diesel,
            "paridade do diesel A": d.brent_brl * d.k_oleo_diesel[FIM],
            "resto do preço do diesel B": d.diesel - (1 - d.b) * d.ref_diesel,
            "biodiesel no diesel B (fração)": d.b,
        }
    )
    dec = [f"| R$ de {FIM}/l | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
    dec += [f"| {k} | {' | '.join(_n(x.loc[a, k]) for a in anos)} |" for k in x]
    rep = [
        "| produto | amostra | λ | β (erro-padrão) | longo prazo |",
        "|---|---|---:|---:|---:|",
    ]
    for p in PRODUTO_IEM:
        for ini, fim in ((2003, FIM), (2003, 2016), (2017, FIM)):
            c = estimar_repasse(d, p, ini, fim)
            rep.append(
                f"| {p} | {ini}–{fim} | {_n(c['lambda'])} | {_n(c['beta'])} ({_n(c['ep'])}) | "
                f"{_n(c['longo'])} |"
            )
    txt = f"""# Preços ao consumidor: equações da projeção (gerado)

Gerado por `scripts/avaliar_precos.py`. De cada ano de partida ({PARTIDAS[0]} a {PARTIDAS[-1]}),
projeta o preço real até {FIM} com Brent, câmbio, misturas e oferta de etanol realizados. RMSE
relativo ao passeio aleatório (PA) e ao AR(1) da taxa de crescimento (AR); entre parênteses, o
p-valor do Diebold-Mariano (perda quadrática, Newey-West).

## Onde está o preço

{chr(10).join(dec)}

Refinaria: preço dos produtores e importadores (ANP), com Cide e PIS/Cofins e sem ICMS.
Paridade: Brent em reais vezes a razão de importação de {FIM}. O resto soma ICMS,
margens, frete e, no diesel, o biodiesel.

## Repasse da paridade à refinaria

refinaria(t) = c + λ · refinaria(t−1) + β · paridade(t), dados anuais. Os tributos federais estão no
preço da refinaria e mudaram várias vezes; não foram separados.

{chr(10).join(rep)}

## Gasolina C

Com o preço realizado do etanol na mistura.

{_tabela(tab["gasolina"])}

## Diesel B

O custo do biodiesel usa o preço de {FIM} (R$ {_n(d.biodiesel[FIM])}/l, ANP) em todos os anos:
não há série da ANP antes de 2022.

{_tabela(tab["diesel"])}

## GLP

{_tabela(tab["glp"])}

## Etanol hidratado

Equação do mercado (ETN-1) com a demanda realizada. Oferta: ATR da safra com a divisão entre açúcar
e etanol do ano de partida, mais o milho, menos a exportação líquida.

{_tabela(tab["etanol"])}

A última linha não é uma previsão do modelo: usa o preço realizado da gasolina.
"""
    (RAIZ / "docs/estimacao/precos_consumidor.md").write_text(txt, encoding="utf-8")
    print(txt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
