"""Calibra as premissas do refino na fase 5, sem o PDE, e testa as regras por origem móvel.

Gera:
  dados/espelhos/premissas_refino_fase5.parquet   capacidade, utilização máxima e fração máxima de
                                                 petróleo nacional, 2025–2050
  dados/parametros/calibracao_refino_fase5.yaml  demanda dos derivados fora do transporte: nível e
                                                 elasticidade ao PIB
  docs/estimacao/refino.md

Rode depois de calibrar_refino.py (rendimentos e ano base).

    python scripts/calibrar_refino_fase5.py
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
from avaliar_macro import ln_pib  # noqa: E402

from nemsbr.lfmm import calibracao as cr  # noqa: E402
from nemsbr.retro import oferta as of  # noqa: E402
from nemsbr.tdm.constantes import BBL_POR_M3  # noqa: E402

ANO_BASE, CORRENTE, FIM = 2025, 2026, 2050
ANOS = list(range(ANO_BASE, FIM + 1))
INICIO = 2000
PARTIDAS = range(2010, 2025)
HORIZONTE = 10
JANELA = 3
AVISO = "# Gerado por scripts/calibrar_refino_fase5.py. Não edite à mão.\n"
# regra adotada por produto: (média dos últimos 3 anos, segue o PIB)
DERIVADOS = {
    "nafta": (True, 0.0),
    "querosene_de_aviacao": (True, 1.0),
    "oleo_combustivel": (False, 0.0),
    "coque": (True, 1.0),
    "asfalto": (True, 1.0),
    "lubrificante": (True, 1.0),
    "solvente": (True, 1.0),
    "parafina": (True, 1.0),
}
NOMES = {
    "nafta": "nafta",
    "querosene_de_aviacao": "QAV",
    "oleo_combustivel": "óleo combustível",
    "coque": "coque",
    "asfalto": "asfalto",
    "lubrificante": "lubrificantes",
    "solvente": "solventes",
    "parafina": "parafinas",
}
REGRAS = ["último ano", "média de 3 anos", "último ano e PIB", "média de 3 anos e PIB"]


def _pares(fim: int, partidas=PARTIDAS):
    return [(b, a) for b in partidas for a in range(b + 1, min(b + HORIZONTE, fim) + 1)]


def erros_derivados(c: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Erro médio (%) do consumo aparente de cada produto por regra, com o PIB conhecido."""
    out = {}
    for p in DERIVADOS:
        s, e = np.log(c[p]), {r: [] for r in REGRAS}
        for b, a in _pares(ANO_BASE):
            j = slice(b - JANELA + 1, b)
            nivel = {"último ano": s[b], "média de 3 anos": np.log(c[p].loc[j].mean())}
            pib = {"último ano": y[a] - y[b], "média de 3 anos": y[a] - y.loc[j].mean()}
            for r, v in nivel.items():
                e[r].append(abs(v - s[a]))
                e[f"{r} e PIB"].append(abs(v + pib[r] - s[a]))
        out[p] = {r: 100 * float(np.mean(v)) for r, v in e.items()}
    return pd.DataFrame(out).T


def erros_utilizacao(q: pd.DataFrame, cap: pd.DataFrame) -> pd.DataFrame:
    """Erro (%) da carga total por número de anos na média da utilização de cada refinaria, com a
    capacidade conhecida."""
    linhas = []
    for b, a in _pares(ANO_BASE):
        for k in (1, 2, 3, 5):
            j = slice(b - k + 1, b)
            f = (q.loc[j].sum() / cap.loc[j].sum()).fillna(0.8) * cap.loc[a]
            linhas.append((k, 100 * (f.sum() / q.loc[a].sum() - 1)))
    e = pd.DataFrame(linhas, columns=["k", "e"])
    return e.assign(abs=e.e.abs()).groupby("k")[["abs", "e"]].mean()


def erros_nacional(f: pd.Series) -> dict[str, float]:
    e: dict[str, list] = {}
    for b, a in _pares(CORRENTE, range(2010, CORRENTE)):
        regras = {
            "último ano": f[b],
            "média de 3 anos": f.loc[b - 2 : b].mean(),
            "média de 5 anos": f.loc[b - 4 : b].mean(),
            "tendência de 5 anos": min(1.0, f[b] + (f[b] - f[b - 5]) / 5 * (a - b)),
        }
        for r, v in regras.items():
            e.setdefault(r, []).append(100 * abs(v - f[a]))
    return {r: float(np.mean(v)) for r, v in e.items()}


def carga_corrente(d: cr.DadosRefino, refinarias: list[str]) -> tuple[pd.Series, int]:
    """Carga média do ano em curso, mil b/d, nos meses publicados pela ANP."""
    p = d.processamento
    p = p[(p.ano == CORRENTE) & p.refinaria.isin(refinarias)]
    meses = sorted(p.mes.unique())
    n = sum(pd.Period(f"{CORRENTE}-{m:02d}").days_in_month for m in meses)
    return p.groupby("refinaria").m3.sum() * BBL_POR_M3 / 1e3 / n, max(meses)


def main() -> int:
    d = of.ler_dados(RAIZ)
    refs = of.refinarias_modelo(RAIZ)
    nominal = pd.read_parquet(RAIZ / "dados/base/anp/refino_capacidade_anual.parquet")
    passado = list(range(2005, ANO_BASE + 1))
    cap = of.capacidade_efetiva(nominal, d, passado)[refs]
    q = of.carga_realizada(d, refs, passado)
    agora, ultimo_mes = carga_corrente(d, refs)

    # --- capacidade e utilização ----------------------------------------------------------
    exp = yaml.safe_load((RAIZ / "config/refino_expansoes_fase5.yaml").read_text("utf-8"))
    linhas: list[tuple] = []
    capacidade = {}
    for r in refs:
        c = pd.Series(float(cap.loc[ANO_BASE, r]), index=ANOS)
        for a, v in (exp["autorizada"].get(r) or {}).items():
            c.loc[a:] = float(v)
        for x in exp["ampliacoes"]:
            if x["refinaria"] == r:
                c.loc[x["ano"] :] += x["mil_bbl_dia"]
        capacidade[r] = c
        recente = [*range(CORRENTE - JANELA + 1, CORRENTE)]
        media = (q.loc[recente, r].sum() + agora[r]) / (cap.loc[recente, r].sum() + c[CORRENTE])
        u = pd.Series(min(float(media), cr.UTILIZACAO_MAXIMA), index=ANOS)
        u[ANO_BASE] = q.loc[ANO_BASE, r] / c[ANO_BASE]
        u[CORRENTE] = agora[r] / c[CORRENTE]
        for a in ANOS:
            linhas.append(("refino_capacidade", r, a, float(c[a])))
            linhas.append(("refino_utilizacao_max", r, a, float(u[a])))
    nac = pd.Series({a: cr.fracao_nacional(d, a, refs) for a in range(2005, CORRENTE + 1)})
    linhas += [("petroleo_nacional_max", "total", a, float(nac[min(a, CORRENTE)])) for a in ANOS]
    e = pd.DataFrame(linhas, columns=["variavel", "setor", "ano", "valor"])
    e.insert(1, "regiao", "BR")
    e.to_parquet(RAIZ / "dados/espelhos/premissas_refino_fase5.parquet", index=False)

    # --- derivados fora do transporte -----------------------------------------------------
    c = of.consumo_aparente(d, list(range(INICIO, ANO_BASE + 1)))
    y = ln_pib().reindex(c.index)
    janela = slice(ANO_BASE - JANELA + 1, ANO_BASE)
    derivados = {}
    for p, (media, elasticidade) in DERIVADOS.items():
        nivel = 1.0
        if media:
            nivel = c[p].loc[janela].mean() / c.loc[ANO_BASE, p]
            nivel *= np.exp(elasticidade * (y[ANO_BASE] - y.loc[janela].mean()))
        derivados[p] = {"nivel": round(float(nivel), 6), "elasticidade_pib": elasticidade}
    cal = {
        "ano_base": ANO_BASE,
        "derivados": derivados,
        "notas": [
            "Demanda desde 2026 = consumo aparente de 2025 × nivel × (PIB / PIB de 2025)^"
            "elasticidade_pib. O nivel leva 2025 à média dos últimos três anos."
        ],
    }
    (RAIZ / "dados/parametros/calibracao_refino_fase5.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- documento ------------------------------------------------------------------------
    ed, eu, en = erros_derivados(c, y), erros_utilizacao(q, cap), erros_nacional(nac)
    pde = pd.read_parquet(RAIZ / "dados/espelhos/premissas_refino.parquet")
    pde = pde.set_index(["variavel", "setor", "ano"]).valor
    anos = (2025, 2026, 2028, 2030, 2032, 2035)
    cap_t = pd.DataFrame(capacidade)
    uso = e[e.variavel == "refino_utilizacao_max"].pivot(
        index="ano", columns="setor", values="valor"
    )
    limite = (cap_t * uso[refs]).sum(axis=1)
    cp = pde["refino_capacidade"].unstack("setor")
    lp = (cp * pde["refino_utilizacao_max"].unstack("setor")).sum(axis=1)
    L = [
        "# Refino sem o PDE (gerado)",
        "",
        "Gerado por `scripts/calibrar_refino_fase5.py`. Origem móvel: partidas de 2010 a 2024, até "
        f"{HORIZONTE} anos à frente, com PIB e capacidade conhecidos.",
        "",
        "## Capacidade e carga",
        "",
        "A capacidade é a da tabela da ANP, mais as autorizações de 2026 e o plano de negócios da "
        "Petrobras (`config/refino_expansoes_fase5.yaml`). A Rnest de 2025 fica no limite da "
        "licença ambiental.",
        "",
        "| mil b/d | " + " | ".join(map(str, anos)) + " |",
        "|---|" + "---:|" * len(anos),
        "| capacidade | " + " | ".join(_n(cap_t.sum(axis=1)[a]) for a in anos) + " |",
        "| capacidade, PDE | " + " | ".join(_n(cp.sum(axis=1)[a]) for a in anos) + " |",
        "| carga máxima | " + " | ".join(_n(limite[a]) for a in anos) + " |",
        "| carga máxima, PDE | " + " | ".join(_n(lp[a]) for a in anos) + " |",
        "",
        f"2026 é o observado de janeiro ao mês {ultimo_mes}. Depois, cada refinaria usa a média "
        "dos últimos três anos. As capacidades de Refmat, Refap e Potiguar são maiores na ANP que "
        "no PDE, com utilização menor: a carga é que se compara.",
        "",
        "| média da utilização de | erro da carga total, % | viés, % |",
        "|---|---:|---:|",
        *(
            f"| {k} ano{'s' if k > 1 else ''}{' (adotada)' if k == JANELA else ''} | "
            f"{_n(x['abs'], 1)} | {_n(x.e, 1)} |"
            for k, x in eu.iterrows()
        ),
        "",
        "As janelas empatam. A de três anos dilui as paradas de manutenção.",
        "",
        "## Petróleo nacional na carga",
        "",
        "| regra | erro, pontos percentuais |",
        "|---|---:|",
        *(
            f"| {r}{' (adotada)' if r == 'último ano' else ''} | {_n(v, 1)} |"
            for r, v in en.items()
        ),
        "",
        f"Fica em {_n(100 * nac[CORRENTE], 1)}%, o de 2026. O PDE a leva a "
        f"{_n(100 * pde['petroleo_nacional_max', 'total', 2035], 0)}% em 2035.",
        "",
        "## Derivados fora do transporte",
        "",
        "Erro médio do consumo aparente, %. Em negrito, a regra adotada.",
        "",
        "| | " + " | ".join(REGRAS) + " |",
        "|---|" + "---:|" * len(REGRAS),
    ]
    for p, (media, el) in DERIVADOS.items():
        adotada = ("média de 3 anos" if media else "último ano") + (" e PIB" if el else "")
        cel = (
            f"**{_n(ed.loc[p, r], 1)}**" if r == adotada else _n(ed.loc[p, r], 1) for r in REGRAS
        )
        L.append(f"| {NOMES[p]} | " + " | ".join(cel) + " |")
    L += [
        "",
        "- **QAV:** com e sem PIB empatam, com a pandemia no meio. Fica com o PIB.",
        "- **Óleo combustível:** a média ganha por pouco, mas o consumo cai desde 2021 no balanço "
        "da ANP e desde 2010 no BEN. Partir da média daria um salto de 44% em 2026. Fica no último "
        "ano.",
        "- **Solventes:** nenhuma regra serve; o volume é pequeno.",
    ]
    (RAIZ / "docs/estimacao/refino.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    print(yaml.safe_dump(derivados))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
