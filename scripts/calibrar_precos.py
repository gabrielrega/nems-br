"""Calibra os preços da energia ao consumidor no ano base (fase 4, etapa 3).

Gera dados/parametros/calibracao_precos.yaml e config/variaveis_precos.yaml.

Fontes do ano base (2025):
- Gás natural: Boletim Mensal de Acompanhamento da Indústria de Gás Natural do MME, edição de
  setembro de 2025, seção "Preços e Competitividade" (valores transcritos abaixo, com a
  página de origem; o PDF não é baixável de forma automática daqui).
- GLP (botijão de 13 kg) e GNV: levantamento de preços da ANP, média mensal por UF de 2025
  (build/fontes/anp_precos_2013.xlsx, baixado por scripts/montar_base_fase2.py).
- Paridades de importação: IEM-BR (dados/parametros/iem_br.yaml).

    python scripts/calibrar_precos.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
ANO_BASE = 2025
AVISO = "# Gerado por scripts/calibrar_precos.py. Não edite à mão.\n"
BOLETIM_MME = (
    "https://www.gov.br/mme/pt-br/assuntos/secretarias/petroleo-gas-natural-e-biocombustiveis/"
    "publicacoes-1/boletim-mensal-de-acompanhamento-da-industria-de-gas-natural/2025/"
    "09-boletim-de-acompanhamento-da-industria-de-gas-natural-setembro-de-2025.pdf"
)
# Boletim MME, setembro de 2025 (US$/MMBtu). Consumidor final com tributos: industrial
# 20.000 m³/d, média de 2025; comercial (800 m³/mês) e residencial (12 m³/mês) de setembro,
# levados à média do ano pela razão com o industrial de setembro (19,440).
MME = {
    "industrial_media_2025": 18.60,
    "industrial_set": 19.440,
    "comercial_set": 30.651,
    "residencial_set": 40.738,
    # suprimento (sem tributos): contratos do Novo Mercado de Gás com as distribuidoras
    # (molécula e transporte), média dos quatro contratos citados: 10,445; 11,144; 11,545;
    # 9,942; gás boliviano na fronteira e GNL importado (FOB, Comexstat), médias de 2025
    "nacional": round((10.445 + 11.144 + 11.545 + 9.942) / 4, 4),
    "gasoduto": 6.42,
    "gnl": 13.49,
}
MMBTU_POR_M3 = 0.0373  # gás natural com PCS de referência de 9.400 kcal/m³
GJ_POR_MMBTU = 1.055056
REPASSE_GAS = 1.27  # tributos sobre o valor (ICMS 12% e PIS/Cofins 9,25%, "por dentro")
GLP_KG_P13 = 13.0
GLP_GJ_POR_KG = 0.04647  # PCI 11.100 kcal/kg (ANP)
GLP_KG_POR_BBL = 0.158987 * 552  # densidade 552 kg/m³
OC_GJ_POR_BBL = 0.158987 * 1000 * 0.04015  # densidade ~1 t/m³, PCI 9.590 kcal/kg


def _anp_2025() -> dict[str, float]:
    x = pd.read_excel(RAIZ / "build/fontes/anp_precos_2013.xlsx", header=None)
    i = next(i for i in range(30) if "PRODUTO" in [str(v).strip() for v in x.iloc[i]])
    x.columns = [str(c).strip() for c in x.iloc[i]]
    x = x.iloc[i + 1 :]
    x = x[pd.to_datetime(x["MÊS"]).dt.year == ANO_BASE]
    x["preco"] = pd.to_numeric(x["PREÇO MÉDIO REVENDA"], errors="coerce")
    x["postos"] = pd.to_numeric(x["NÚMERO DE POSTOS PESQUISADOS"], errors="coerce")
    out = {}
    for prod in ("GLP", "GNV"):
        y = x[x.PRODUTO == prod].dropna(subset=["preco", "postos"])
        out[prod] = float((y.preco * y.postos).sum() / y.postos.sum())
    return out


def main() -> int:
    iem = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
    f2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cg = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas.yaml").read_text("utf-8"))
    brent25, cambio25 = float(iem["brent_ano_base"]), float(f2["cambio_ano_base"])
    anp = _anp_2025()

    oferta = {
        "nacional": cg["oferta_nacional_mercado"],
        "gasoduto": cg["importacao_gasoduto"],
        "gnl": cg["importacao_gnl"],
    }
    origem = {o: MME[o] for o in oferta}
    suprimento = sum(origem[o] * oferta[o] for o in oferta) / sum(oferta.values())
    razao = MME["industrial_media_2025"] / MME["industrial_set"]
    segmento = {
        "industrial": MME["industrial_media_2025"],
        "comercial": round(MME["comercial_set"] * razao, 4),
        "residencial": round(MME["residencial_set"] * razao, 4),
        "gnv": round(anp["GNV"] / cambio25 / MMBTU_POR_M3, 4),
    }

    def paridade(p: str) -> float:  # R$/bbl
        return iem["derivados"][f"{p}_importacao"]["k"] * brent25 * cambio25

    glp_gj = anp["GLP"] / GLP_KG_P13 / GLP_GJ_POR_KG
    oc_par = paridade("oleo_combustivel")
    derivados = {
        "glp": {
            "preco_ano_base": round(glp_gj, 4),
            "paridade_ano_base": round(paridade("glp"), 4),
            "gj_por_bbl": round(GLP_KG_POR_BBL * GLP_GJ_POR_KG, 6),
            "repasse": 1.0,
        },
        "oleo_combustivel": {
            # sem preço público ao consumidor industrial: a paridade de importação é o preço
            "preco_ano_base": round(oc_par / OC_GJ_POR_BBL, 4),
            "paridade_ano_base": round(oc_par, 4),
            "gj_por_bbl": round(OC_GJ_POR_BBL, 6),
            "repasse": 1.0,
        },
    }
    cal = {
        "ano_base": ANO_BASE,
        "unidades": {
            "gas": "US$ de 2025/MMBtu",
            "preco_energia": "R$ de 2025/GJ",
            "paridade": "R$ de 2025/bbl",
        },
        "brent_ano_base": brent25,
        "cambio_ano_base": cambio25,
        "gas": {
            "preco_origem_ano_base": origem,
            "oferta_ano_base": oferta,
            "suprimento_ano_base": round(suprimento, 6),
            "segmento_ano_base": segmento,
            "repasse": REPASSE_GAS,
        },
        "derivados": derivados,
        "fontes": {
            "boletim_mme_gas": BOLETIM_MME,
            "anp_precos": "build/fontes/anp_precos_2013.xlsx (média de 2025 ponderada por postos)",
            "anp_glp_r_por_13kg": round(anp["GLP"], 4),
            "anp_gnv_r_por_m3": round(anp["GNV"], 4),
        },
        "notas": [
            "Gás por origem indexado ao Brent (contratos nacionais, Bolívia e GNL de longo "
            "prazo); o GNL spot não é modelado.",
            "Preço do gás nacional: contratos do Novo Mercado de Gás com as distribuidoras "
            "(molécula e transporte). Bolívia na fronteira e GNL FOB, sem transporte nem "
            "regaseificação.",
            "Repasse do gás 1,27: tributos sobre o valor; margens de distribuição fixas em "
            "reais de 2025.",
            "Óleo combustível: sem preço público ao consumidor industrial, o preço é a "
            "paridade de importação.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_precos.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )
    chaves = [
        "gas_industrial",
        "gas_comercial",
        "gas_residencial",
        "gnv",
        "glp",
        "oleo_combustivel",
    ]
    variaveis = {
        "gas_preco": {
            "descricao": "Preço do gás natural: por origem, custo médio de suprimento e ao "
            "consumidor por segmento (com tributos)",
            "unidade": "US$ de 2025/MMBtu",
            "regioes": ["BR"],
            "setores": [
                "nacional",
                "gasoduto",
                "gnl",
                "suprimento",
                "industrial",
                "comercial",
                "residencial",
                "gnv",
            ],
            "piso": 0.01,
        },
        "preco_energia": {
            "descricao": "Preço da energia ao consumidor, por energético e segmento",
            "unidade": "R$ de 2025/GJ",
            "regioes": ["BR"],
            "setores": chaves,
            "piso": 0.01,
        },
        "preco_energia_referencia": {
            "descricao": "Preço da energia na rodada de referência (pivô das demandas)",
            "unidade": "R$ de 2025/GJ",
            "regioes": ["BR"],
            "setores": chaves,
            "piso": 0.01,
        },
        "eletricidade_indice_combustivel": {
            "descricao": "Índice do custo do combustível das térmicas (2025 = 1)",
            "unidade": "índice (ano base = 1)",
            "regioes": ["BR"],
            "setores": ["gas", "oleo"],
            "piso": 0.01,
        },
    }
    rotulos = {
        "suprimento": "Custo médio de suprimento",
        "industrial": "Industrial",
        "comercial": "Comercial",
        "residencial": "Residencial",
        "gnv": "GNV",
        "gnl": "GNL importado",
        "gasoduto": "Gasoduto (Bolívia)",
        "nacional": "Nacional",
        "gas_industrial": "Gás natural, industrial",
        "gas_comercial": "Gás natural, comercial",
        "gas_residencial": "Gás natural, residencial",
        "oleo_combustivel": "Óleo combustível",
        "glp": "GLP",
        "gas": "Gás natural",
        "oleo": "Óleo",
    }
    (RAIZ / "config/variaveis_precos.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": variaveis}, allow_unicode=True, sort_keys=False),
        "utf-8",
    )
    existentes = set()
    for arq in (RAIZ / "config").glob("dimensoes*.yaml"):
        if arq.name != "dimensoes_precos.yaml":
            existentes |= set((yaml.safe_load(arq.read_text("utf-8")) or {}).get("setores") or {})
    novos = {k: v for k, v in rotulos.items() if k not in existentes}
    (RAIZ / "config/dimensoes_precos.yaml").write_text(
        AVISO + yaml.safe_dump({"setores": novos}, allow_unicode=True, sort_keys=False), "utf-8"
    )
    print(
        f"suprimento {suprimento:.3f} US$/MMBtu; segmentos {segmento}; GLP {glp_gj:.2f} "
        f"R$/GJ (P13 R$ {anp['GLP']:.2f}); paridade GLP {paridade('glp'):.1f} R$/bbl"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
