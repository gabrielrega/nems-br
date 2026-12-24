"""Compara a expansão da ECP-BR com a expansão indicativa do PDE 2035 e testa a sensibilidade dela.

Roda a fase 5 na referência e em cenários de afluência, custo da solar e PIB, e a fase 4 (PDE).
Grava docs/comparacao/pde2035_expansao.md.

    python scripts/comparar_expansao.py
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_eletricidade import _figura  # noqa: E402
from comparar_refino import _n  # noqa: E402

from nemsbr.dados import mercado  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

ANOS = (2028, 2030, 2032, 2035, 2040, 2050)
FONTES = {
    "eolica": "eólica",
    "solar": "solar centralizada",
    "hidro": "PCH",
    "biomassa": "biomassa",
    "gas_retrofit": "gás recontratado",
    "gas": "gás novo flexível",
    "bateria": "bateria",
}
GERACAO = {
    "hidro": "hidráulica",
    "gas": "gás",
    "eolica": "eólica",
    "solar": "solar",
    "biomassa": "biomassa",
    "nuclear": "nuclear",
    "vertimento": "água vertida e corte",
}
REDUCAO_SOLAR = 0.30


def rodar(config: str, entradas: dict | None = None, custo: dict | None = None) -> pd.Series:
    """`custo`: fator sobre a anuidade por fonte, na ECP e na tarifa."""
    r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, entradas or {})
    with tempfile.TemporaryDirectory() as tmp:
        if custo:
            arq = Path(tmp) / "expansao.yaml"
            cal = yaml.safe_load(
                (RAIZ / "dados/parametros/calibracao_expansao.yaml").read_text("utf-8")
            )
            for f, k in custo.items():
                cal["fontes"][f]["anuidade"] *= k
            arq.write_text(yaml.safe_dump(cal), "utf-8")
            for m in r.modulos:
                if "calibracao_expansao" in m.p:
                    m.p["calibracao_expansao"] = str(arq)
        pasta = r.executar(Path(tmp) / "saida")
        if not pd.read_parquet(pasta / "convergencia.parquet").convergiu.all():
            raise SystemExit(f"a rodada {config} não convergiu")
        e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


def expansao_pde() -> pd.DataFrame:
    """GW acumulados desde 2026, com os nomes da ECP."""
    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    i, t = _figura(ger, "Figura 3-23"), _figura(ger, "Figura 3-24")
    return (
        pd.DataFrame(
            {
                "eolica": i["Eólica (MW)"],
                "solar": i["Solar (MW)"],
                "hidro": i["Hidro (MW)"],
                "biomassa": t["Biomassa (MW)"],
                "gas_retrofit": t["Retrofit Térmica (MW)"],
                "gas": t["Gás Natural Flexível (MW)"],
                "bateria": i["Armazenamento (MW)"],
            }
        )
        / 1e3
    )


def main() -> int:
    pde = expansao_pde()
    ref, antes = rodar("fase5"), rodar("fase4")
    pct = f"{100 * REDUCAO_SOLAR:.0f}%"
    casos = {
        "referência": ref,
        "planejamento e chuva na MLT": rodar(
            "fase5", {"hidrologia": "mlt", "hidrologia_plano": "mlt"}
        ),
        "hidrelétricas na ponta como em 2021": rodar("fase5", {"cenario_hidraulica": "crise"}),
        f"solar {pct} mais barata": rodar("fase5", custo={"solar": 1 - REDUCAO_SOLAR}),
        "gás recontratado pela metade do preço": rodar("fase5", custo={"gas_retrofit": 0.5}),
        "PIB 1 p.p. ao ano maior": rodar("fase5", {"pib_delta": 1.0}),
        "PIB do PDE (cenário alto)": rodar("fase5", {"cenario_pib": "alto"}),
    }
    nova = "eletricidade_capacidade_nova"
    cab = " | ".join(map(str, ANOS))
    L = [
        "# ECP-BR contra o PDE 2035 (gerado)",
        "",
        "Gerado por `scripts/comparar_expansao.py`. Capacidade nova acumulada desde 2026, GW. O "
        "PDE inclui 3,2 GW de hidrelétricas grandes na linha da PCH. Os contratados "
        "entram por fora: aqui, os da ANEEL e dos leilões até dezembro de 2026; no PDE, os da "
        "época, as térmicas da Lei 14.182/2021, Angra 3 e a resposta da demanda.",
        "",
        "## Capacidade nova",
        "",
        f"| GW | {cab} |",
        "|---|" + "---:|" * len(ANOS),
    ]
    for f, rot in FONTES.items():
        cel = " | ".join(_n(ref[nova, f, a] / 1e3, 1) for a in ANOS)
        cel_pde = " | ".join(_n(pde[f][a], 1) if a in pde.index else "–" for a in ANOS)
        L += [f"| {rot}, ECP | {cel} |", f"| {rot}, PDE | {cel_pde} |"]
    L += [
        "",
        "## Geração, custo e gás",
        "",
        "Fase 5 (ECP) contra a fase 4 (expansão do PDE até 2035 e extrapolação depois).",
        "",
        f"| | {cab} |",
        "|---|" + "---:|" * len(ANOS),
    ]
    itens = [
        *((("eletricidade_geracao", f), f"{rot}, GW médios", 1e3, 1) for f, rot in GERACAO.items()),
        (("eletricidade_cmo", "total"), "CMO do despacho, R$/MWh", 1, 0),
        (("eletricidade_custo_expansao", "total"), "custo marginal de expansão, R$/MWh", 1, 0),
        (("eletricidade_potencia", "falta"), "potência que falta, GW", 1e3, 1),
        (("eletricidade_tarifa", "residencial"), "tarifa residencial, R$/MWh", 1, 0),
        (("gas_demanda", "total"), "demanda de gás, milhões m³/d", 1, 1),
        (("gas_oferta", "deficit"), "gás que falta, milhões m³/d", 1, 1),
    ]
    for chave, rot, div, casas in itens:
        for nome, e in (("ECP", ref), ("PDE", antes)):
            if chave[0] in e.index.get_level_values(0):
                cel = " | ".join(_n(max(e[(*chave, a)], 0.0) / div, casas) for a in ANOS)
                L.append(f"| {rot}, {nome} | {cel} |")
    L += [
        "",
        "## Sensibilidade",
        "",
        f"| capacidade nova em 2035 (2050), GW | {' | '.join(casos)} |",
        "|---|" + "---:|" * len(casos),
    ]
    for f, rot in FONTES.items():
        cel = " | ".join(
            f"{_n(e[nova, f, 2035] / 1e3, 1)} ({_n(e[nova, f, 2050] / 1e3, 1)})"
            for e in casos.values()
        )
        L.append(f"| {rot} | {cel} |")
    for chave, rot in (
        (("eletricidade_custo_expansao", "total"), "custo marginal de expansão, R$/MWh"),
        (("eletricidade_tarifa", "residencial"), "tarifa residencial, R$/MWh"),
    ):
        cel = " | ".join(
            f"{_n(e[(*chave, 2035)])} ({_n(e[(*chave, 2050)])})" for e in casos.values()
        )
        L.append(f"| {rot} | {cel} |")
    (RAIZ / "docs/comparacao/pde2035_expansao.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
