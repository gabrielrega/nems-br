"""Que atividade move o diesel dos caminhões? Escolhe os motores e calibra a TDM-8 (fase 5).

No TDM do NEMS, as toneladas-milha dos caminhões seguem a produção de cada setor, com
elasticidade 1.
Aqui, sem série pública longa de toneladas-quilômetro, testa combinações dos valores adicionados da
agropecuária, da transformação, da extrativa e dos serviços (com o comércio) contra o PIB e contra a
equação da fase 2 (TDM-6), por origem móvel, no diesel rodoviário do BEN e no diesel B da ANP. Gera:

  dados/parametros/calibracao_frete.yaml
  docs/estimacao/diesel_caminhoes.md

    python scripts/avaliar_diesel.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _figura  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402

ANO_BASE = 2025
AVISO = "# Gerado por scripts/avaliar_diesel.py. Não edite à mão.\n"
SETORES = ["agropecuaria", "transformacao", "extrativa", "servicos"]
ORIGENS = range(2008, ANO_BASE)
HORIZONTES = (1, 3, 5, 10)
PESOS = {"agropecuaria": 0.3, "servicos": 0.7}  # escolhidos na grade abaixo
GRADE = [
    (a / 10, t / 10, e / 10, round(1 - (a + t + e) / 10, 1))
    for a in range(11)
    for t in range(11 - a)
    for e in range(min(3, 11 - a - t))
]


def dados() -> tuple[pd.DataFrame, dict[str, pd.Series]]:
    va = pd.read_parquet(RAIZ / "dados/base/ibge/va_setorial.parquet")
    va = va.pivot(index="ano", columns="setor", values="valor")
    b = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = b[(b.conta_id == "rodoviario") & b.fonte_id.isin(["oleo_diesel", "biodiesel"])]
    v = pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet")
    series = {
        "BEN, rodoviário": b.groupby("ano").valor.sum(),
        "ANP, diesel B": v[v.produto == "diesel_b"].groupby("ano").m3.sum(),
    }
    return va / va.loc[ANO_BASE], series


def indice(va: pd.DataFrame, pesos) -> pd.Series:
    return (va[SETORES] * np.array(pesos)).sum(axis=1)


def erros(y: pd.Series, z: pd.Series | None, origens, fim: int = ANO_BASE) -> dict[int, list]:
    """Erro absoluto, %, com o consumo proporcional a `z` a partir do observado na partida.
    None = passeio aleatório."""
    out: dict[int, list] = {}
    for o in origens:
        for a in range(o + 1, fim + 1):
            fator = 1.0 if z is None else z[a] / z[o]
            out.setdefault(a - o, []).append(100 * abs(y[o] * fator / y[a] - 1))
    return out


def erros_tdm6(y: pd.Series, pib: pd.Series, origens) -> dict[int, list]:
    """A equação da fase 2 (ajuste parcial no PIB), com coeficientes só do passado."""
    d = pd.DataFrame({"y": np.log(y), "z": np.log(pib)}).dropna()
    d["y1"], d["covid"] = d.y.shift(), (d.index == 2020).astype(float)
    d = d.dropna()
    out: dict[int, list] = {}
    for o in origens:
        p = smf.ols("y ~ y1 + z" + (" + covid" if o >= 2020 else ""), d.loc[:o]).fit().params
        x = d.y[o]
        for a in range(o + 1, ANO_BASE + 1):
            x = p.Intercept + p.y1 * x + p.z * d.z[a]
            out.setdefault(a - o, []).append(100 * abs(np.exp(x - d.y[a]) - 1))
    return out


def media(e: dict[int, list]) -> float:
    return float(np.mean([z for x in e.values() for z in x]))


def main() -> int:
    va, series = dados()
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    dem = mercado._arquivo(final, "02_Demanda")
    rodovia = _figura(dem, "Figura 2-5").iloc[:, 0]
    cargas = pd.read_parquet(RAIZ / "dados/base/pde2035/energia_cargas.parquet").set_index("ano")
    fontes = pd.read_parquet(RAIZ / "dados/base/pde2035/transporte_fontes.parquet")
    fontes = fontes.set_index("ano")
    frete = float(cargas.loc[ANO_BASE].filter(like="iesel").sum())
    ben = series["BEN, rodoviário"][ANO_BASE] / 1e3
    adotado = indice(va, [PESOS.get(s, 0.0) for s in SETORES])

    L = [
        "# O diesel dos caminhões e a atividade (gerado)",
        "",
        "Gerado por `scripts/avaliar_diesel.py`. Erro médio, %, partidas de 2008 a 2024, com a "
        "atividade realizada.",
        "",
    ]
    for nome, y in series.items():
        L += [
            f"## {nome}",
            "",
            f"| | {' | '.join(f'{h} ano' + 's' * (h > 1) for h in HORIZONTES)} | todos |",
            "|---|" + "---:|" * (len(HORIZONTES) + 1),
        ]
        igual = [0.3, 0.7, 0.0, 0.0]
        linhas = {
            "passeio aleatório": erros(y, None, ORIGENS),
            "PIB, ajuste parcial (TDM-6, fase 2)": erros_tdm6(y, va.pib, ORIGENS),
            "PIB, proporcional": erros(y, va.pib, ORIGENS),
            "30% agropecuária, 70% transformação": erros(y, indice(va, igual), ORIGENS),
            "30% agropecuária, 70% serviços (adotada)": erros(y, adotado, ORIGENS),
        }
        for rot, e in linhas.items():
            cel = " | ".join(_n(np.mean(e[h]), 1) for h in HORIZONTES)
            L.append(f"| {rot} | {cel} | {_n(media(e), 1)} |")
        melhores = sorted((media(erros(y, indice(va, g), ORIGENS)), g) for g in GRADE)[:3]
        texto = "; ".join(
            f"{_n(100 * g[0])}/{_n(100 * g[1])}/{_n(100 * g[2])}/{_n(100 * g[3])} ({_n(m, 1)}%)"
            for m, g in melhores
        )
        # pesos escolhidos só com o passado de cada partida
        frete_ante, pib_ante = [], []
        for o in range(2014, ANO_BASE):
            g = min(GRADE, key=lambda g: media(erros(y, indice(va, g), range(2003, o), fim=o)))  # noqa: B023
            frete_ante += [x for v in erros(y, indice(va, g), [o]).values() for x in v]
            pib_ante += [x for v in erros(y, va.pib, [o]).values() for x in v]
        L += [
            "",
            f"Melhores pesos da grade, em agropecuária/transformação/extrativa/serviços: {texto}.",
            "",
            f"Com os pesos escolhidos só com o passado (partidas de 2014 a 2024), o erro é "
            f"{_n(np.mean(frete_ante), 1)}%, contra {_n(np.mean(pib_ante), 1)}% do PIB.",
            "",
        ]
    y = series["BEN, rodoviário"]
    x = pd.DataFrame({"dy": np.log(y).diff(), "dz": np.log(adotado).diff()}).dropna()
    r = smf.ols("dy ~ dz - 1", x).fit(cov_type="HC1")
    razao = y / y[ANO_BASE] / va.pib
    L += [
        "## O que fica na TDM-8",
        "",
        f"- Elasticidade 1, como no NEMS. Estimada nas variações anuais de {x.index.min()} a "
        f"{x.index.max()}: {_n(r.params.dz, 2)} (erro-padrão {_n(r.bse.dz, 2)}).",
        f"- O diesel por unidade de PIB subiu {_n(100 * (1 / razao[2010] - 1))}% de 2010 a 2025. "
        "Não há ganho de eficiência no agregado.",
        f"- Parcela das rodovias na carga (PDE, figura 2-5): {_n(100 * rodovia[ANO_BASE], 1)}% em "
        f"2025 e {_n(100 * rodovia[2035], 1)}% em 2035; constante depois. Vale para os caminhões, "
        f"{_n(100 * frete / ben)}% do diesel rodoviário.",
    ]
    (RAIZ / "docs/estimacao/diesel_caminhoes.md").write_text("\n".join(L) + "\n", "utf-8")
    s = np.interp(range(ANO_BASE, 2036), rodovia.index, rodovia.to_numpy())
    cal = {
        "ano_base": ANO_BASE,
        "pesos": PESOS,
        "elasticidade": 1.0,
        "parcela_caminhoes": round(frete / float(ben), 6),
        "parcela_rodoviaria": {ANO_BASE + i: round(float(v), 6) for i, v in enumerate(s)},
    }
    (RAIZ / "dados/parametros/calibracao_frete.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False), "utf-8"
    )
    print("\n".join(L))
    print(cal)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
