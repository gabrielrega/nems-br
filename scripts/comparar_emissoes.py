"""Compara as emissões do EPM-BR com as da EPE (BEN e PDE 2035) e testa cenários.

Primeiro confere os fatores: aplica-os ao BEN de anos passados e compara com o total da EPE. Depois
roda a fase 5 de 2025 a 2050. Grava docs/comparacao/pde2035_emissoes.md.

    python scripts/comparar_emissoes.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_emissoes import MOVEL, OUTROS, fatores, mt  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nucleo.rodada import Rodada  # noqa: E402

# Relatório Síntese do BEN 2026 (EPE), milhões de t de CO2 eq
EPE_TOTAL = {2000: 288.4, 2005: 313.4, 2010: 377.5, 2024: 429.5, 2025: 442.3}
EPE_TRANSPORTES = {2025: 220.8}
ANOS = (2025, 2030, 2035, 2040, 2050)
SETORES = {
    "transportes": "transportes",
    "industrial": "indústria",
    "eletrico_sin": "geração do SIN",
    "eletrico_isolados": "sistemas isolados",
    "autoproducao": "autoprodução",
    "setor_energetico": "setor energético",
    "agropecuario": "agropecuária",
    "residencial": "residências",
    "comercial": "comércio",
    "publico": "setor público",
    "fugitivas": "fugitivas",
    "total": "**total**",
    "coque_siderurgia": "coque da siderurgia, fora do total",
}
CONTAS = {
    "industrial_total": "industria",
    "setor_energetico": "industria",
    "centrais_eletricas_de_servico_publico": "industria",
    "centrais_eletricas_autoprodutoras": "industria",
    "comercial": "comercio",
    "publico": "comercio",
    "residencial": "residencia",
    "agropecuario": "residencia",
}


def pelo_ben(ben: pd.DataFrame, ano: int) -> dict[str, float]:
    """Os mesmos fatores sobre o BEN do ano, sem passar pelo modelo e sem as fugitivas."""
    b = ben[ben.ano == ano].set_index(["conta_id", "fonte_id"]).valor.abs()
    transportes = {
        "gasolina": b["transportes_total", "gasolina"],
        "oleo_diesel": b["rodoviario", "oleo_diesel"],
    }
    pares = [
        (transportes["gasolina"], "gasolina_a"),
        (transportes["oleo_diesel"], "diesel_a"),
        (b["transportes_total", "biodiesel"], "biodiesel"),
        (b["transportes_total", "alcool_etilico_anidro_e_hidratado"], "etanol"),
        (b["transportes_total", "gas_natural"], "gas_natural"),
        (b["transportes_total", "querosene"], "querosene"),
        (b["transportes_total", "oleo_combustivel"], "oleo_combustivel"),
        (b["ferroviario", "oleo_diesel"], "trem"),
        (b["hidroviario", "oleo_diesel"], "barco"),
    ]
    gases = ("co2", "ch4", "n2o")
    tr = [mt(v, dict(zip(gases, MOVEL[k], strict=True))) for v, k in pares]
    out = {
        "transportes": sum(sum(x.values()) for x in tr),
        "transportes_co2": sum(x["co2"] for x in tr),
    }
    resto = 0.0
    for conta, cat in CONTAS.items():
        for f, v in b[conta].items():
            if f == "outras_secundarias_de_petroleo":
                gas = v if conta != "industrial_total" else b["quimica", f]
                resto += sum(mt(gas, fatores("gas_de_refinaria", cat)).values())
                resto += sum(mt(v - gas, fatores("coque_de_petroleo", cat)).values())
            elif f in OUTROS:
                if (conta, f) == ("industrial_total", "coque_de_carvao_mineral"):
                    v = v - b["ferro_gusa_e_aco", f]
                resto += sum(mt(v, fatores(f, cat)).values())
    resto += mt(b["outras_transformacoes", "gas_natural"], {"co2": 56100})["co2"]
    return out | {"combustao": out["transportes"] + resto}


def rodar(entradas: dict | None = None) -> pd.Series:
    r = Rodada("config/rodadas/fase5.yaml", RAIZ, entradas or {})
    r.anos = list(range(2025, 2051))  # inclui o ano base
    with tempfile.TemporaryDirectory() as tmp:
        pasta = r.executar(Path(tmp) / "saida")
        if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
            raise SystemExit("a rodada não convergiu")
        e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


def main() -> int:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    pde = pd.read_parquet(RAIZ / "dados/base/pde2035/emissoes.parquet")
    pde = pde.set_index(["figura", "setor", "ano"]).valor.sort_index()
    ref = rodar()
    L = [
        "# Emissões do EPM-BR contra a EPE (gerado)",
        "",
        "Gerado por `scripts/comparar_emissoes.py`. Milhões de t de CO2 equivalente (GWP do AR5).",
        "",
        "## Os fatores no passado",
        "",
        "Os mesmos fatores sobre o consumo do BEN de cada ano, sem o modelo, mais as fugitivas do "
        "PDE quando publicadas (19,7 em 2005 e 18,7 em 2025; nos outros anos, a mais próxima).",
        "",
        "| ano | fatores | EPE (BEN 2026) | diferença |",
        "|---|---:|---:|---:|",
    ]
    for ano, epe in EPE_TOTAL.items():
        fug = pde["10-1", "fugitivas", 2005 if ano < 2015 else 2025]
        x = pelo_ben(ben, ano)["combustao"] + fug
        L.append(f"| {ano} | {_n(x, 1)} | {_n(epe, 1)} | {_n(100 * (x / epe - 1), 1)}% |")
    tr = pelo_ben(ben, 2025)["transportes_co2"]
    L += [
        "",
        f"Transportes em 2025, só CO2: {_n(tr, 1)} contra {_n(EPE_TRANSPORTES[2025], 1)} da EPE.",
        "",
        "## Por setor",
        "",
        f"| | {' | '.join(map(str, ANOS))} | PDE, 2025 | PDE, 2030 | PDE, 2035 |",
        "|---|" + "---:|" * (len(ANOS) + 3),
    ]
    for s, rot in SETORES.items():
        cel = " | ".join(_n(ref["emissoes", s, a], 1) for a in ANOS)
        nome = {"eletrico_isolados": "isolados"}.get(s, s)
        p = []
        for a in (2025, 2030, 2035):
            v = pde.get(("10-1", nome, a), pde.get(("10-2", nome, a)))
            p.append("–" if v is None else _n(v, 1))
        L.append(f"| {rot} | {cel} | {' | '.join(p)} |")
    L += [
        "",
        "## Por combustível",
        "",
        "| | 2025 | PDE, 2025 | 2035 | PDE, 2035 |",
        "|---|---:|---:|---:|---:|",
    ]
    for f, rot in (
        ("gas_natural", "gás natural"),
        ("oleo_diesel", "óleo diesel"),
        ("gasolina", "gasolina"),
        ("glp", "GLP"),
    ):
        cel = [
            _n(x, 1) for a in (2025, 2035) for x in (ref["emissoes_fonte", f, a], pde["10-3", f, a])
        ]
        L.append(f"| {rot} | {' | '.join(cel)} |")
    casos = {
        "referência": ref,
        "PIB do PDE (cenário alto)": rodar({"cenario_pib": "alto"}),
        "PIB baixo": rodar({"cenario_pib": "baixo"}),
        "reservas baixas": rodar({"cenario_recursos": "baixo"}),
        "seca: 80% da MLT": rodar({"hidrologia": "0.8"}),
        "Brent alto": rodar({"cenario_brent": "alto"}),
    }
    L += [
        "",
        "## Cenários",
        "",
        f"| 2035 (2050) | {' | '.join(casos)} |",
        "|---|" + "---:|" * len(casos),
    ]
    for chave, rot, casas in (
        (("emissoes", "total"), "total", 1),
        (("emissoes", "transportes"), "transportes", 1),
        (("emissoes", "industrial"), "indústria", 1),
        (("emissoes", "eletrico_sin"), "geração do SIN", 1),
        (("emissoes_eletricidade", "total"), "SIN, kg/MWh", 1),
        (("emissoes_habitante", "total"), "t por habitante", 2),
        (("emissoes_pib", "total"), "por PIB, 2025 = 1", 2),
    ):
        cel = " | ".join(
            f"{_n(e[(*chave, 2035)], casas)} ({_n(e[(*chave, 2050)], casas)})"
            for e in casos.values()
        )
        L.append(f"| {rot} | {cel} |")
    (RAIZ / "docs/comparacao/pde2035_emissoes.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
