"""Teste retroativo com preços endógenos (fase 5, etapa 2).

Roda a demanda com os preços realizados (etapa 1) e com os preços calculados pelos módulos da
projeção, e compara: os preços com os da ANP e com o passeio aleatório (preço do ano base mantido),
e o consumo das duas rodadas com o BEN. Grava docs/comparacao/retro<ano>_precos.md.

    python scripts/calibrar_retro.py --ano-base 2010
    python scripts/comparar_precos.py --ano-base 2010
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
from comparar_retro import CONFIG, _abs, _pct, rodar  # noqa: E402

from nemsbr.retro import comparacao as cmp  # noqa: E402
from nemsbr.retro import historico as h  # noqa: E402

CONFIG_PRECOS = "config/rodadas/retro2010_precos.yaml"
FIM = 2025


def _preco(x: float) -> str:
    return f"{x:.2f}".replace(".", ",")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ano-base", type=int, default=2010)
    ab = ap.parse_args().ano_base

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    vendas = h.volumes_regionais(
        pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet"),
        {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()},
    )
    f2 = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_fase2_{ab}.yaml").read_text("utf-8")
    )
    motores = pd.read_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_nenhuma.parquet")

    met, pastas = {}, {}
    for nome, config in {"realizados": CONFIG, "endogenos": CONFIG_PRECOS}.items():
        pasta, estado, cal = rodar(ab, "nenhuma", config)
        df = cmp.series(estado, _ben_grupos(ben), ben, cal, vendas)
        df.to_parquet(pasta / "comparacao.parquet", index=False)
        met[nome], pastas[nome] = cmp.metricas(df, ab), pasta.name
    p = cmp.precos(estado, motores, f2["regioes"])
    p.to_parquet(pasta / "precos.parquet", index=False)
    e = cmp.erros_precos(p, ab)

    linhas = [
        f"# Teste retroativo com preços endógenos desde {ab} (fase 5, etapa 2)",
        "",
        "Gerado por `scripts/comparar_precos.py`. Leitura em `docs/retro.md`.",
        "",
        "Os preços da gasolina C, do etanol, do diesel B, do GLP e do GNV saem dos módulos da "
        "projeção, com o Brent, o câmbio e a oferta de etanol realizados e as equações calibradas "
        f"em {ab}. Os demais motores são os da etapa 1, sem tendência. Erros em {ab + 1}–{FIM}.",
        "",
        f"Rodadas: preços realizados `{pastas['realizados']}`; endógenos `{pastas['endogenos']}`.",
        "",
        "## Preços ao consumidor",
        "",
        f"Contra a ANP, em R$ de {FIM}. Passeio aleatório: o preço de {ab} mantido.",
        "",
        f"| produto | erro médio | viés | erro em {FIM} | erro médio do passeio aleatório | "
        f"em {FIM} |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for r in e.itertuples():
        linhas.append(
            f"| {r.rotulo} | {_abs(r.mape)} | {_pct(r.vies)} | {_pct(r.erro_ultimo)} | "
            f"{_abs(r.mape_rw)} | {_pct(r.rw_ultimo)} |"
        )
    anos = [a for a in (ab, 2012, 2014, 2016, 2018, 2020, 2022, 2024, FIM) if a >= ab]
    anos = list(dict.fromkeys(anos))
    linhas += ["", f"| R$ de {FIM} | " + " | ".join(map(str, anos)) + " |"]
    linhas.append("|---|" + "---:|" * len(anos))
    for s, g in p.groupby("serie", sort=False):
        g = g.set_index("ano")
        un = "R$/GJ" if s in ("glp", "gnv") else "R$/l"
        for c, nome in (("observado", "realizado"), ("modelo", "modelo")):
            v = " | ".join(_preco(g.loc[a, c]) for a in anos)
            linhas.append(f"| {g.rotulo.iloc[0]} ({un}), {nome} | {v} |")

    linhas += [
        "",
        "## Consumo",
        "",
        "Contra o BEN (regiões: vendas da ANP), com preços realizados (etapa 1) e endógenos.",
        "",
        f"| série | erro médio, realizados | em {FIM} | erro médio, endógenos | em {FIM} |",
        "|---|---:|---:|---:|---:|",
    ]
    a, b = (met[k].set_index("serie") for k in ("realizados", "endogenos"))
    for s, r in b.iterrows():
        if r.nivel not in ("agregado", "setor", "rodoviario", "regiao"):
            continue
        linhas.append(
            f"| {r.rotulo} | {_abs(a.mape[s])} | {_pct(a.erro_ultimo[s])} | {_abs(r.mape)} | "
            f"{_pct(r.erro_ultimo)} |"
        )
    g = {k: cmp.portao(m) for k, m in met.items()}
    linhas += ["", "Portão (agregados até 3%, setores e regiões até 10%):", ""]
    for k, nome in {"realizados": "preços realizados", "endogenos": "preços endógenos"}.items():
        linhas.append(
            f"- {nome}: {g[k]['agregados_dentro']} de {g[k]['agregados_total']} agregados e "
            f"{g[k]['detalhe_dentro']} de {g[k]['detalhe_total']} setores e regiões."
        )
    destino = RAIZ / f"docs/comparacao/retro{ab}_precos.md"
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
