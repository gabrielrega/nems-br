"""Escolhe o motor de cada fonte do setor energético (DEM-5) num teste de origem móvel.

Para cada ano de partida, projeta o consumo do BEN com a atividade realizada da oferta e compara
com o realizado, 5 anos à frente e na média de 1 a 15 anos. Benchmarks: passeio aleatório
(consumo constante) e AR(1) da variação em log, estimado só com dados até o ano de partida. O
Diebold-Mariano compara o erro absoluto a 5 anos com o do passeio aleatório (variância de Newey-
West com 4 defasagens). Anos de partida e de chegada ficam do mesmo lado de 2010, quando o BEN
muda de nível em óleo diesel (de 162 para 908 mil tep) e eletricidade (de 1.561 para 2.308).

Grava docs/estimacao/setor_energetico.md.

    python scripts/avaliar_energetico.py
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
sys.path.insert(0, str(RAIZ / "scripts"))

from calibrar_demandas import _ben_grupos  # noqa: E402

from nemsbr.retro import historico as h  # noqa: E402

QUEBRA, FIM, H = 2010, 2025, 5
PARTIDAS = {"2001–2008": range(2001, 2009), "2010–2024": range(2010, 2025)}
TODOS = ["refino", "ep", "etanol_cana"]
# fonte -> [(rótulo, motores, elasticidade, tendência dos dez anos anteriores?, adotado?)]
CASOS = {
    "cana": [
        ("demanda de etanol, ε = 1 (antes)", ["etanol"], 1, False, False),
        ("demanda de etanol, ε = 0,5", ["etanol"], 0.5, False, False),
        ("etanol de cana, ε = 1", ["etanol_cana"], 1, False, True),
    ],
    "gas_natural": [
        ("refino, ε = 1", ["refino"], 1, False, True),
        ("refino, ε = 0,5", ["refino"], 0.5, False, False),
        ("produção de petróleo, ε = 1", ["ep"], 1, False, False),
        ("refino, ε = 1, com tendência", ["refino"], 1, True, False),
    ],
    "derivados_petroleo": [
        ("refino, ε = 1", ["refino"], 1, False, True),
        ("refino, ε = 0,5", ["refino"], 0.5, False, False),
        ("refino, ε = 1, com tendência", ["refino"], 1, True, False),
    ],
    "oleo_diesel": [
        ("produção de petróleo, ε = 1 (antes)", ["ep"], 1, False, False),
        ("produção de petróleo, ε = 0,5", ["ep"], 0.5, False, False),
        ("constante, ε = 0", ["ep"], 0, False, True),
        ("produção de petróleo, ε = 1, com tendência", ["ep"], 1, True, False),
    ],
    "eletricidade": [
        ("média pesada pelo consumo de combustível, ε = 1 (antes)", "pesada", 1, False, False),
        ("média simples de refino, petróleo e etanol de cana, ε = 1", TODOS, 1, False, True),
        ("média simples, ε = 0,5", TODOS, 0.5, False, False),
        ("média simples, ε = 1, com tendência", TODOS, 1, True, False),
    ],
}
NOMES = {
    "cana": "Produtos da cana (bagaço)",
    "gas_natural": "Gás natural",
    "derivados_petroleo": "Derivados de petróleo",
    "oleo_diesel": "Óleo diesel",
    "eletricidade": "Eletricidade",
}


def motores(ben: pd.DataFrame) -> pd.DataFrame:
    """Atividade realizada da oferta, 1998–2025."""
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    proc = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    anos = list(range(1998, FIM + 1))
    return pd.DataFrame(
        {
            "refino": proc.groupby("ano").m3.sum().reindex(anos),
            "ep": h.producao_petroleo(ep, anos),
            "etanol": h.etanol_consumo_ben(ben).reindex(anos),
            "etanol_cana": h.cana_destilada_ben(ben).reindex(anos),
        }
    ).astype(float)


def _atividade(m: pd.DataFrame, quais, cons: pd.DataFrame, base: int) -> pd.Series:
    i = m / m.loc[base]
    if quais == "pesada":  # pesos do modelo anterior, no ano base
        c = cons.loc[base]
        w = {
            "refino": c.gas_natural + c.derivados_petroleo,
            "ep": c.oleo_diesel,
            "etanol": c.cana,
        }
        return sum(v * i[k] for k, v in w.items()) / sum(w.values())
    return i[quais].mean(axis=1)


def _prev(y: pd.Series, a: pd.Series, eps: float, tendencia: bool, base: int) -> pd.Series:
    t = 0.0
    if tendencia:
        r = (np.log(y) - eps * np.log(a)).loc[max(base - 9, 1998) : base].dropna()
        t = float(np.polyfit(r.index, r.values, 1)[0])
    anos = np.arange(base + 1, FIM + 1)
    return y.loc[base] * a.loc[anos] ** eps * np.exp(t * (anos - base))


def _ar1(y: pd.Series, base: int) -> pd.Series:
    d = np.log(y).diff().loc[1990:base].dropna()
    b, c = np.polyfit(d.values[:-1], d.values[1:], 1)
    b = float(np.clip(b, -0.95, 0.95))
    niv, u, out = math.log(y.loc[base]), float(d.iloc[-1]), {}
    for ano in range(base + 1, FIM + 1):
        u = c + b * u
        niv += u
        out[ano] = math.exp(niv)
    return pd.Series(out)


def _dm(perda: pd.Series, perda_ref: pd.Series) -> float:
    """p-valor bilateral (normal) do Diebold-Mariano, Newey-West com H − 1 defasagens."""
    d = (perda - perda_ref).to_numpy()
    if np.allclose(d, 0):
        return float("nan")
    n, e = len(d), d - d.mean()
    v = float(e @ e) / n
    for j in range(1, min(H, n)):
        v += 2 * (1 - j / H) * float(e[j:] @ e[:-j]) / n
    return math.erfc(abs(d.mean()) / math.sqrt(v / n) / math.sqrt(2))


def avaliar(y: pd.Series, prever) -> tuple[dict[str, float], pd.Series]:
    """Erro absoluto médio (log) por grupo de partidas e o erro a H anos por partida."""
    medios, h5 = {}, {}
    for nome, bases in PARTIDAS.items():
        erros = []
        for b in bases:
            fim = QUEBRA - 1 if b < QUEBRA else FIM
            anos = [a for a in range(b + 1, min(b + 15, fim) + 1)]
            e = np.log(prever(b).loc[anos] / y.loc[anos])
            erros += list(e.abs())
            if b + H <= fim:
                h5[b] = float(e.loc[b + H])
        medios[nome] = float(np.mean(erros))
    return medios, pd.Series(h5)


def _n(x: float, casas: int = 1) -> str:
    return "–" if math.isnan(x) else f"{x:.{casas}f}".replace(".", ",")


def main() -> int:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    cons = _ben_grupos(ben)["setor_energetico"]
    m = motores(ben)
    L = [
        "# Setor energético: escolha do motor de cada fonte",
        "",
        "Gerado por `scripts/avaliar_energetico.py`. Não edite à mão. Leitura em `docs/retro.md`.",
        "",
        "Consumo do setor energético no BEN projetado com a atividade realizada da oferta, a "
        "partir de cada ano. Erro médio: média do erro absoluto em log, de 1 a 15 anos à frente. "
        f"RMSE relativo e p-valor: erro a {H} anos contra o passeio aleatório (consumo constante), "
        "Diebold-Mariano com perda absoluta. Partida e chegada do mesmo lado de 2010, quando a "
        "série do BEN muda de nível em óleo diesel e eletricidade. Como a escolha usa os mesmos "
        "anos do teste retroativo, ela não é independente dele.",
    ]
    for f, casos in CASOS.items():
        y = cons[f].astype(float)
        rw, rw5 = avaliar(y, lambda b, y=y: pd.Series(y.loc[b], index=range(b + 1, FIM + 1)))
        res = [("passeio aleatório", rw, rw5, False)]
        res.append(("AR(1)", *avaliar(y, lambda b, y=y: _ar1(y, b)), False))
        for rot, quais, eps, tend, adotado in casos:
            med, e5 = avaliar(
                y,
                lambda b, y=y, q=quais, eps=eps, t=tend: _prev(
                    y, _atividade(m, q, cons, b), eps, t, b
                ),
            )
            res.append((rot, med, e5, adotado))
        L += [
            "",
            f"## {NOMES[f]}",
            "",
            "| motor | "
            + " | ".join(f"erro médio, partidas {k} (%)" for k in PARTIDAS)
            + f" | RMSE relativo, {H} anos | p-valor (DM) |",
            "|---|" + "---:|" * (len(PARTIDAS) + 2),
        ]
        for rot, med, e5, adotado in res:
            rel = math.sqrt((e5**2).mean() / (rw5**2).mean())
            cel = [_n(100 * med[k]) for k in PARTIDAS]
            cel += [_n(rel, 2), _n(_dm(e5.abs(), rw5.abs()), 3)]
            nome = f"**{rot} (adotado)**" if adotado else rot
            L.append(f"| {nome} | {' | '.join(cel)} |")
        L += ["", f"Partidas no erro a {H} anos: {len(rw5)}."]
    destino = RAIZ / "docs/estimacao/setor_energetico.md"
    destino.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(x for x in L if x.startswith(("|", "##"))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
