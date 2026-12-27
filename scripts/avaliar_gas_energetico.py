"""Gás do setor energético: separa plataformas e refinarias e testa a separação na previsão.

Nas edições conferidas do BEN, menos a de 2026, o gás úmido das autoprodutoras
somado ao do setor energético é o consumo próprio do E&P da ANP. Com essa identidade, a parte das
plataformas no setor energético sai do BEN consolidado; o resto é gás seco, quase todo de refinaria.

Uso: python scripts/avaliar_gas_energetico.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs/estimacao/gas_setor_energetico.md"
ANOS = range(2015, 2026)
UMIDO, SECO = 0.993, 0.880  # tep por mil m³

# milhões de m³, matriz em volume da edição do ano seguinte: gás seco das autoprodutoras e gás
# úmido das autoprodutoras e do setor energético. 2016 e 2017 não foram lidos (interpolação).
AUTO_SECO = {2015: 882, 2018: 967, 2019: 903, 2020: 819, 2021: 771}
AUTO_SECO |= {2022: 682, 2023: 580, 2024: 599, 2025: 733}
PLATAFORMAS_BEN = {2015: 1944 + 2509, 2018: 2016 + 2999, 2019: 2170 + 3001, 2020: 2295 + 3041}
PLATAFORMAS_BEN |= {2021: 3625 + 1598, 2022: 3684 + 1619, 2023: 3916 + 1781, 2024: 3643 + 2150}
PLATAFORMAS_BEN |= {2025: 3494 + 1901}
UMIDO_ENERGETICO_2025 = 1901
# Boletim do gás do MME (out/2018 e set/2025), sem a RNEST, milhões de m³/d; 2025 até setembro
REFINARIAS_MME = {2015: 11.61, 2016: 11.36, 2017: 10.89, 2021: 9.151, 2022: 8.383}
REFINARIAS_MME |= {2023: 9.158, 2024: 9.841, 2025: 11.355}


def _n(x: float, casas: int = 0) -> str:
    if pd.isna(x):
        return "–"
    return f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def partes() -> pd.DataFrame:
    """Mil tep por ano: setor energético, a parte das plataformas e a das refinarias."""
    b = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = b[b.fonte_id == "gas_natural"].pivot_table(index="ano", columns="conta_id", values="valor")
    e = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    e = e.groupby(["ano", "variavel"]).valor.sum().unstack()
    r = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    t = pd.DataFrame(index=ANOS)
    t["proprio"] = e.gas_consumo_proprio_mil_m3 / 1e3
    t["total"] = b.setor_energetico
    seco = pd.Series(AUTO_SECO).reindex(ANOS).interpolate() * SECO
    t["plataformas"] = t.proprio * UMIDO - (-b.centrais_eletricas_autoprodutoras - seco)
    t["falta"] = 0.0
    publicado = UMIDO_ENERGETICO_2025 * UMIDO
    t.loc[2025, "falta"] = t.plataformas[2025] - publicado
    t.loc[2025, "plataformas"] = publicado
    t["refinarias"] = t.total - t.plataformas
    t["hidrogenio"] = -b.outras_transformacoes
    t["carga"] = r.groupby("ano").m3.sum() / 1e6
    return t


def origem_movel(t: pd.DataFrame) -> dict[str, float]:
    """Erro médio (%), partidas de 2015 a 2024 e alvos até 2025, com os motores realizados."""
    erros: dict[str, list[float]] = {}
    for o in range(2015, 2025):
        for a in range(o + 1, 2026):
            carga, proprio = t.carga[a] / t.carga[o], t.proprio[a] / t.proprio[o]
            prev = {
                "todo o gás com a carga das refinarias (modelo)": t.total[o] * carga,
                "plataformas com o consumo próprio, resto com a carga": (
                    t.plataformas[o] * proprio + t.refinarias[o] * carga
                ),
                "constante": t.total[o],
            }
            for k, v in prev.items():
                erros.setdefault(k, []).append(abs(v / t.total[a] - 1))
    return {k: 100 * float(np.mean(v)) for k, v in erros.items()}


def main() -> None:
    t = partes()
    corr = t.assign(
        total=t.total + t.falta, plataformas=t.plataformas + t.falta, refinarias=t.refinarias
    )
    ea, eb = origem_movel(t), origem_movel(corr)
    lin = [
        "# Gás natural do setor energético",
        "",
        "Gerado por `scripts/avaliar_gas_energetico.py`.",
        "",
        "## O que há na conta",
        "",
        "Mil tep. Plataformas: consumo próprio da ANP menos o gás úmido das autoprodutoras. "
        "Refinarias: o resto, gás seco. MME: sem a RNEST; 2025, de janeiro a setembro.",
        "",
        "| ano | setor energético | plataformas | refinarias | hidrogênio "
        '("outras transformações") | carga das refinarias, milhões de m³ | gás das refinarias no '
        "MME, milhões de m³/d |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for a, x in t.iterrows():
        lin.append(
            f"| {a} | {_n(x.total)} | {_n(x.plataformas)} | {_n(x.refinarias)} | "
            f"{_n(x.hidrogenio)} | {_n(x.carga, 1)} | {_n(REFINARIAS_MME.get(a, np.nan), 1)} |"
        )
    lin += [
        "",
        "## Gás das plataformas: BEN e ANP",
        "",
        "Milhões de m³. BEN: gás úmido das autoprodutoras mais o do setor energético.",
        "",
        "| ano | BEN | ANP | diferença |",
        "|---|---:|---:|---:|",
    ]
    for a, v in PLATAFORMAS_BEN.items():
        p = t.proprio[a]
        lin.append(f"| {a} | {_n(v)} | {_n(p)} | {_n(round(v - p) + 0.0)} |")
    lin += [
        "",
        "## Previsão",
        "",
        "Erro médio, partidas de 2015 a 2024, alvos até 2025, motores realizados.",
        "",
        "| regra | BEN como publicado | 2025 com o consumo próprio da ANP |",
        "|---|---:|---:|",
        *[f"| {k} | {_n(v, 1)}% | {_n(eb[k], 1)}% |" for k, v in ea.items()],
        "",
        "## Leitura",
        "",
        f"- **A queda é toda das refinarias.** De 2015 a 2025, elas vão de "
        f"{_n(t.refinarias[2015])} para {_n(t.refinarias[2025])} mil tep; as plataformas quase não "
        "mudam. A carga das refinarias é a mesma.",
        f"- **O hidrogênio explica pouco:** sobe {_n(t.hidrogenio[2025] - t.hidrogenio[2015])} "
        "mil tep.",
        "- **O MME não mostra a queda:** o gás entregue às refinarias em 2025 é quase o de 2015. "
        "Uma mudança no que o BEN conta nessa linha é possível, mas é inferência: não achei nota "
        "da EPE.",
        f"- **2025 não fecha com a ANP.** Faltam {_n(t.falta[2025])} mil tep de gás das "
        "plataformas; nos outros anos conferidos, as duas fontes coincidem. Pode ser dado "
        "preliminar.",
        "- **Nada muda no modelo.** Separar plataformas e refinarias não reduz o erro, e a regra "
        "constante só ganha porque a carga caiu e voltou no período.",
        "- 2016 e 2017 usam o gás seco das autoprodutoras interpolado.",
        "- Fontes: BEN 2016, 2019 a 2026 (matrizes em unidades comerciais); ANP; MME, Boletim de "
        "Acompanhamento da Indústria de Gás Natural, outubro de 2018 e setembro de 2025.",
    ]
    SAIDA.write_text("\n".join(lin) + "\n", "utf-8")
    print("\n".join(lin))


if __name__ == "__main__":
    main()
