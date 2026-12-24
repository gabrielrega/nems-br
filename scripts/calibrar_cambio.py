"""Monta os cenários de câmbio real da fase 5 e testa regras simples para ele.

Câmbio real: R$ por US$ (BCB, SGS 3698), pela inflação ao consumidor dos dois países (IPCA e CPI-U),
em reais e dólares de 2025. Gera:

  dados/base/eua/cpi_mensal.parquet
  dados/parametros/calibracao_cambio.yaml
  docs/estimacao/cambio.md

    python scripts/calibrar_cambio.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from montar_base_precos import baixar, registrar  # noqa: E402

ANO_BASE, INICIO = 2025, 1999  # câmbio flutuante desde janeiro de 1999
ULTIMO_IGUAL, ANO_CHEGADA = 2026, 2030  # hipótese
HORIZONTES = (1, 3, 5, 10)
PRIMEIRA_PARTIDA = 2004
AVISO = "# Gerado por scripts/calibrar_cambio.py. Não edite à mão.\n"
FONTES = {
    "fred_cpi_eua_mensal": {
        "url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCNS",
        "arquivo": "cpi_eua_mensal.csv",
        "agente": "Python-urllib",
        "uso": "índice de preços ao consumidor dos EUA, mensal (BLS, pelo FRED)",
    }
}


def cambio_real() -> pd.DataFrame:
    """Colunas ano, mes, nominal e real, até o último mês com IPCA; um CPI que falta repete."""
    b = RAIZ / "dados/base"
    m = pd.read_parquet(b / "bcb/cambio_mensal.parquet").merge(
        pd.read_parquet(b / "ibge/ipca_mensal.parquet"), on=["ano", "mes"]
    )
    m = m.merge(pd.read_parquet(b / "eua/cpi_mensal.parquet"), on=["ano", "mes"], how="left")
    m = m.sort_values(["ano", "mes"])
    m["cpi"] = m.cpi.ffill()
    base = m[m.ano == ANO_BASE]
    m["real"] = m.cambio * (m.cpi / base.cpi.mean()) / (m.ipca / base.ipca.mean())
    return m[["ano", "mes", "cambio", "real"]].reset_index(drop=True)


def testar(x: pd.Series) -> pd.DataFrame:
    """Erro absoluto, %, partindo de cada ano: o último nível, a média até ali e o meio."""
    linhas = []
    for o in range(PRIMEIRA_PARTIDA, int(x.index.max())):
        media = np.log(x.loc[:o]).mean()
        for a in range(o + 1, int(x.index.max()) + 1):
            for regra, w in (("último nível", 0.0), ("média", 1.0), ("metade", 0.5)):
                p = np.exp((1 - w) * np.log(x[o]) + w * media)
                linhas.append((regra, a - o, 100 * abs(p / x[a] - 1)))
    return pd.DataFrame(linhas, columns=["regra", "h", "erro"])


def baixar_cpi() -> None:
    """Índice mensal dos EUA. Apague o Parquet para atualizar."""
    destino = RAIZ / "dados/base/eua/cpi_mensal.parquet"
    if destino.exists():
        return
    arq = baixar(FONTES, RAIZ / "build/fontes/macro")
    c = pd.read_csv(arq["fred_cpi_eua_mensal"]).dropna()
    d = pd.to_datetime(c.observation_date)
    cpi = pd.DataFrame({"ano": d.dt.year, "mes": d.dt.month, "cpi": c.CPIAUCNS.astype(float)})
    cpi[cpi.ano >= 1994].to_parquet(destino, index=False)
    registrar(arq, FONTES, "# Índice de preços dos EUA: scripts/calibrar_cambio.py.\n")


def main() -> int:
    baixar_cpi()
    m = cambio_real()
    x = m[m.ano >= INICIO].groupby("ano").real.mean()
    cheios = x.loc[:ANO_BASE]
    base = float(m[m.ano == ANO_BASE].cambio.mean())
    media, pico = float(np.exp(np.log(cheios).mean())), float(cheios.max())
    cal = {
        "ano_base": ANO_BASE,
        "unidade": "R$ de 2025 por US$ de 2025",
        "cambio_ano_base": round(base, 6),
        "ultimo_igual": ULTIMO_IGUAL,
        "ano_chegada": ANO_CHEGADA,
        "cenarios": {
            "referencia": round(base, 6),
            "valorizado": round(media, 2),
            "desvalorizado": round(pico, 2),
        },
        "limites": [2.0, 12.0],
        "notas": [
            f"referencia: o nível de {ANO_BASE}, constante. valorizado: a média geométrica de "
            f"{INICIO} a {ANO_BASE}. desvalorizado: a maior média anual ({int(cheios.idxmax())}).",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_cambio.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    def n(v: float, casas: int = 2) -> str:
        return f"{v:.{casas}f}".replace(".", ",")

    e = testar(cheios)
    t = e.pivot_table(index="regra", columns="h", values="erro", sort=False)
    ult = m.iloc[-1]
    parcial = m[m.ano == ult.ano]
    acima = 100 * float((cheios < base).mean())
    anos = (1999, 2002, 2005, 2008, 2011, 2015, 2018, 2020, 2022, 2024, 2025)
    L = [
        "# Câmbio real: história e cenários (gerado)",
        "",
        "Gerado por `scripts/calibrar_cambio.py`. R$ de 2025 por US$ de 2025, média do ano (BCB, "
        "IPCA e CPI-U).",
        "",
        "| " + " | ".join(map(str, anos)) + " |",
        "|" + "---:|" * len(anos),
        "| " + " | ".join(n(x[a]) for a in anos) + " |",
        "",
        f"Em {int(ult.ano)}, até o mês {int(ult.mes)}: média de {n(parcial.real.mean())}; no "
        f"último mês, {n(ult.real)}. O nível de {ANO_BASE} é mais fraco para o real do que o de "
        f"{n(acima, 0)}% dos anos desde {INICIO}.",
        "",
        "## Cenários",
        "",
        "| entrada `cenario_cambio` | de onde vem | nível | contra 2025 |",
        "|---|---|---:|---:|",
        f"| `referencia` | nível de {ANO_BASE}, constante | {n(base)} | 0% |",
        f"| `valorizado` | média de {INICIO} a {ANO_BASE} | {n(media)} | "
        f"{n(100 * (media / base - 1), 0)}% |",
        f"| `desvalorizado` | maior média anual, {int(cheios.idxmax())} | {n(pico)} | "
        f"+{n(100 * (pico / base - 1), 0)}% |",
        "| um número, como `4.8` | escolha de quem roda | – | – |",
        "",
        f"O câmbio fica no nível de {ANO_BASE} até {ULTIMO_IGUAL} e chega ao do cenário em "
        f"{ANO_CHEGADA} (hipótese).",
        "",
        "## Por que a referência é constante",
        "",
        f"Erro médio, %, partidas de {PRIMEIRA_PARTIDA} a {ANO_BASE - 1}:",
        "",
        "| regra | " + " | ".join(f"{h} ano{'s' * (h > 1)}" for h in HORIZONTES) + " | todos |",
        "|---|" + "---:|" * (len(HORIZONTES) + 1),
    ]
    for regra in t.index:
        cel = " | ".join(n(t.loc[regra, h], 0) for h in HORIZONTES)
        L.append(f"| {regra} | {cel} | {n(e[e.regra == regra].erro.mean(), 0)} |")
    (RAIZ / "docs/estimacao/cambio.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
