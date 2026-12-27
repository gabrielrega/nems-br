"""Calibra os preços da energia ao consumidor no ano base (fase 4, etapa 3).

Gera dados/parametros/calibracao_precos.yaml e config/variaveis_precos.yaml.

Fontes do ano base (2025):
- Gás natural: Boletim Mensal de Acompanhamento da Indústria de Gás Natural do MME, edição de
  setembro de 2025, seção "Preços e Competitividade" (valores transcritos abaixo, com a
  página de origem; o PDF não é baixável de forma automática daqui).
- GLP (botijão de 13 kg) e GNV: levantamento de preços da ANP, média mensal por UF de 2025
  (build/fontes/anp_precos_2013.xlsx, baixado por scripts/montar_base_fase2.py).
- Paridades de importação: IEM-BR (dados/parametros/iem_br.yaml).
- Eletricidade: Informativo Tarifário do Setor Elétrico 2025 do MME (tarifa média faturada
  por classe em dezembro de 2025 e custo da energia comprada pelas distribuidoras em 2025,
  transcritos abaixo); custos da capacidade nova do PDE 2035 (figuras 3-19 a 3-21) e
  capacidade por fonte do PDE (figuras 3-6 e 3-23).

    python scripts/calibrar_precos.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "scripts")]

from nemsbr.precos.modulos import custo_da_carteira  # noqa: E402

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
    # 9,942; gás boliviano na fronteira, média de 2025. O GNL importado é o do Anuário da ANP
    "nacional": round((10.445 + 11.144 + 11.545 + 9.942) / 4, 4),
    "gasoduto": 6.42,
}
# Valor médio do GNL importado (Anuário da ANP): docs/estimacao/preco_gas_mundial.md
GAS_MUNDIAL = "dados/base/mundo/gas_precos_anual.parquet"
# Transporte nos mesmos quatro contratos, US$/MMBtu: o gás da Bolívia e o GNL têm preço na fronteira
_TARIFA = round((2.058 + 2.058 + 1.760 + 1.561) / 4, 4)
TRANSPORTE = {"gasoduto": _TARIFA, "gnl": _TARIFA}
INFORMATIVO_TARIFARIO = (
    "https://www.gov.br/mme/pt-br/assuntos/secretarias/secretaria-nacional-energia-eletrica/"
    "informativo-tarifario-do-setor-eletrico/informativo-tarifario-do-setor-eletrico-ano-2025.pdf"
)
# Tarifa média faturada por classe, Brasil, dezembro de 2025 (R$/MWh), tabela 7 do Informativo
TARIFA_2025 = {
    "residencial": 746.42,
    "comercial": 828.28,
    "industrial": 785.53,
    "rural": 836.09,
    "publico": 788.58,
}
# Energia comprada pelas distribuidoras em 2025 (gráficos 4 e 5 do Informativo): custo
# (R$ mil, como impresso) e energia (MWh), por modalidade
ENERGIA_COMPRADA = {
    "ccear": (64_376_152.01, 240_048_400.40),
    "bilateral": (6_173_560.16, 16_648_697.03),
    "cota_angra": (4_009_879.35, 12_694_938.53),
    "cotas_lei_12783": (9_450_196.81, 46_299_007.78),
    "itaipu": (11_075_496.16, 47_502_646.00),
    "geracao_propria": (53_650.10, 223_093.74),
    "proinfa": (5_452_482.65, 6_823_809.74),
}
# Capacidade nova (PDE 2035, figuras 3-19 a 3-21): investimento (R$/kW), O&M fixo e encargos
# (R$/kW.ano) e vida útil (anos, hipótese); taxa de desconto de 8% a.a. real (hipótese)
TAXA_DESCONTO = 0.08
CUSTO_CAPACIDADE = {
    "solar": (3500, 60, 130, 25),  # fotovoltaica, faixa 2
    "eolica": (5500, 110, 150, 25),  # eólica onshore, faixa 2
    "gas": (4500, 190, 240, 25),  # gás natural, 100% flexível
    "biomassa": (4500, 100, 140, 25),  # bagaço de cana, faixa 2
    "hidro": (9000, 60, 150, 30),  # PCH, faixa 2
    "nuclear": (35000, 760, 820, 40),
    "carvao": (15000, 300, 900, 25),
    "oleo": (0, 0, 0, 20),  # sem expansão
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
    gm = pd.read_parquet(RAIZ / GAS_MUNDIAL)
    gnl = gm[(gm.serie == "brasil_gnl") & (gm.ano == ANO_BASE)].valor.item()
    origem = {"nacional": MME["nacional"], "gasoduto": MME["gasoduto"], "gnl": round(gnl, 4)}
    suprimento = custo_da_carteira({"transporte": TRANSPORTE}, origem, oferta)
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
    # --- eletricidade (EFP-BR) -------------------------------------------------------------
    import calibrar_eletricidade as ce_mod  # noqa: PLC0415

    from nemsbr.dados import mercado  # noqa: PLC0415

    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    ger = mercado._arquivo(final, "03_Geração Centralizada")
    existente = ce_mod._figura(ger, "Figura 3-6")
    indicativa = ce_mod._figura(ger, "Figura 3-23")
    cap25 = {}
    for fonte, (cols_e, cols_i) in ce_mod.PDE_FONTES.items():
        total = existente[cols_e].sum(axis=1) * 1e3
        if cols_i:
            total = total.add(
                indicativa[cols_i].sum(axis=1).reindex(total.index, fill_value=0), fill_value=0
            )
        cap25[fonte] = round(float(total.loc[ANO_BASE]), 1)
    crf = {}
    anuidade = {}
    for f, (capex, om, enc, vida) in CUSTO_CAPACIDADE.items():
        r = TAXA_DESCONTO
        crf[f] = r / (1 - (1 + r) ** -vida)
        anuidade[f] = round(capex * crf[f] + om + enc, 3)  # R$/kW.ano
    custo_energia = sum(v[0] for v in ENERGIA_COMPRADA.values()) * 1e3  # R$
    energia = sum(v[1] for v in ENERGIA_COMPRADA.values())  # MWh
    preco_energia25 = custo_energia / energia
    ce = yaml.safe_load((RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8"))
    geracao25 = {
        g: sum(sum(v["geracao_termica"][g]) / 12 for v in ce["subsistemas"].values())
        for g in ["nuclear", "carvao", "gas", "oleo"]
    }
    carga25 = sum(sum(v["carga"]) / 12 for v in ce["subsistemas"].values())
    eletricidade = {
        "tarifa_ano_base": TARIFA_2025,
        "custo_energia_ano_base": round(preco_energia25, 4),
        "carga_ano_base": round(carga25, 3),
        "geracao_termica_ano_base": {g: round(x, 3) for g, x in geracao25.items()},
        "custo_variavel_ano_base": ce["custo_variavel"],
        "capacidade_pde_ano_base": cap25,
        "anuidade_capacidade": anuidade,
        "taxa_desconto": TAXA_DESCONTO,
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
            "transporte": TRANSPORTE,
            "oferta_ano_base": oferta,
            "suprimento_ano_base": round(suprimento, 6),
            "segmento_ano_base": segmento,
            "repasse": REPASSE_GAS,
        },
        "derivados": derivados,
        "eletricidade": eletricidade,
        "fontes": {
            "informativo_tarifario_mme": INFORMATIVO_TARIFARIO,
            "boletim_mme_gas": BOLETIM_MME,
            "anp_precos": "build/fontes/anp_precos_2013.xlsx (média de 2025 ponderada por postos)",
            "anp_glp_r_por_13kg": round(anp["GLP"], 4),
            "anp_gnv_r_por_m3": round(anp["GNV"], 4),
        },
        "notas": [
            "Gás por origem indexado ao Brent (contratos nacionais, Bolívia e GNL de longo "
            "prazo); o GNL spot não é modelado.",
            "Preço do gás nacional: contratos do Novo Mercado de Gás com as distribuidoras "
            "(molécula e transporte). Bolívia na fronteira e GNL importado mais a tarifa "
            "de transporte dos mesmos contratos; a regaseificação fica fora, sem fonte pública.",
            "Repasse do gás 1,27: tributos sobre o valor; margens de distribuição fixas em "
            "reais de 2025.",
            "Óleo combustível: sem preço público ao consumidor industrial, o preço é a "
            "paridade de importação.",
            "Eletricidade: tarifa por custo médio. A energia existente fica no custo médio de "
            "compra das distribuidoras em 2025, constante em reais; somam-se a variação do "
            "custo variável das térmicas e a anuidade da capacidade nova do PDE; transmissão, "
            "distribuição e encargos ficam constantes por MWh.",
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
    classes = list(TARIFA_2025)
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
        "eletricidade_tarifa": {
            "descricao": "Tarifa média de eletricidade por classe (custo médio, EFP-BR)",
            "unidade": "R$ de 2025/MWh",
            "regioes": ["BR"],
            "setores": classes,
            "piso": 0.01,
        },
        "eletricidade_tarifa_referencia": {
            "descricao": "Tarifa de eletricidade na rodada de referência (pivô das demandas)",
            "unidade": "R$ de 2025/MWh",
            "regioes": ["BR"],
            "setores": classes,
            "piso": 0.01,
        },
        "eletricidade_custo": {
            "descricao": "Custo médio da energia elétrica por MWh de carga: total e parcelas",
            "unidade": "R$ de 2025/MWh",
            "regioes": ["BR"],
            "setores": ["total", "existente", "variavel", "capacidade_nova"],
            "piso": 0.01,
        },
        "eletricidade_indice_combustivel": {
            "descricao": "Índice do custo do combustível das térmicas (2025 = 1)",
            "unidade": "índice (ano base = 1)",
            "regioes": ["BR"],
            "setores": ["gas", "oleo", "carvao"],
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
        "rural": "Rural",
        "existente": "Energia existente (2025)",
        "variavel": "Variação do custo variável das térmicas",
        "capacidade_nova": "Capacidade nova",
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
    print(f"energia comprada 2025 {preco_energia25:.2f} R$/MWh; anuidades {anuidade}")
    print(
        f"suprimento {suprimento:.3f} US$/MMBtu; segmentos {segmento}; GLP {glp_gj:.2f} "
        f"R$/GJ (P13 R$ {anp['GLP']:.2f}); paridade GLP {paridade('glp'):.1f} R$/bbl"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
