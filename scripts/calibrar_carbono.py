"""Monta os cenários de preço de carbono e os fatores de emissão que o levam aos combustíveis.

Os fatores são os de dados/parametros/calibracao_emissoes.yaml (só CO2), nas unidades dos preços do
modelo. Gera:

  dados/parametros/calibracao_carbono.yaml
  config/variaveis_carbono.yaml e config/dimensoes_carbono.yaml
  docs/estimacao/carbono.md

    python scripts/calibrar_carbono.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from calibrar_emissoes import CO2  # noqa: E402

from nemsbr.tdm.constantes import TEP_M3  # noqa: E402

GJ_POR_TEP, HORAS = 41.868, 8760
ULTIMO_ZERO, ANO_CHEGADA, LIMITE = 2029, 2035, 500
AVISO = "# Gerado por scripts/calibrar_carbono.py. Não edite à mão.\n"
# US$ por tonelada
BANCO_MUNDIAL = {2040: 30.0, 2050: 60.0}
AIE_NZE_2024 = {2035: 125.0, 2040: 160.0, 2050: 200.0}  # em dólar de 2024
COBERTURAS = {
    "todos": ["predios", "industria", "transportes", "eletricidade"],
    "industria_e_eletricidade": ["industria", "eletricidade"],
}
FONTE_IEA = (
    "https://iea.blob.core.windows.net/assets/9155992e-962c-45f4-97c1-78fd43a94178/"
    "GlobalEnergyandClimateModelDocumentation2025.pdf"
)
FONTE_FAZENDA = (
    "https://www.gov.br/fazenda/pt-br/assuntos/noticias/2026/maio/ministerio-da-fazenda-"
    "apresenta-proposta-preliminar-de-cobertura-setorial-do-mercado-regulado-de-carbono"
)
FONTE_BM = (
    "https://tribunaonline.com.br/economia/mercado-de-carbono-tem-potencial-e-pode-ampliar-a-"
    "renda-de-produtores-rurais-300972"
)


def ler(nome: str) -> dict:
    return yaml.safe_load((RAIZ / f"dados/parametros/{nome}.yaml").read_text("utf-8"))


def montar_fatores() -> dict:
    """t de CO2 por GJ, por litro do derivado puro e por MWh."""
    itens = ler("calibracao_emissoes")["itens"]

    def coef(variavel: str, chave: str, fonte: str) -> float:
        c = [
            i["coef"]["co2"]
            for i in itens
            if (i["variavel"], i["chave"], i["fonte"]) == (variavel, chave, fonte)
            and "co2" in i["coef"]
        ]
        return max(c)  # no diesel, os itens menores são o trem e o barco

    def litro(chave: str, fonte: str) -> float:  # t/tep × tep/m³ ÷ 1000 l
        return coef("transporte_consumo", chave, fonte) * 1000 * TEP_M3[chave] / 1000

    return {
        "gj": {
            "gas": coef("demanda_residencial", "gas_natural", "gas_natural") * 1000 / GJ_POR_TEP,
            "glp": coef("demanda_residencial", "glp", "glp") * 1000 / GJ_POR_TEP,
            "oleo_combustivel": CO2["oleo_combustivel"] / 1e6,
        },
        "litro": {
            "gasolina_a": litro("gasolina_a", "gasolina"),
            "diesel_a": litro("diesel_a", "oleo_diesel"),
        },
        "mwh": {
            g: coef("eletricidade_geracao", g, f) * 1e6 / HORAS
            for g, f in (("gas", "gas_natural"), ("carvao", "carvao"), ("oleo", "outros_derivados"))
        },
    }


def main() -> int:
    cpi = pd.read_parquet(RAIZ / "dados/base/eua/cpi_mensal.parquet").groupby("ano").cpi.mean()
    deflator = float(cpi[2025] / cpi[2024])
    cambio = ler("calibracao_cambio")["cambio_ano_base"]
    f = {k: {c: round(v, 6) for c, v in d.items()} for k, d in montar_fatores().items()}
    cal = {
        "unidade": "US$ de 2025 por tonelada de CO2",
        "ultimo_zero": ULTIMO_ZERO,
        "ano_chegada": ANO_CHEGADA,
        "limite": LIMITE,
        "cenarios": {
            "zero": {ANO_CHEGADA: 0.0},
            "sbce": BANCO_MUNDIAL,
            "aie_nze": {a: round(v * deflator, 1) for a, v in AIE_NZE_2024.items()},
        },
        "coberturas": COBERTURAS,
        "fatores": f,
        "notas": ["fatores: t de CO2 por GJ, por litro do derivado sem biocombustível e por MWh."],
    }
    (RAIZ / "dados/parametros/calibracao_carbono.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )
    grupos = {
        "predios": "Residências, comércio e setor público",
        "industria": "Indústria",
        "transportes": "Transportes",
        "eletricidade": "Geração de eletricidade",
    }
    novas = {
        "variaveis": {
            "preco_carbono": {
                "descricao": "Preço de carbono do cenário",
                "unidade": "US$ de 2025/t CO2",
                "regioes": ["BR"],
                "setores": ["total"],
                "piso": 1.0,
            },
            "carbono_custo": {
                "descricao": "Preço de carbono pago por cada grupo (zero se não coberto)",
                "unidade": "R$ de 2025/t CO2",
                "regioes": ["BR"],
                "setores": list(grupos),
                "piso": 1.0,
            },
        }
    }
    atuais = set()
    for p in sorted((RAIZ / "config").glob("dimensoes*.yaml")):
        if p.name != "dimensoes_carbono.yaml":
            atuais |= set((yaml.safe_load(p.read_text("utf-8")) or {}).get("setores") or {})
    dims = {"setores": {k: v for k, v in grupos.items() if k not in atuais}}
    for nome, d in (("variaveis", novas), ("dimensoes", dims)):
        (RAIZ / f"config/{nome}_carbono.yaml").write_text(
            AVISO + yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=100), "utf-8"
        )

    def n(v: float, casas: int = 0) -> str:
        return f"{v:.{casas}f}".replace(".", ",")

    aie = cal["cenarios"]["aie_nze"]
    por_100 = 100 * cambio
    L = [
        "# Preço de carbono: cenários e fatores (gerado)",
        "",
        "Gerado por `scripts/calibrar_carbono.py`. US$ de 2025 por tonelada de CO2.",
        "",
        "| entrada `cenario_carbono` | de onde vem | 2035 | 2040 | 2050 |",
        "|---|---|---:|---:|---:|",
        "| `zero` | referência: não há preço em vigor | 0 | 0 | 0 |",
        f"| `sbce` | estudo da Fazenda e do Banco Mundial para o mercado regulado | "
        f"{n(30 * 6 / 11)} | 30 | 60 |",
        f"| `aie_nze` | cenário de emissões líquidas zero da AIE, grupo do Brasil | "
        f"{n(aie[2035])} | {n(aie[2040])} | {n(aie[2050])} |",
        "| um número, como `50` | escolha de quem roda | 50 | 50 | 50 |",
        "",
        f"O preço é zero até {ULTIMO_ZERO} e segue em linha reta entre os pontos. Um número é "
        f"alcançado em {ANO_CHEGADA} (hipótese).",
        "",
        f"- **AIE:** 125, 160 e 200 em dólar de 2024, para a eletricidade, na "
        f"[tabela 2.4]({FONTE_IEA}). O Brasil não tem preço nos cenários de políticas da AIE.",
        f"- **Fazenda e Banco Mundial:** 30 até 2040 e 60 até 2050, "
        f"[pela imprensa]({FONTE_BM}). Não li o estudo; o ano do dólar não é informado, e "
        "supus 2025.",
        "",
        "## Quem paga",
        "",
        "| entrada `cobertura_carbono` | grupos |",
        "|---|---|",
        "| `todos` | prédios, indústria, transportes e eletricidade |",
        "| `industria_e_eletricidade` | só esses dois |",
        "",
        f"A [proposta da Fazenda]({FONTE_FAZENDA}) de maio de 2026 começa pela indústria pesada, "
        "pelo petróleo e pela aviação (2027), segue com a eletricidade e outras indústrias (2029) "
        "e chega aos demais transportes em 2031, primeiro só com relato. Não diz se os "
        "combustíveis de carros e caminhões pagam.",
        "",
        f"## Quanto pesa: US$ 100 por tonelada (câmbio de {n(cambio, 2)})",
        "",
        "| combustível | t de CO2 | acréscimo |",
        "|---|---:|---:|",
    ]
    nomes = [
        ("gj", "gas", "gás natural", "GJ"),
        ("gj", "glp", "GLP", "GJ"),
        ("gj", "oleo_combustivel", "óleo combustível", "GJ"),
        ("litro", "gasolina_a", "gasolina A", "litro"),
        ("litro", "diesel_a", "diesel A", "litro"),
        ("mwh", "gas", "térmica a gás", "MWh"),
        ("mwh", "carvao", "térmica a carvão", "MWh"),
        ("mwh", "oleo", "térmica a óleo", "MWh"),
    ]
    for g, k, nome, u in nomes:
        v = f[g][k]
        casas = 0 if u == "MWh" else 2
        L.append(f"| {nome} | {n(v, 4)} por {u} | R$ {n(v * por_100, casas)} por {u} |")
    (RAIZ / "docs/estimacao/carbono.md").write_text("\n".join(L) + "\n", "utf-8")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
