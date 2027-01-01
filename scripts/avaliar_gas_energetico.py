"""Gás do setor energético: separa plataformas e refinarias e testa a separação na previsão.

A conta da parte das plataformas está em src/nemsbr/dados/gas_plataformas.py (DEM-17).

    python scripts/avaliar_gas_energetico.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from calibrar_reservas import ELASTICIDADE_CONSUMO_PROPRIO

from nemsbr.dados import gas_plataformas as gp

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "docs/estimacao/gas_setor_energetico.md"
ANOS = range(2015, 2026)
# Boletim do gás do MME (out/2018 e set/2025), sem a RNEST, milhões de m³/d; 2025 até setembro
REFINARIAS_MME = {2015: 11.61, 2016: 11.36, 2017: 10.89, 2021: 9.151, 2022: 8.383}
REFINARIAS_MME |= {2023: 9.158, 2024: 9.841, 2025: 11.355}


def _n(x: float, casas: int = 0) -> str:
    if pd.isna(x):
        return "–"
    return f"{x:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def partes() -> pd.DataFrame:
    """Mil tep por ano: setor energético, a parte das plataformas e a das refinarias."""
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = ben[ben.fonte_id == "gas_natural"].pivot_table(
        index="ano", columns="conta_id", values="valor"
    )
    ep = pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")
    r = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    t = pd.DataFrame(index=ANOS)
    t["proprio"] = gp.consumo_proprio(ep)
    t["petroleo"] = ep[ep.variavel == "petroleo_m3"].groupby("ano").valor.sum()
    t["total"] = b.setor_energetico
    t["plataformas"] = [gp.no_setor_energetico(ben, ep, a) for a in ANOS]
    t["falta"] = [gp.pela_anp(ben, ep, a) for a in ANOS] - t.plataformas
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
                "todo o gás com a carga das refinarias (até 27/12/2026)": t.total[o] * carga,
                "plataformas com o consumo próprio, resto com a carga (projeção)": (
                    t.plataformas[o] * proprio + t.refinarias[o] * carga
                ),
                "plataformas com a produção de petróleo, elasticidade 0,5 (teste retroativo)": (
                    t.plataformas[o]
                    * (t.petroleo[a] / t.petroleo[o]) ** ELASTICIDADE_CONSUMO_PROPRIO
                    + t.refinarias[o] * carga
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
    for a, v in gp.UMIDO_BEN.items():
        v, p = sum(v), t.proprio[a]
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
        "- **O modelo separa as duas partes desde 27/12/2026 (DEM-17).** As plataformas seguem o "
        "consumo próprio do E&P e saem da demanda de mercado, porque esse gás não passa por ela. "
        "É correção de conceito: o erro contra o BEN não cai, sobe um pouco.",
        "- **O ano base da projeção usa a ANP desde 31/12/2026.** O gás que falta entra no setor "
        f"energético ({_n(t.total[2025])} → {_n(t.total[2025] + t.falta[2025])} mil tep) e no "
        "consumo final; as refinarias e a demanda de mercado não mudam. O ano base deixa de ser "
        "igual ao BEN nessa linha até a EPE rever o dado.",
        "- **O teste retroativo continua contra o BEN como publicado**, e as tabelas acima "
        "também: completar o realizado baixaria o erro sem o modelo mudar.",
        "- Fontes: BEN 2016 a 2026 (matrizes em unidades comerciais); ANP; MME, Boletim de "
        "Acompanhamento da Indústria de Gás Natural, outubro de 2018 e setembro de 2025.",
    ]
    SAIDA.write_text("\n".join(lin) + "\n", "utf-8")
    print("\n".join(lin))


if __name__ == "__main__":
    main()
