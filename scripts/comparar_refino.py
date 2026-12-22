"""Teste retroativo do refino (fase 5, etapa 3) contra a ANP e o passeio aleatório.

Roda três versões desde o ano base: refino isolado (demanda de derivados realizada) com a utilização
do ano base, refino isolado com a utilização observada e a rodada integrada (demanda e preços do
modelo, utilização do ano base). Grava docs/comparacao/retro<ano>_refino.md.

    python scripts/calibrar_retro.py --ano-base 2010
    python scripts/calibrar_retro_oferta.py --ano-base 2010
    python scripts/comparar_refino.py --ano-base 2010
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_demandas import _ben_grupos  # noqa: E402

from nemsbr.retro import comparacao as cmp  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

FIM = 2025
RODADAS = {  # versão: (rótulo, configuração, utilização)
    "fixa": ("utilização do ano base", "retro2010_refino", "fixa"),
    "realizada": ("utilização observada", "retro2010_refino", "realizada"),
    "integrada": ("integrada", "retro2010_oferta", "fixa"),
}
PRODUTOS = {
    "oleo_diesel": "diesel A",
    "gasolina_a": "gasolina A",
    "oleo_combustivel": "óleo combustível",
    "glp": "GLP",
    "nafta": "nafta",
    "querosene_de_aviacao": "QAV",
    "coque": "coque",
    "asfalto": "asfalto",
}


def rodar(ano_base: int, versao: str, destino: Path | None = None) -> tuple[Path, pd.DataFrame]:
    _, config, utilizacao = RODADAS[versao]
    entradas = {"retro_ano_base": ano_base, "utilizacao": utilizacao}
    r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, entradas)
    r.anos = list(range(ano_base, FIM + 1))
    pasta = r.executar(destino) if destino else r.executar()
    if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
        raise SystemExit(f"rodada {pasta.name} não convergiu")
    return pasta, pd.read_parquet(pasta / "estado.parquet")


def _n(x: float, casas: int = 0) -> str:
    return "–" if x != x else f"{x:.{casas}f}".replace(".", ",")


def _p(x: float) -> str:
    return "–" if x != x else f"{x:.1f}%".replace(".", ",")


def consumo_energetico(estado: pd.DataFrame, ab: int) -> pd.Series:
    """Erros (%) do setor energético e do consumo coberto na rodada integrada, contra o BEN."""
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    vendas = h.volumes_regionais(
        pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet"),
        {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()},
    )
    cal = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_demandas_{ab}_nenhuma.yaml").read_text("utf-8")
    )
    m = cmp.metricas(cmp.series(estado, _ben_grupos(ben), ben, cal, vendas), ab)
    m = m[m.nivel.isin(["agregado", "setor"])]
    return m.set_index("rotulo")[["mape", "erro_ultimo"]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base

    refinarias = of.refinarias_modelo(RAIZ)
    obs = of.realizado(of.ler_dados(RAIZ), refinarias, list(range(ab, FIM + 1)))
    pastas, comp, err = {}, {}, {}
    for v in RODADAS:
        pasta, estado = rodar(ab, v)
        comp[v] = of.comparar(estado, obs)
        comp[v].to_parquet(pasta / "comparacao_refino.parquet", index=False)
        err[v], pastas[v] = of.erros(comp[v], ab), pasta.name
    consumo = consumo_energetico(estado, ab)  # a última rodada é a integrada
    base = comp["fixa"][comp["fixa"].ano == ab]
    dif = (base.modelo - base.observado).abs().max()

    linhas = [
        f"# Teste retroativo do refino desde {ab} (fase 5, etapa 3)",
        "",
        "Gerado por `scripts/comparar_refino.py`. Leitura em `docs/retro.md`.",
        "",
        f"LFMM-BR calibrado em {ab} e rodado até {FIM} com a capacidade por refinaria, a fração de "
        "petróleo nacional e a produção de petróleo realizadas. Três versões: refino isolado, com "
        f"a demanda de derivados realizada e a utilização de {ab}; o mesmo com a utilização "
        "observada; e integrada, com a demanda e os preços do modelo. Erro médio: erro absoluto "
        f"médio de {ab + 1} a {FIM} sobre a média do realizado. Passeio aleatório: o valor de {ab} "
        "mantido.",
        "",
        "Rodadas: " + "; ".join(f"{RODADAS[v][0]} `{p}`" for v, p in pastas.items()) + ".",
        "",
        f"Maior diferença no ano base: {_n(dif, 2)} (mil b/d ou mil m³, conforme a série).",
        "",
    ]
    cab = " | ".join(RODADAS[v][0] for v in RODADAS)

    def tabela(titulo: str, coluna: str, series: dict, nota: str = "") -> None:
        fmt = _p if coluna == "pct" else lambda x: _n(x, 1)
        linhas.extend([f"## {titulo}", ""])
        if nota:
            linhas.extend([nota, ""])
        linhas.append(f"| série | {ab} | {FIM} | {cab} | passeio aleatório |")
        linhas.append("|---|" + "---:|" * (len(RODADAS) + 3))
        for chave, nome in series.items():
            r = {v: err[v].loc[chave] for v in RODADAS}
            x = r["fixa"]
            cel = " | ".join(fmt(r[v][coluna]) for v in RODADAS)
            linhas.append(
                f"| {nome} | {_n(x.observado_base)} | {_n(x.observado_ultimo)} | {cel} | "
                f"{fmt(x[coluna + '_rw'])} |"
            )
        linhas.append("")

    tabela(
        "Carga das refinarias",
        "pct",
        {
            ("refino_carga", "total"): "total",
            ("refino_carga", "petroleo_nacional"): "petróleo nacional",
            ("refino_carga", "petroleo_importado"): "petróleo importado",
            **{("refino_carga", r): r.capitalize() for r in refinarias if r != "ssoil"},
        },
        "Níveis em mil b/d. Só as refinarias que o modelo otimiza.",
    )
    tabela(
        "Produção de derivados",
        "pct",
        {("refino_producao", p): n for p, n in PRODUTOS.items()},
        "Níveis em mil m³ por ano, com os outros produtores.",
    )
    tabela(
        "Demanda de derivados",
        "pct",
        {("derivados_demanda", p): PRODUTOS[p] for p in ("oleo_diesel", "gasolina_a", "glp")},
        "Consumo aparente, mil m³ por ano. No refino isolado, o erro da gasolina e do diesel vem "
        "do resíduo fixo entre as vendas e o consumo aparente.",
    )
    tabela(
        "Importação líquida",
        "mae",
        {
            **{("comercio_liquido", p): n for p, n in PRODUTOS.items()},
            ("comercio_liquido", "petroleo"): "petróleo",
        },
        "Importação menos exportação. Níveis e erros médios em mil b/d.",
    )
    anos = [a for a in (ab, 2012, 2014, 2016, 2018, 2020, 2022, 2024, FIM) if a >= ab]
    anos = list(dict.fromkeys(anos))
    linhas += ["## Trajetórias", "", "| mil b/d | " + " | ".join(map(str, anos)) + " |"]
    linhas.append("|---|" + "---:|" * len(anos))
    for chave, nome in {
        ("refino_carga", "total"): "carga total",
        ("comercio_liquido", "oleo_diesel"): "importação líquida de diesel",
        ("comercio_liquido", "gasolina_a"): "importação líquida de gasolina",
    }.items():
        for v, col, rot in (
            ("fixa", "observado", "realizado"),
            ("fixa", "modelo", RODADAS["fixa"][0]),
            ("realizada", "modelo", RODADAS["realizada"][0]),
            ("integrada", "modelo", RODADAS["integrada"][0]),
        ):
            g = comp[v].set_index(["variavel", "setor", "ano"])[col]
            linhas.append(f"| {nome}, {rot} | {' | '.join(_n(g[(*chave, a)]) for a in anos)} |")
    linhas += [
        "",
        "## Consumo na rodada integrada",
        "",
        "Contra o BEN, com a carga das refinarias do modelo no setor energético.",
        "",
        f"| série | erro médio | em {FIM} |",
        "|---|---:|---:|",
    ]
    for nome, r in consumo.iterrows():
        linhas.append(f"| {nome} | {_p(r.mape)} | {_p(r.erro_ultimo)} |")
    destino = RAIZ / f"docs/comparacao/retro{ab}_refino.md"
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
