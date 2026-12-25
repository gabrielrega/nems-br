"""Preço dos derivados: margem proporcional ao Brent (IEM-14) ou somada a ele (WHAM)?

O NEMS-BR usa P = k · Brent. No WHAM, o preço de saída do refino acompanha o custo do petróleo quase
em um para um e a margem não cresce com o Brent. O teste prevê o preço FOB de importação de cada
derivado, em US$ de 2025, de `b` para `b + h`, com o Brent observado e só dados até `b`:

    proporcional: P(b+h) = P(b) / B(b) · B(b+h)
    somada:       P(b+h) = P(b) + [B(b+h) − B(b)]
    média das duas

Grava docs/estimacao/preco_derivados.md.

    python scripts/avaliar_preco_derivados.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
PRODUTOS = {
    "gasolina_a": "Gasolina A",
    "oleo_diesel": "Diesel",
    "querosene_de_aviacao": "Querosene de aviação",
    "glp": "GLP",
    "nafta": "Nafta",
}
HORIZONTES = (1, 3, 5, 10)


def n(x: float, casas: int = 1) -> str:
    return f"{x:.{casas}f}".replace(".", ",").replace("-", "−")


def dados() -> tuple[pd.DataFrame, pd.Series]:
    ipc = pd.read_parquet(RAIZ / "dados/base/eua/cpi_anual.parquet").set_index("ano").valor
    brent = pd.read_parquet(RAIZ / "dados/base/eia/brent_historico.parquet").set_index("ano").valor
    x = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    x = x[(x.operacao == "importacao") & (x.mil_bbl_dia > 1)]
    x = x.pivot_table(index="ano", columns="produto_id", values="usd_por_bbl")
    defl = ipc[2025] / ipc
    return x.mul(defl, axis=0).loc[2000:2025], (brent * defl).loc[2000:2025]


def erros(p: pd.Series, b: pd.Series, h: int) -> pd.DataFrame:
    linhas = []
    for a in p.dropna().index:
        if a + h not in p.index or np.isnan(p[a + h]):
            continue
        prop = p[a] / b[a] * b[a + h]
        soma = p[a] + b[a + h] - b[a]
        linhas.append([abs(v / p[a + h] - 1) for v in (prop, soma, (prop + soma) / 2)])
    return pd.DataFrame(linhas, columns=["proporcional", "somada", "media"])


def main() -> int:
    p, b = dados()
    doc = [
        "# Preço dos derivados: margem proporcional ou somada ao Brent",
        "",
        "Gerado por `scripts/avaliar_preco_derivados.py`. Preço FOB de importação da ANP, 2000 a "
        "2025, em US$ de 2025. Erro absoluto médio, com o Brent observado no ano de chegada.",
        "",
        "| Produto | Anos à frente | Casos | Proporcional (IEM-14) | Somada (WHAM) | Média |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    todos = []
    for k, nome in PRODUTOS.items():
        for h in HORIZONTES:
            e = erros(p[k], b, h)
            todos.append(e.assign(h=h))
            m = e.mean() * 100
            doc.append(
                f"| {nome} | {h} | {len(e)} | {n(m.proporcional)}% | {n(m.somada)}% | "
                f"{n(m.media)}% |"
            )
    m = pd.concat(todos).drop(columns="h").mean() * 100
    doc.append(f"| **Todos** | | | {n(m.proporcional)}% | {n(m.somada)}% | {n(m.media)}% |")
    doc += [
        "",
        "Regressão das variações anuais, ΔP = β · ΔBrent:",
        "",
        "| Produto | β | Erro-padrão | P/B médio |",
        "|---|---:|---:|---:|",
    ]
    for k, nome in PRODUTOS.items():
        d = pd.DataFrame({"p": p[k].diff(), "b": b.diff()}).dropna()
        beta = (d.p * d.b).sum() / (d.b**2).sum()
        ep = np.sqrt(((d.p - beta * d.b) ** 2).sum() / (len(d) - 1) / (d.b**2).sum())
        doc.append(f"| {nome} | {n(beta, 2)} | {n(ep, 2)} | {n((p[k] / b).mean(), 2)} |")
    doc.append("")
    (RAIZ / "docs/estimacao/preco_derivados.md").write_text("\n".join(doc), "utf-8")
    print("\n".join(doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
