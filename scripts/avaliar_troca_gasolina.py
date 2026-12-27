"""Nafta que as refinarias passam para a gasolina (REF-11): estimação e origem móvel.

A parcela da nafta na soma de nafta e gasolina A cai quando a demanda de gasolina sobe em relação a
essa soma. A inclinação é estimada só com os anos até o ano base. Grava
dados/parametros/calibracao_troca_refino.yaml e docs/estimacao/troca_gasolina.md.

    python scripts/avaliar_troca_gasolina.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from avaliar_edificios import _n  # noqa: E402
from avaliar_flex import dm  # noqa: E402

from nemsbr.retro import oferta as of  # noqa: E402

INICIO, FIM = 2000, 2025
BASES = (2010, 2012, 2015, 2025)
PARTIDAS = range(2008, FIM)
HORIZONTES = (1, 3, 5, 8)
PISO = 0.05  # hipótese; nunca é alcançado no teste nem na projeção
AVISO = "# Gerado por scripts/avaliar_troca_gasolina.py. Não edite à mão.\n"


def serie() -> pd.DataFrame:
    d = of.ler_dados(RAIZ)
    p = pd.read_parquet(RAIZ / "dados/base/anp/refino_producao_mensal.parquet")
    p = p[p.ano.between(INICIO, FIM)].pivot_table(
        index="ano", columns="produto", values="m3", aggfunc="sum"
    )
    soma = (p.gasolina_a + p.nafta) / 1e3
    demanda = of.consumo_aparente(d, list(range(INICIO, FIM + 1)))["gasolina_a"]
    return pd.DataFrame({"s": p.nafta / 1e3 / soma, "x": demanda / soma})


def ajuste(t: pd.DataFrame, ate: int) -> dict:
    q = t.loc[:ate]
    b, _ = np.polyfit(q.x, q.s, 1)
    return {"inclinacao": float(b), "minimo": PISO, "maximo": float(q.s.max())}


def previsoes(t: pd.DataFrame) -> pd.DataFrame:
    linhas = []
    for b in PARTIDAS:
        for nome, ate in (("passado", b), ("toda", FIM)):
            c = ajuste(t, ate)
            for a in range(b + 1, FIM + 1):
                f = t.s[b] + c["inclinacao"] * (t.x[a] - t.x[b])
                f = min(max(f, c["minimo"]), c["maximo"])
                linhas.append((nome, b, a - b, f - t.s[a], t.s[b] - t.s[a]))
    return pd.DataFrame(linhas, columns=["versao", "b", "h", "modelo", "rw"])


def main() -> int:
    t = serie()
    cal = {ab: {k: round(v, 6) for k, v in ajuste(t, ab).items()} for ab in BASES}
    (RAIZ / "dados/parametros/calibracao_troca_refino.yaml").write_text(
        AVISO + yaml.safe_dump(cal, sort_keys=False), "utf-8"
    )
    e = previsoes(t)
    m = 100 * e.groupby("versao")[["modelo", "rw"]].agg(lambda v: v.abs().mean())
    L = [
        "# Nafta que passa para a gasolina (gerado)",
        "",
        "Gerado por `scripts/avaliar_troca_gasolina.py`. Equação REF-11 em "
        "`docs/rastreabilidade/lfmm.md`.",
        "",
        "Com a carga certa, os rendimentos fixos erravam a gasolina para menos e a nafta para "
        "mais: as refinarias passaram nafta para a gasolina quando a demanda dela subiu. A "
        "parcela da nafta na soma das duas passou de "
        f"{_n(100 * t.s[2001], 0)}% em 2001 para {_n(100 * t.s[2017], 0)}% em 2017 e estava em "
        f"{_n(100 * t.s[FIM], 0)}% em {FIM}.",
        "",
        "    s(t) = s(base) + b · [x(t) − x(base)],  "
        "com x = demanda de gasolina A / (gasolina A + nafta)",
        "",
        "| ano base | b, com os anos até ele | piso e máximo observado |",
        "|---|---:|---:|",
        *(
            f"| {ab} | {_n(c['inclinacao'], 2)} | {_n(100 * c['minimo'], 0)}% a "
            f"{_n(100 * c['maximo'], 0)}% |"
            for ab, c in cal.items()
        ),
        "",
        "## Origem móvel, partidas de 2008 a 2024",
        "",
        f"Erro médio da parcela, em pontos percentuais: {_n(m.modelo['passado'], 1)} com b só do "
        f"passado, {_n(m.modelo['toda'], 1)} com a amostra toda e {_n(m.rw['toda'], 1)} no passeio "
        "aleatório. A demanda e a soma das duas são as realizadas.",
        "",
        "| anos à frente | RMSE relativo ao passeio aleatório, b do passado | p (Diebold-Mariano) "
        "|",
        "|---:|---:|---:|",
    ]
    for h in HORIZONTES:
        q = e[(e.versao == "passado") & (e.h == h)].sort_values("b")
        r = float(np.sqrt((q.modelo**2).mean() / (q.rw**2).mean()))
        p = dm(q.modelo.to_numpy(), q.rw.to_numpy(), h)
        p = p[1] if isinstance(p, tuple) else p
        L.append(f"| {h} | {_n(r, 2)} | {_n(p, 2)} |")
    L += [
        "",
        "- A forma foi escolhida depois de ver o erro do teste desde 2010; os coeficientes de cada "
        "partida só usam o passado.",
        "- **O teto é a maior parcela já observada**, a de 2001. O piso de 5% é hipótese e não é "
        "alcançado. Na projeção a demanda de gasolina cai, e as refinarias devolvem nafta, até o "
        "que o país consome (hipótese).",
        "- A troca é de um para um em volume, sem a perda da reforma catalítica.",
    ]
    (RAIZ / "docs/estimacao/troca_gasolina.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
