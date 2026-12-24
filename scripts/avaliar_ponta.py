"""Ponta do SIN e potência disponível nela (fase 5, ECP-2), sem o PDE.

Testa por origem móvel quantos anos usar na razão entre a carga da hora crítica de cada mês e a
carga média do ano, e confere o balanço de potência de 2021 a 2026 com a térmica que rodou. Grava
docs/estimacao/ponta.md.

    python scripts/avaliar_ponta.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from potencia import CENARIOS, JANELA, RESERVA, hidro_firme, ler, razao_ponta  # noqa: E402

MAXIMO = 5
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
REGRAS = {
    "último ano": 1,
    "média de 2 anos": 2,
    "média de 3 anos": 3,
    "média de 4 anos (adotada)": 4,
    "média de 8 anos": 8,
}


def erros(r: pd.DataFrame, ini: int) -> pd.DataFrame:
    """Erro em % da carga da hora crítica, por mês, com a carga média do ano conhecida."""
    linhas = []
    for a in range(ini, r.index.max() + 1):
        for h in range(1, MAXIMO + 1):
            b = a - h
            if b - max(REGRAS.values()) + 1 < r.index.min():
                continue
            for nome, n in REGRAS.items():
                e = 100 * np.log(r.loc[b - n + 1 : b].mean() / r.loc[a])
                linhas += [(nome, h, m, x) for m, x in e.items()]
    e = pd.DataFrame(linhas, columns=["regra", "h", "mes", "e"])
    g = e.assign(abs=e.e.abs()).groupby("regra", sort=False)
    return pd.DataFrame({"medio": g["abs"].mean(), "vies": g.e.mean(), "n": g.size()})


def main() -> int:
    t = ler(RAIZ)
    r = razao_ponta(t)
    anos = r.index[r.index >= 2021]
    L = [
        "# Ponta do sistema (gerado)",
        "",
        "Gerado por `scripts/avaliar_ponta.py`. A hora crítica do mês é a de maior carga líquida "
        "(carga menos eólica e solar), nos dados por hora do ONS.",
        "",
        "## Quantos anos usar",
        "",
        f"Razão entre a carga da hora crítica de cada mês e a carga média do ano, prevista de 1 a "
        f"{MAXIMO} anos antes com a carga média conhecida. Erro em %.",
        "",
        "| regra | anos previstos | erro médio | viés |",
        "|---|---|---:|---:|",
    ]
    for ini in (2014, 2021):
        for nome, x in erros(r, ini).iterrows():
            L.append(f"| {nome} | {ini} a {r.index.max()} | {_n(x.medio, 1)} | {_n(x.vies, 1)} |")
    pico = r.max(axis=1)
    L += [
        "",
        "## A hora crítica mudou",
        "",
        "| | " + " | ".join(str(a) for a in range(2016, 2027)) + " |",
        "|---|" + "---:|" * 11,
        "| carga da hora crítica do ano ÷ carga média | "
        + " | ".join(_n(pico[a], 2) for a in range(2016, 2027))
        + " |",
    ]
    hora = t["hora"].unstack("mes")
    L.append(
        "| hora mais comum de dezembro a março | "
        + " | ".join(f"{hora.loc[a, [1, 2, 3, 12]].median():.0f}h" for a in range(2016, 2027))
        + " |"
    )
    L += [
        "",
        "## Balanço na hora crítica, GW",
        "",
        "Folga = potência que havia (hidrelétricas em operação, térmicas disponíveis, "
        "eólica e solar das 10 horas críticas) menos a carga com "
        f"{100 * RESERVA:.0f}% de reserva. Não conta PCH nem bagaço, que somam de 3 a 7 GW. A "
        "hidrelétrica em operação é um piso: máquina parada por falta de carga não aparece.",
        "",
        "| | " + " | ".join(MESES) + " |",
        "|---|" + "---:|" * 12,
    ]
    termica = t[[f"disponivel_{g}" for g in ("gas", "carvao", "nuclear", "oleo")]].sum(axis=1)
    folga = (t.hidro_sincronizada + termica + t.eolica + t.solar - (1 + RESERVA) * t.carga).unstack(
        "mes"
    ) / 1e3
    for a in anos:
        L.append(f"| {a} | " + " | ".join(_n(folga.loc[a, m], 1) for m in range(1, 13)) + " |")
    L += [
        "",
        "## Hidrelétrica na ponta, GW",
        "",
        "Maior soma da potência em operação em uma hora do mês.",
        "",
        "| | " + " | ".join(MESES) + " |",
        "|---|" + "---:|" * 12,
    ]
    h = t.hidro_sincronizada.unstack("mes") / 1e3
    for a in anos:
        L.append(f"| {a} | " + " | ".join(_n(h.loc[a, m], 1) for m in range(1, 13)) + " |")
    rotulo = {
        "seca": f"`seca` (adotado): o pior de {JANELA[0]} a {JANELA[-1]}",
        "media": f"`media`: a média de {JANELA[0]} a {JANELA[-1]}",
        "crise": "`crise`: 2021",
    }
    for c in CENARIOS:
        x = hidro_firme(t, c) / 1e3
        L.append(f"| {rotulo[c]} | " + " | ".join(_n(v, 1) for v in x) + " |")
    (RAIZ / "docs/estimacao/ponta.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
