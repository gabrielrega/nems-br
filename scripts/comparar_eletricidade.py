"""Teste retroativo do despacho (fase 5, etapa 3) contra o ONS e o passeio aleatório.

Roda o EMM-BR desde o ano base com a carga e a capacidade realizadas, em quatro versões que
trocam uma coisa por vez (ver VERSOES). Grava docs/comparacao/retro<ano>_eletricidade.md.

    python scripts/calibrar_retro_eletricidade.py --ano-base 2010
    python scripts/comparar_eletricidade.py --ano-base 2010
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from comparar_refino import _n, _p  # noqa: E402

from nemsbr.retro import eletricidade as el  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

FIM = 2025
VERSOES = {
    "modelo": {},
    "renováveis observadas": {"renovaveis": "geracao"},
    "e reservatórios observados": {"renovaveis": "geracao", "armazenamento": "realizado"},
    "renováveis observadas, afluência média": {"renovaveis": "geracao", "hidrologia": "mlt"},
}
FONTES = {
    "hidro": "hidráulica",
    "gas": "gás",
    "carvao": "carvão",
    "oleo": "óleo",
    "nuclear": "nuclear",
    "biomassa": "biomassa",
    "eolica": "eólica",
    "solar": "solar",
}


def rodar(
    ano_base: int, config: str, entradas: dict | None = None, destino: Path | None = None
) -> tuple[Path, pd.DataFrame]:
    r = Rodada(
        f"config/rodadas/{config}.yaml", RAIZ, {"retro_ano_base": ano_base, **(entradas or {})}
    )
    r.anos = list(range(ano_base, FIM + 1))
    pasta = r.executar(destino) if destino else r.executar()
    if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
        raise SystemExit(f"rodada {pasta.name} não convergiu")
    return pasta, pd.read_parquet(pasta / "estado.parquet")


def geracao(estado: pd.DataFrame) -> pd.DataFrame:
    """Geração do SIN por fonte, com `despachaveis`, o CMO e o armazenamento final."""
    e = estado[estado.regiao == "BR"]
    t = e[e.variavel == "eletricidade_geracao"].pivot(index="ano", columns="setor", values="valor")
    for nome, var in (("cmo", "eletricidade_cmo"), ("armazenamento", "eletricidade_armazenamento")):
        t[nome] = e[e.variavel == var].set_index("ano").valor
    return t.assign(despachaveis=t.gas + t.carvao + t.oleo)


def realizado() -> pd.DataFrame:
    m = el.ler(RAIZ)[0]
    ipca = pd.read_parquet(RAIZ / "dados/base/ibge/ipca_mensal.parquet")
    t = el.anual(m)
    t["cmo"] = el.cmo(m, h.deflator(ipca, FIM))
    t["armazenamento"] = el.armazenamento_final(m)
    return t.assign(despachaveis=t.gas + t.carvao + t.oleo)


def erro(x: pd.Series, y: pd.Series, ab: int) -> float:
    """Erro absoluto médio depois do ano base, % da média do realizado."""
    x, y = x.loc[ab + 1 : FIM], y.loc[ab + 1 : FIM]
    return 100 * (x - y).abs().mean() / y.mean()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base
    y = realizado()
    pastas, t = {}, {}
    for nome, entradas in VERSOES.items():
        pasta, estado = rodar(ab, "retro2010_eletricidade", entradas)
        pastas[nome], t[nome] = pasta.name, geracao(estado)
    fontes = {**FONTES, "despachaveis": "gás, carvão e óleo"}
    L = [
        f"# Teste retroativo do despacho desde {ab} (fase 5, etapa 3)",
        "",
        "Gerado por `scripts/comparar_eletricidade.py`. Leitura em `docs/retro.md`.",
        "",
        f"EMM-BR calibrado em {ab} (ONS) e rodado até {FIM} com a carga, a capacidade e a "
        "afluência realizadas. Cada versão troca uma coisa por vez: a geração de eólica, solar e "
        "biomassa pela observada; o nível dos reservatórios no começo e no fim do ano pelo "
        f"observado; e, por fim, a afluência realizada pela média de longo termo de {ab}, "
        f"que é o padrão da projeção. Erro médio: erro absoluto médio de {ab + 1} a "
        f"{FIM} sobre a média do realizado. Passeio aleatório: o valor de {ab} mantido.",
        "",
        "Rodadas: " + "; ".join(f"{n} `{p}`" for n, p in pastas.items()) + ".",
        "",
        "## Erro médio da geração",
        "",
        f"| fonte (GW médios) | {ab} | {FIM} | {' | '.join(VERSOES)} | passeio aleatório |",
        "|---|" + "---:|" * (len(VERSOES) + 3),
    ]
    for f, nome in fontes.items():
        rw = pd.Series(y[f][ab], index=y.index)
        cel = " | ".join(_p(erro(x[f], y[f], ab)) for x in t.values())
        L.append(
            f"| {nome} | {_n(y[f][ab] / 1e3, 1)} | {_n(y[f][FIM] / 1e3, 1)} | {cel} | "
            f"{_p(erro(rw, y[f], ab))} |"
        )
    L += [
        "",
        "Na solar, a base é nula: o passeio aleatório é zero e erra 100%.",
        "",
        "## Trajetórias",
        "",
    ]
    anos = [a for a in range(ab, FIM + 1) if a in (2010, 2012, 2014, 2015, 2017, 2019) or a >= 2021]
    for f, rot, div, casas in (
        ("hidro", "geração hidráulica, GW médios", 1e3, 1),
        ("despachaveis", "gás, carvão e óleo, GW médios", 1e3, 1),
        ("armazenamento", "armazenamento em 31/12, GW mês", 1e3, 0),
        ("cmo", "CMO, R$ de 2025/MWh", 1, 0),
    ):
        L += [f"| {rot} | {' | '.join(map(str, anos))} |", "|---|" + "---:|" * len(anos)]
        for nome, x in {"realizado": y, **t}.items():
            cel = " | ".join(_n(max(x[f][a], 0.0) / div, casas) for a in anos)
            L.append(f"| {nome} | {cel} |")
        L.append("")
    (RAIZ / f"docs/comparacao/retro{ab}_eletricidade.md").write_text("\n".join(L), "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
