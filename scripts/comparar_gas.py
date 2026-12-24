"""Teste retroativo do balanço de gás e da rodada completa (fase 5, etapa 3).

Roda o NGMM-BR isolado (gás disponível e demanda realizados) e a rodada completa, em que a
demanda de gás e a carga do SIN saem do modelo, com o gás disponível realizado e com o do HSM-
BR. Compara com o BEN, a ANP e o ONS. Grava docs/comparacao/retro<ano>_gas.md.

    python scripts/calibrar_retro_eletricidade.py --ano-base 2010
    python scripts/comparar_gas.py --ano-base 2010
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_eletricidade import erro, geracao, rodar  # noqa: E402
from comparar_eletricidade import realizado as realizado_eletrico  # noqa: E402
from comparar_refino import _n, _p, consumo_energetico  # noqa: E402

from nemsbr.retro import gas as rg  # noqa: E402

FIM = 2025
RODADAS = {
    "gás isolado": "retro2010_gas",
    "completa": "retro2010_completa",
    "completa, E&P do modelo": "retro2010_completa_ep",
}
SERIES = {
    "demanda": "demanda do mercado",
    "termico": "demanda térmica",
    "nao_termico": "demanda não térmica",
    "nacional": "oferta nacional",
    "importacao": "importação",
    "gasoduto": "importação por gasoduto",
    "gnl": "importação de GNL",
}


def realizado(ab: int) -> pd.DataFrame:
    def ler(nome: str) -> pd.DataFrame:
        return pd.read_parquet(RAIZ / "dados/base" / nome)

    return rg.balanco(
        ler("ben/ben_consolidado.parquet"),
        ler("anp/ep_nacional_mensal.parquet"),
        ler("anp/gas_importacao_anual.parquet"),
        list(range(ab, FIM + 1)),
    )


def balanco_modelo(estado: pd.DataFrame, base: pd.Series) -> pd.DataFrame:
    e = estado[estado.regiao == "BR"]
    t = e[e.variavel == "gas_oferta"].pivot(index="ano", columns="setor", values="valor")
    t["demanda"] = e[e.variavel == "gas_demanda"].set_index("ano").valor
    t["importacao"] = t.gasoduto + t.gnl
    if "eletricidade_geracao" in set(e.variavel):  # DEM-8
        g = geracao(estado).gas
        t["termico"] = base.termico * g / g.iloc[0]
        t["nao_termico"] = t.demanda - t.termico
    return t


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base
    y, ye = realizado(ab), realizado_eletrico()
    pastas, estados = {}, {}
    for nome, config in RODADAS.items():
        pasta, estados[nome] = rodar(ab, config)
        pastas[nome] = pasta.name
    t = {n: balanco_modelo(e, y.loc[ab]) for n, e in estados.items()}
    L = [
        f"# Teste retroativo do gás e da rodada completa desde {ab} (fase 5, etapa 3)",
        "",
        "Gerado por `scripts/comparar_gas.py`. Leitura em `docs/retro.md`.",
        "",
        f"NGMM-BR calibrado em {ab}. No gás isolado, o gás disponível (ANP) e a demanda (BEN) são "
        "os realizados, e sobram a fração absorvida nas UPGNs, fixa no ano base, e a ordem das "
        "importações. Na completa, a demanda e a carga do SIN saem do modelo, com a afluência e a "
        "geração de eólica, solar e biomassa observadas. Milhões de m³/d na energia por m³ do gás "
        "produzido. Erro médio: erro absoluto médio sobre a média do realizado. Passeio "
        f"aleatório: o valor de {ab} mantido.",
        "",
        "Rodadas: " + "; ".join(f"{n} `{p}`" for n, p in pastas.items()) + ".",
        "",
        "## Erro médio",
        "",
        f"| série | {ab} | {FIM} | {' | '.join(RODADAS)} | passeio aleatório |",
        "|---|" + "---:|" * (len(RODADAS) + 3),
    ]
    for s, rot in SERIES.items():
        rw = pd.Series(y[s][ab], index=y.index)
        cel = " | ".join(_p(erro(x[s], y[s], ab)) if s in x else "–" for x in t.values())
        L.append(
            f"| {rot} | {_n(y[s][ab], 1)} | {_n(y[s][FIM], 1)} | {cel} | {_p(erro(rw, y[s], ab))} |"
        )
    anos = [a for a in range(ab, FIM + 1) if a in (2010, 2012, 2014, 2015, 2017, 2019) or a >= 2021]
    L += ["", "## Trajetórias", ""]
    for s in ("demanda", "termico", "importacao", "nacional"):
        L += [f"| {SERIES[s]} | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
        for nome, x in {"realizado": y, **t}.items():
            if s in x:
                L.append(f"| {nome} | {' | '.join(_n(x[s][a], 1) for a in anos)} |")
        L.append("")
    completa = geracao(estados["completa"])
    L += [
        "## Carga e geração na rodada completa",
        "",
        f"| GW médios | {' | '.join(map(str, anos))} | erro médio |",
        "|---|" + "---:|" * (len(anos) + 1),
    ]
    for f, rot in (
        ("carga", "carga"),
        ("hidro", "hidráulica"),
        ("despachaveis", "gás, carvão e óleo"),
    ):
        L.append(f"| {rot}, realizado | {' | '.join(_n(ye[f][a] / 1e3, 1) for a in anos)} | |")
        L.append(
            f"| {rot}, modelo | {' | '.join(_n(completa[f][a] / 1e3, 1) for a in anos)} | "
            f"{_p(erro(completa[f], ye[f], ab))} |"
        )
    consumo = {n: consumo_energetico(estados[n], ab) for n in list(RODADAS)[1:]}
    L += [
        "",
        "## Consumo na rodada completa",
        "",
        f"| série | {' | '.join(consumo)} |",
        "|---|" + "---:|" * len(consumo),
    ]
    for nome in consumo["completa"].index:
        L.append(f"| {nome} | {' | '.join(_p(c.mape[nome]) for c in consumo.values())} |")
    (RAIZ / f"docs/comparacao/retro{ab}_gas.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
