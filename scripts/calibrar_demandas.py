"""Calibra as demandas setoriais (fase 4, etapa 2: análogos do RDM, CDM e IDM do NEMS).

Ano base: BEN 2026 (ano base 2025), consumo por setor e fonte, agrupado em grupos de fontes.
Trajetória de referência: PDE 2035 (capítulo 2, consumo final por setor e participação das
fontes; capítulo 1, valor adicionado por setor). Elasticidades: estimadas no histórico do BEN
contra o valor adicionado do IBGE (tabela 1620), com regras de reserva documentadas.

Forma de cada demanda (setor s, grupo de fontes g, ano t), com 2025 = base:

    D[s,g,t] = D[s,g,2025] · escala_s(t) · A_s(t)^ε[s,g] · E(t)^θ[s,g] · exp(τ[s,g,t])

E é o estoque de eletrodomésticos por domicílio (eletricidade residencial) ou a área construída
(eletricidade comercial), de nemsbr.demanda.edificios; nos demais, 1.
escala_s é o número de domicílios (residencial) ou 1; A_s é o índice da atividade do setor; na
indústria, a média dos índices de produção dos segmentos do BEN, pesada pelo consumo de cada um
no grupo de fontes (nemsbr.demanda.segmentos), com a produção implícita no PDE até 2035. τ é a
tendência autônoma (eficiência, troca de fontes), calibrada para que, com a atividade de
referência do PDE, a demanda siga o PDE até 2035. Depois de 2035, τ segue a inclinação média
de 2030–2035. Onde há estoque E, a inclinação que continua é a de τ + θ·ln E: a referência não
depende do estoque, que só age quando um cenário se afasta dela. É o mesmo papel do TPC
(technology possibility curve) do IDM.

Gera:
  dados/base/ibge/va_setorial.parquet           índice de volume do valor adicionado, anual
  dados/parametros/calibracao_demandas.yaml      bases, elasticidades, tendências, ligações
  dados/espelhos/premissas_demandas.parquet      atividade relativa ao PIB (com os segmentos
                                                 industriais) e habitantes por
                                                 domicílio (PDE 2035), 2025–2050
  config/variaveis_demandas.yaml e config/dimensoes_demandas.yaml
  docs/estimacao/demandas_br.md

    python scripts/calibrar_demandas.py
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
import yaml

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from nemsbr.dados import mercado  # noqa: E402
from nemsbr.demanda import edificios as ed  # noqa: E402
from nemsbr.demanda import segmentos as sg  # noqa: E402
from nemsbr.retro import gas as rg  # noqa: E402

ANO_BASE = 2025
ANOS = list(range(2025, 2051))
AVISO = "# Gerado por scripts/calibrar_demandas.py. Não edite à mão.\n"
URL_VA = (
    "https://apisidra.ibge.gov.br/values/t/1620/n1/all/v/583/p/all/c11255/"
    "90687,90691,90692,90693,90694,90695,90696,90707,90698"
)
SETORES_VA = {
    "Agropecuária - total": "agropecuaria",
    "Indústria - total": "industria",
    "Indústrias extrativas": "extrativa",
    "Indústrias de transformação": "transformacao",
    "Serviços - total": "servicos",
    "PIB a preços de mercado": "pib",
}

# Fontes do BEN -> grupo, por setor. O que não está listado vai para "outros".
GRUPOS = {
    "residencial": {
        "eletricidade": "eletricidade",
        "glp": "glp",
        "lenha": "lenha",
        "carvao_vegetal": "lenha",
        "gas_natural": "gas_natural",
    },
    "comercial": {"eletricidade": "eletricidade", "glp": "glp", "gas_natural": "gas_natural"},
    "publico": {"eletricidade": "eletricidade", "glp": "glp", "gas_natural": "gas_natural"},
    "agropecuario": {
        "oleo_diesel": "oleo_diesel",
        "biodiesel": "oleo_diesel",
        "lenha": "lenha",
        "carvao_vegetal": "lenha",
        "eletricidade": "eletricidade",
    },
    "industrial_total": {
        "gas_natural": "gas_natural",
        "carvao_vapor": "carvao",
        "carvao_metalurgico": "carvao",
        "coque_de_carvao_mineral": "carvao",
        "gas_de_cidade_e_de_coqueria": "carvao",
        "alcatrao": "carvao",
        "lenha": "lenha",
        "carvao_vegetal": "lenha",
        "produtos_da_cana": "cana",
        "eletricidade": "eletricidade",
        "glp": "glp",
        "oleo_diesel": "derivados_petroleo",
        "oleo_combustivel": "derivados_petroleo",
        "outras_secundarias_de_petroleo": "derivados_petroleo",
        "nafta": "derivados_petroleo",
        "querosene": "derivados_petroleo",
        "gasolina": "derivados_petroleo",
        "produtos_nao_energeticos_de_petroleo": "derivados_petroleo",
    },
    "consumo_final_nao_energetico": {
        "nafta": "nafta",
        "produtos_nao_energeticos_de_petroleo": "nao_energeticos_petroleo",
        "gas_natural": "gas_natural",
    },
    "setor_energetico": {
        "produtos_da_cana": "cana",
        "gas_natural": "gas_natural",
        "outras_secundarias_de_petroleo": "derivados_petroleo",
        "oleo_combustivel": "derivados_petroleo",
        "oleo_diesel": "oleo_diesel",
        "gas_de_cidade_e_de_coqueria": "carvao",
        "eletricidade": "eletricidade",
    },
    # Só o que o TDM-BR não modela: gás natural veicular e eletricidade (ferrovias e metrôs).
    "transportes_total": {"gas_natural": "gas_natural", "eletricidade": "eletricidade"},
}
NOME_SETOR = {  # setor do BEN -> nome no modelo
    "residencial": "residencial",
    "comercial": "comercial",
    "publico": "publico",
    "agropecuario": "agropecuario",
    "industrial_total": "industrial",
    "consumo_final_nao_energetico": "nao_energetico",
    "setor_energetico": "setor_energetico",
    "transportes_total": "transportes_complemento",
}
SO_GRUPOS_LISTADOS = {"transportes_total"}  # nesses, o resto não entra no módulo

# Atividade que move cada setor e elasticidade fixa (IDM: produção × consumo por unidade).
ATIVIDADE = {
    "residencial": "pib_per_capita",
    "comercial": "servicos",
    "publico": "servicos",
    "agropecuario": "agropecuaria",
    "industrial": "segmentos",  # média dos segmentos, com pesos por grupo de fontes
    "nao_energetico": "transformacao",
    "transportes_complemento": "pib",
}
# Setor energético: cada grupo segue a atividade da oferta que o consome. Motores e elasticidades
# escolhidos em scripts/avaliar_energetico.py (docs/estimacao/setor_energetico.md).
ATIVIDADE_ENERGETICO = {
    "cana": "etanol_cana",
    "gas_natural": "refino",
    "derivados_petroleo": "refino",
    "oleo_diesel": "ep",
    "carvao": "transformacao",
    "eletricidade": "energetico_composto",
    "outros": "energetico_composto",
}
ELASTICIDADE_ENERGETICO = {"oleo_diesel": 0.0}  # as demais, 1
OFERTAS_COMPOSTO = ["refino", "ep", "etanol_cana"]  # média simples

# Colunas do PDE (participações ou níveis) que dão a trajetória de cada grupo.
PDE_GRUPO = {
    "residencial": (
        "Figura 2-9",
        {
            "eletricidade": "Eletricidade",
            "glp": "GLP",
            "lenha": "Lenha",
            "gas_natural": "Outros",
            "outros": "Outros",
        },
    ),
    "comercial": (
        "Figura 2-13",
        {
            "eletricidade": "Eletricidade",
            "glp": "GLP",
            "gas_natural": "Gás Natural",
            "outros": "Outros",
        },
    ),
    "publico": (
        "Figura 2-13",
        {
            "eletricidade": "Eletricidade",
            "glp": "GLP",
            "gas_natural": "Gás Natural",
            "outros": "Outros",
        },
    ),
    "agropecuario": (
        "Figura 2-15",
        {
            "oleo_diesel": "Óleo diesel",
            "lenha": "Lenha",
            "eletricidade": "Eletricidade",
            "outros": "Outros",
        },
    ),
    "industrial": (
        "Figura 2-4",
        {
            "gas_natural": "Gás Natural",
            "carvao": "Carvão Mineral",
            "lenha": "Lenha e Carvão",
            "cana": "Derivados da Cana",
            "eletricidade": "Eletricidade",
            "glp": "Derivados de Petróleo",
            "derivados_petroleo": "Derivados de Petróleo",
            "outros": "Demais Fontes",
        },
    ),
    "transportes_complemento": (
        "Figura 2-7",
        {"gas_natural": "Gás Natural", "eletricidade": "Eletricidade"},
    ),
}
TOTAL_PDE = {  # coluna da figura 2-2 (milhões tep) com o total do setor
    "residencial": "Residencial",
    "comercial": "Comercial",
    "publico": "Público",
    "agropecuario": "Agropecuário",
    "industrial": "Industrial",
    "nao_energetico": "Consumo Final Não",
    "setor_energetico": "Setor Energético",
}

# Elasticidades-preço de longo prazo (etapa 3), aplicadas à razão entre o preço do ano e o da
# rodada de referência, com defasagem distribuída 0,5/0,35/0,15 (a do RDM, resd.f:4272).
# Eletricidade: Schmidt e Lima (2004), longo prazo (residencial −0,085; comercial −0,174;
# industrial −0,545); público e rural com a comercial. Gás e GLP nos edifícios: a do RDM
# (−0,15). Indústria, GNV e cruzadas: hipóteses do NEMS-BR, a reestimar na fase 5.
ELASTICIDADES_PRECO = {
    ("residencial", "eletricidade"): {"eletricidade_residencial": -0.085},
    ("residencial", "gas_natural"): {"gas_residencial": -0.15, "glp": 0.10},
    ("residencial", "glp"): {
        "glp": -0.15,
        "gas_residencial": 0.05,
        "eletricidade_residencial": 0.05,
    },
    ("residencial", "lenha"): {"glp": 0.20},
    ("comercial", "eletricidade"): {"eletricidade_comercial": -0.174},
    ("comercial", "gas_natural"): {"gas_comercial": -0.15, "glp": 0.10},
    ("comercial", "glp"): {"glp": -0.15, "gas_comercial": 0.10},
    ("publico", "eletricidade"): {"eletricidade_publico": -0.174},
    ("publico", "gas_natural"): {"gas_comercial": -0.15, "glp": 0.10},
    ("publico", "glp"): {"glp": -0.15, "gas_comercial": 0.10},
    ("agropecuario", "eletricidade"): {"eletricidade_rural": -0.174},
    ("industrial", "eletricidade"): {"eletricidade_industrial": -0.545, "gas_industrial": 0.05},
    ("industrial", "gas_natural"): {
        "gas_industrial": -0.30,
        "oleo_combustivel": 0.20,
        "eletricidade_industrial": 0.10,
    },
    ("industrial", "derivados_petroleo"): {"oleo_combustivel": -0.20, "gas_industrial": 0.10},
    ("industrial", "glp"): {"glp": -0.20, "gas_industrial": 0.10},
    ("nao_energetico", "gas_natural"): {"gas_industrial": -0.20},
    ("transportes_complemento", "gas_natural"): {"gnv": -0.30},
}
DEFASAGEM_PRECO = ed.DEFASAGEM_PRECO

# Elasticidade-renda da eletricidade residencial: Schmidt e Lima (2004), longo prazo, 0,539.
ELASTICIDADE_LITERATURA = {("residencial", "eletricidade"): 0.539}
# Estoque que move a eletricidade dos edifícios, atividade já descontada e início da amostra.
# Escolha em scripts/avaliar_edificios.py (docs/estimacao/eletricidade_edificios.md).
ESTOQUES = {
    ("residencial", "eletricidade"): ("eletrodomesticos", "pib_per_capita", 2002),
    ("comercial", "eletricidade"): ("area_comercial", "servicos", 2006),
}
# Cocção nas casas: GLP e lenha seguem a população, e a lenha cai com a renda (elasticidade
# estimada com a do preço do GLP fixa). Escolha em scripts/avaliar_coccao.py
# (docs/estimacao/coccao_residencial.md).
ESCALA_GRUPO = {("residencial", "glp"): "populacao", ("residencial", "lenha"): "populacao"}
INICIO_COCCAO = 2002
T_MINIMO = 1.7  # |t| para aceitar a estimativa própria (cerca de 10%)


def _baixar(nome: str, url: str) -> tuple[Path, str]:
    destino = RAIZ / "build/fontes" / nome
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        with urllib.request.urlopen(url, timeout=120) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return destino, hashlib.sha256(destino.read_bytes()).hexdigest()


def _figura(arquivo: bytes, aba: str) -> pd.DataFrame:
    """Aba de figura do PDE: devolve a tabela com a primeira coluna (Ano) como índice."""
    bruto = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None)
    i = next(i for i in range(3, 12) if str(bruto.iat[i, 0]).strip() in ("Ano", "Classe"))
    df = bruto.iloc[i + 1 :].dropna(how="all").dropna(axis=1, how="all")
    df.columns = [str(c).strip() for c in bruto.iloc[i, : len(df.columns)]]
    df = df[pd.to_numeric(df.iloc[:, 0], errors="coerce").notna()]
    return df.astype(float).set_index(df.columns[0]).rename(index=int)


def _coluna(df: pd.DataFrame, trecho: str) -> pd.Series:
    achadas = [c for c in df.columns if c.startswith(trecho)]
    if len(achadas) != 1:
        raise ValueError(f"esperava uma coluna começando com '{trecho}', achei {achadas}")
    return df[achadas[0]]


def _interpolar_log(s: pd.Series, anos: list[int]) -> pd.Series:
    """Interpola em log entre os anos dados (participações do PDE só em 2025, 2030, 2035)."""
    s = s.astype(float).clip(lower=1e-9)
    return pd.Series(np.exp(np.interp(anos, s.index.astype(int), np.log(s.values))), index=anos)


def _va_anual(caminho: Path) -> pd.DataFrame:
    dados = json.loads(caminho.read_text("utf-8"))[1:]
    v = pd.DataFrame(
        [(r["D3C"][:4], r["D4N"], r["V"]) for r in dados if r["V"] not in ("-", "...", "X")],
        columns=["ano", "setor", "valor"],
    )
    v["ano"] = v["ano"].astype(int)
    v["valor"] = v["valor"].astype(float)
    n = v.groupby(["setor", "ano"])["valor"].count()
    v = v.groupby(["setor", "ano"])["valor"].mean()[n == 4].reset_index()  # anos completos
    v["setor"] = v["setor"].map(SETORES_VA)
    return v.dropna()


def _ben_grupos(ben: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Consumo por setor do modelo e grupo de fontes, todos os anos (10³ tep)."""
    fontes_fora = {"total", "energia_primaria_total", "energia_secundaria_total"}
    out = {}
    for conta, mapa in GRUPOS.items():
        x = ben[(ben.conta_id == conta) & ~ben.fonte_id.isin(fontes_fora)].copy()
        if conta in SO_GRUPOS_LISTADOS:
            x = x[x.fonte_id.isin(mapa)]
        x["grupo"] = x.fonte_id.map(mapa).fillna("outros")
        out[NOME_SETOR[conta]] = x.pivot_table(
            index="ano", columns="grupo", values="valor", aggfunc="sum"
        ).fillna(0.0)
    return out


def _estimar(ben_g: dict[str, pd.DataFrame], va: pd.DataFrame, pop: pd.Series) -> list[dict]:
    """Elasticidade em primeiras diferenças, 2001–2025, com dummy de 2020–2021."""
    vas = va.pivot_table(index="ano", columns="setor", values="valor")
    casos = [
        ("residencial", "eletricidade", "pib", True),
        ("residencial", "glp", "pib", True),
        ("comercial", "eletricidade", "servicos", False),
        ("comercial", "glp", "servicos", False),
        ("publico", "eletricidade", "servicos", False),
        ("publico", "glp", "servicos", False),
    ]
    res = []
    for setor, grupo, ativ, per_capita in casos:
        e = ben_g[setor][grupo]
        a = vas[ativ]
        if per_capita:
            e, a = e / pop, a / pop
        df = pd.DataFrame({"de": np.log(e).diff(), "da": np.log(a).diff()}).dropna()
        df = df[(df.index >= 2001) & (df.index <= ANO_BASE)]
        df["covid"] = df.index.isin([2020, 2021]).astype(float)
        r = smf.ols("de ~ da + covid", df).fit()
        res.append(
            {
                "setor": setor,
                "grupo": grupo,
                "atividade": "PIB per capita" if per_capita else "VA serviços",
                "eps": float(r.params["da"]),
                "ep": float(r.bse["da"]),
                "t": float(r.tvalues["da"]),
                "n": int(r.nobs),
            }
        )
    return res


def _elasticidade(setor: str, grupo: str, estimadas: dict) -> tuple[float, str]:
    """Regras (docs/estimacao/demandas_br.md): estimativa própria se |t| ≥ 1,7 e 0 ≤ ε ≤ 2;
    senão literatura; senão 0 (residencial, a não ser a eletricidade: o consumo segue o número
    de domicílios) ou 1 (consumo proporcional à atividade, como no IDM)."""
    if setor == "residencial" and grupo == "lenha":
        return round(estimadas[(setor, grupo)]["eps"], 3), "estimada em níveis, por habitante"
    if setor == "residencial" and grupo == "glp":
        return 0.0, "regra: segue a população"
    if setor == "publico" and grupo == "eletricidade":
        return round(estimadas[(setor, grupo)]["eps"], 3), "estimada em níveis"
    est = estimadas.get((setor, grupo))
    if est and abs(est["t"]) >= T_MINIMO and 0 <= est["eps"] <= 2:
        return round(est["eps"], 3), "estimada"
    if (setor, grupo) in ELASTICIDADE_LITERATURA:
        return ELASTICIDADE_LITERATURA[(setor, grupo)], "literatura (Schmidt e Lima, 2004)"
    if setor == "residencial":
        return 0.0, "regra: segue o número de domicílios"
    return 1.0, "regra: proporcional à atividade (IDM)"


def _estimar_lenha(painel: pd.DataFrame) -> dict:
    """Elasticidade-renda da lenha por habitante, em níveis, descontado o preço do GLP."""
    ln = np.log(painel)
    eta = ELASTICIDADES_PRECO[("residencial", "lenha")]["glp"]
    y = ln["lenha"] - eta * ln["preco_glp"]
    e = ed.estimar(y, ln["pib_per_capita"], INICIO_COCCAO, ANO_BASE)
    return {"setor": "residencial", "grupo": "lenha", "eps": e["coef"], **e}


def _estimar_publico(painel: pd.DataFrame) -> dict:
    """Elasticidade da eletricidade dos prédios públicos aos serviços, em níveis (longo prazo). A de
    primeiras diferenças é de curto prazo e deixa o consumo abaixo do observado."""
    ln = np.log(painel)
    e = ed.estimar(ln["publico"], ln["servicos"], 2001, ANO_BASE)
    return {"setor": "publico", "grupo": "eletricidade", "eps": e["coef"], **e}


def _estimar_estoques(painel: pd.DataFrame, estimadas: dict) -> tuple[dict, dict]:
    """θ de cada estoque, com a elasticidade da atividade fixa na que o modelo usa, e a elasticidade
    das vendas de eletrodomésticos por domicílio ao PIB per capita (primeiras diferenças)."""
    ln = np.log(painel)
    theta = {}
    for (s, g), (indice, ativ, ini) in ESTOQUES.items():
        eps, _ = _elasticidade(s, g, estimadas)
        theta[(s, g)] = ed.estimar(ln[s] - eps * ln[ativ], ln[indice], ini, ANO_BASE)
    vendas = pd.Series(ed.ler_vendas(RAIZ))
    por_dom = np.log(vendas) - ln["domicilios"]
    return theta, ed.estimar(por_dom, ln["pib_per_capita"], 2000, ANO_BASE, diferencas=True)


def _efeito_intensidade(dem: bytes) -> float:
    """Efeito intensidade do consumo industrial, 2025–2035, 10³ tep (PDE, figura 2-3)."""
    bruto = pd.read_excel(io.BytesIO(dem), sheet_name="Figura 2-3", header=None)
    linha = bruto[bruto.iloc[:, 0].astype(str).str.strip() == "Intensidade"].iloc[0, 1:]
    valores = pd.to_numeric(linha, errors="coerce").dropna()
    if len(valores) != 2:
        raise ValueError("figura 2-3: esperava o efeito intensidade de dois quinquênios")
    return float(valores.sum())


def _taxa(dln: float) -> str:
    """Variação em log de dez anos -> taxa média anual."""
    return f"{100 * (np.exp(dln / 10) - 1):+.1f}%".replace(".", ",")


def main() -> int:  # noqa: PLR0915
    hoje = date.today().isoformat()
    # --- dados -------------------------------------------------------------------------
    caminho_va, sha_va = _baixar("ibge_va_setorial.json", URL_VA)
    va = _va_anual(caminho_va)
    (RAIZ / "dados/base/ibge").mkdir(parents=True, exist_ok=True)
    va.to_parquet(RAIZ / "dados/base/ibge/va_setorial.parquet", index=False)
    fontes = yaml.safe_load((RAIZ / "dados/base/fontes.yaml").read_text("utf-8"))
    fontes["ibge_va_setorial"] = {
        "tabela": "SIDRA 1620, índice de volume trimestral (média 1995 = 100), média anual",
        "url": URL_VA,
        "sha256": sha_va,
        "baixado_em": hoje,
        "unidade": "índice",
    }
    texto = (RAIZ / "dados/base/fontes.yaml").read_text("utf-8")
    cab = "".join(linha for linha in texto.splitlines(keepends=True) if linha.startswith("#"))
    if "calibrar_demandas" not in cab:
        cab += "# Entrada ibge_va_setorial acrescentada por scripts/calibrar_demandas.py.\n"
    (RAIZ / "dados/base/fontes.yaml").write_text(
        cab + yaml.safe_dump(fontes, allow_unicode=True, sort_keys=False), "utf-8"
    )

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben_g = _ben_grupos(ben)
    pop_hist = pd.read_parquet(RAIZ / "dados/base/ibge/populacao_estimada.parquet")
    pop_hist = pop_hist.set_index("ano")["populacao"]

    final = mercado.ler_zip(RAIZ / "build/fontes/pde_relatorio_final.zip")
    eco = mercado._arquivo(final, "01_Economia e Demografia")
    dem = mercado._arquivo(final, "02_Demanda de Energia")
    gas = mercado._arquivo(final, "07_Gás Natural")
    bio = mercado._arquivo(final, "08_Oferta")
    efi = mercado._arquivo(final, "09_Efici")
    f11 = _figura(eco, "Figura 1-1")
    f22 = _figura(dem, "Figura 2-2")
    f76 = _figura(gas, "Figura 7-6")

    # --- atividade de referência (PDE, capítulo 1) ---------------------------------------
    def taxas(aba: str) -> pd.DataFrame:
        bruto = pd.read_excel(io.BytesIO(eco), sheet_name=aba, header=None)
        i = next(i for i in range(3, 12) if str(bruto.iat[i, 0]).strip() == "Ano")
        df = bruto.iloc[i + 1 :].dropna(how="all").dropna(axis=1, how="all")
        df.columns = [str(c).strip() for c in bruto.iloc[i, : len(df.columns)]]
        return df.set_index("Ano")

    f19, f110 = taxas("Figura 1-9"), taxas("Figura 1-10")
    tx = {
        "pib": _coluna(f19, "PIB"),
        "agropecuaria": _coluna(f19, "Agropecuária"),
        "servicos": _coluna(f19, "Serviços"),
        "transformacao": _coluna(f110, "Transformação"),
        "extrativa": _coluna(f110, "Extrativa"),
    }

    def caminho(s: pd.Series) -> pd.Series:
        """Índice (2025 = 1) com as taxas de 2025–2030 e 2030–2035; depois, a de 2030–2035."""
        g1, g2 = float(s["2025-2030"]), float(s["2030-2035"])
        v, out = 1.0, {}
        for a in ANOS:
            out[a] = v
            v *= 1 + (g1 if a < 2030 else g2)
        return pd.Series(out)

    idx_ref = {k: caminho(s) for k, s in tx.items()}

    # produção dos segmentos industriais, implícita no consumo por segmento do PDE
    f96 = _figura(efi, "Figura 9-6")
    acucar_pde = _coluna(_figura(bio, "Figura 8-5"), "Produção Total")
    dln_prod, partes_ind = sg.producao_pde(
        pd.read_parquet(RAIZ / "dados/base/pde2035/industria_segmentos.parquet").pivot(
            index="ano", columns="segmento", values="mil_tep"
        ),
        pd.DataFrame({k: _coluna(f96, c) for k, c in sg.CONSUMO_ESPECIFICO.items()}),
        acucar_pde,
        _efeito_intensidade(dem),
    )
    for k in sg.INDICES:
        idx_ref[k] = pd.Series({a: float(np.exp(dln_prod[k] * (a - ANO_BASE) / 10)) for a in ANOS})
    taxa_acucar = float(acucar_pde.loc[2035] / acucar_pde.loc[2030]) ** (1 / 5)
    idx_ref["ind_acucar"] = pd.Series(
        {
            a: float(acucar_pde.loc[min(a, 2035)] / acucar_pde.loc[ANO_BASE])
            * taxa_acucar ** max(a - 2035, 0)
            for a in ANOS
        }
    )
    pib_ref = pd.read_parquet(RAIZ / "dados/espelhos/premissas_fase2.parquet")
    pib_ref = pib_ref[(pib_ref.variavel == "pib_referencia")].set_index("ano")["valor"]
    pop_ref = pd.read_parquet(RAIZ / "dados/espelhos/premissas_fase2.parquet")
    pop_ref = pop_ref[(pop_ref.variavel == "populacao") & (pop_ref.regiao == "BR")]
    pop_ref = pop_ref.set_index("ano")["valor"]
    desvio_pib = float((pib_ref.loc[2035] / idx_ref["pib"].loc[2035]) - 1)
    # relativo ao PIB: a atividade no modelo é pib_indice × relativa (cenários de PIB passam)
    relativa = {k: idx_ref[k] / idx_ref["pib"] for k in idx_ref if k != "pib"}
    hab = _coluna(f11, "Habitantes por domic")
    ult = int(hab.index.max())
    taxa_hab = (hab.loc[ult] / hab.loc[ult - 5]) ** (1 / 5)
    hab = pd.Series(
        {a: float(hab.loc[a]) if a <= ult else hab.loc[ult] * taxa_hab ** (a - ult) for a in ANOS}
    )

    # índices de referência por setor (2025 = 1), com o PIB das premissas
    cons_seg = sg.consumo_por_indice(ben, ANO_BASE, GRUPOS["industrial_total"])
    pib = pib_ref.reindex(ANOS)
    pop_i = pop_ref.reindex(ANOS) / pop_ref.loc[ANO_BASE]
    dom = pop_i * hab.loc[ANO_BASE] / hab
    ativ_ref = {
        "pib": pib,
        "pib_per_capita": pib / pop_i,
        **{k: pib * v for k, v in relativa.items()},
    }

    # --- estimação --------------------------------------------------------------------------
    estim = _estimar(ben_g, va, pop_hist)
    est_d = {(e["setor"], e["grupo"]): e for e in estim}

    # --- estoques dos edifícios --------------------------------------------------------------
    painel = ed.painel(RAIZ, ben_g, ANO_BASE)
    lenha = _estimar_lenha(painel)
    est_d[("residencial", "lenha")] = lenha
    publico = _estimar_publico(painel)
    est_d[("publico", "eletricidade")] = publico
    theta, el_vendas = _estimar_estoques(painel, est_d)
    serv = painel["servicos"] / painel["servicos"].loc[ANO_BASE]
    area = ed.prolongar_area(ed.ler_area(RAIZ), serv, ANO_BASE)
    vendas = ed.completar_vendas(ed.ler_vendas(RAIZ))
    cal_ed = {
        "elasticidade_vendas": round(el_vendas["coef"], 3),
        "obra_por_servicos": round(ed.obra_por_servicos(ed.ler_area(RAIZ), serv), 4),
        "area_ano_base": round(float(area.loc[ANO_BASE]), 2),
        "vendas": {a: round(v, 4) for a, v in vendas.items()},
    }
    proj = ed.Projecao(cal_ed, ANO_BASE)
    est_ref = pd.DataFrame(
        {
            t: proj.rodar(
                t,
                float(dom.loc[t]),
                float(ativ_ref["pib_per_capita"].loc[t]),
                float(ativ_ref["servicos"].loc[t]),
            )
            for t in ANOS
        }
    ).T

    # --- trajetória do PDE por setor e grupo (2025–2035) ----------------------------------
    anos_pde = list(range(ANO_BASE, 2036))
    total_pde = {s: _coluna(f22, c).reindex(anos_pde) for s, c in TOTAL_PDE.items()}
    alvo: dict[str, dict[str, pd.Series]] = {}  # índice 2025 = 1
    for s, tab in ben_g.items():
        base = tab.loc[ANO_BASE]
        base = base[base > 0]
        if s in PDE_GRUPO:
            aba, mapa = PDE_GRUPO[s]
            fig = _figura(dem, aba)
            colunas = {g: _coluna(fig, c) for g, c in mapa.items()}
            if s == "transportes_complemento":  # níveis por fonte
                alvo[s] = {
                    g: _interpolar_log(colunas[g], anos_pde) / float(colunas[g].loc[ANO_BASE])
                    for g in base.index
                }
                continue
            # razão de participação do PDE aplicada à composição do BEN, total do PDE
            rho = {
                g: _interpolar_log(colunas[g], anos_pde) / float(colunas[g].loc[ANO_BASE])
                for g in base.index
            }
            pesos = pd.DataFrame({g: base[g] * rho[g] for g in base.index})
            comp = pesos.div(pesos.sum(axis=1), axis=0)
            # total do setor sempre da figura 2-2 (a soma da figura 2-15, em níveis, não bate
            # com ela; da 2-15 só se usa a composição)
            tot = total_pde[s] / total_pde[s].loc[ANO_BASE]
            alvo[s] = {g: tot * comp[g] / comp[g].loc[ANO_BASE] for g in base.index}
        elif s == "nao_energetico":
            tot = total_pde[s] / total_pde[s].loc[ANO_BASE]
            alvo[s] = {g: tot for g in base.index}

    def _escala(s: str, g: str) -> pd.Series:
        if (s, g) in ESCALA_GRUPO:
            return pop_i
        return dom if s == "residencial" else pd.Series(1.0, index=ANOS)

    # --- tendências --------------------------------------------------------------------------
    setores_cal: dict[str, dict] = {}
    fontes_elast = []
    for s, tab in ben_g.items():
        base = tab.loc[ANO_BASE]
        base = base[base > 0]
        grupos = {}
        for g, b in base.items():
            if s == "setor_energetico":
                grupos[g] = {
                    "base": round(float(b), 3),
                    "atividade": ATIVIDADE_ENERGETICO.get(g, "energetico_composto"),
                    "elasticidade": ELASTICIDADE_ENERGETICO.get(g, 1.0),
                    "tendencia": [0.0] * len(ANOS),
                }
                continue
            eps, origem = _elasticidade(s, g, est_d)
            fontes_elast.append((s, g, eps, origem))
            ativ = sg.pesos(cons_seg[g]) if s == "industrial" else ATIVIDADE[s]
            a = sg.atividade_do_grupo(ativ, ativ_ref.__getitem__)
            escala = _escala(s, g)
            tau = (
                np.log(alvo[s][g])
                - np.log(escala.reindex(anos_pde))
                - eps * np.log(a.reindex(anos_pde))
            )
            estoque = None
            if (s, g) in ESTOQUES:
                estoque = {
                    "indice": ESTOQUES[(s, g)][0],
                    "elasticidade": round(theta[(s, g)]["coef"], 3),
                }
            inclinacao = float(tau.loc[2035] - tau.loc[2030]) / 5
            serie = [
                float(tau.loc[t]) if t <= 2035 else float(tau.loc[2035]) + inclinacao * (t - 2035)
                for t in ANOS
            ]
            if estoque:  # desconta o estoque de referência em todos os anos (nota c de DEM-3)
                efeito = estoque["elasticidade"] * np.log(est_ref[estoque["indice"]])
                serie = [x - float(efeito.loc[t]) for x, t in zip(serie, ANOS, strict=True)]
            grupos[g] = {
                "base": round(float(b), 3),
                "atividade": ativ,
                "elasticidade": eps,
                "tendencia": [round(x, 6) for x in serie],
            }
            if (s, g) in ESCALA_GRUPO:
                grupos[g]["escala"] = ESCALA_GRUPO[(s, g)]
            if estoque:
                grupos[g]["estoque"] = estoque
            if (s, g) in ELASTICIDADES_PRECO:
                grupos[g]["precos"] = ELASTICIDADES_PRECO[(s, g)]
        setores_cal[s] = {"escala": "domicilios" if s == "residencial" else None, "grupos": grupos}

    # --- ligações com a oferta --------------------------------------------------------------
    ref = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    f2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    cg = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas.yaml").read_text("utf-8"))
    carga_refino = sum(float(r["carga"]) for r in ref["refinarias"].values())
    pesos_composto = {k: 1 / len(OFERTAS_COMPOSTO) for k in OFERTAS_COMPOSTO}

    # eletricidade: consumo de referência e razão para a carga do SIN (PDE, figura 2-25)
    def consumo_ref(grupo: str) -> pd.Series:
        tot = pd.Series(0.0, index=ANOS)
        for s, c in setores_cal.items():
            gcal = c["grupos"].get(grupo)
            if not gcal:
                continue
            if s == "setor_energetico":
                ind = total_pde[s] / total_pde[s].loc[ANO_BASE]
                ult = ind.loc[2035] / ind.loc[2030]
                serie = pd.Series(
                    {t: ind.loc[min(t, 2035)] * ult ** (max(t - 2035, 0) / 5) for t in ANOS}
                )
            else:
                a = sg.atividade_do_grupo(gcal["atividade"], ativ_ref.__getitem__)
                escala = _escala(s, grupo)
                serie = (
                    escala
                    * a ** gcal["elasticidade"]
                    * np.exp(pd.Series(gcal["tendencia"], index=ANOS))
                )
                if "estoque" in gcal:
                    e = gcal["estoque"]
                    serie = serie * est_ref[e["indice"]] ** e["elasticidade"]
            tot = tot + gcal["base"] * serie
        return tot

    c_el = consumo_ref("eletricidade")
    pe = pd.read_parquet(RAIZ / "dados/espelhos/premissas_eletricidade.parquet")
    carga_pde = pe[pe.variavel == "eletricidade_indice_carga"].set_index("ano")["valor"]
    razao = carga_pde.reindex(ANOS) / (c_el / c_el.loc[ANO_BASE])
    razao = pd.Series({t: float(razao.loc[min(t, 2035)]) for t in ANOS})

    # gás: demanda de mercado = não térmica (deste módulo) + térmica (BEN)
    # O consumo final de gás do BEN (41,5 milhões m³/d em 2025) não inclui a cogeração e a
    # autoprodução, que o BEN conta como transformação e o PDE põe na demanda não térmica.
    # Por isso a parte térmica é a das centrais de serviço público do BEN e a não térmica é o
    # resto da demanda de mercado de 2025, que cresce com o consumo final de gás deste módulo. O
    # PDE dá 12 milhões m³/d para as térmicas em 2025, o que exigiria 75% de eficiência para a
    # geração a gás do ONS; dele fica só o índice das rodadas sem o despacho.
    c_gas = consumo_ref("gas_natural")
    fator = cg["tep_por_mil_m3_ben"] * 365  # 10³ tep/ano por milhão m³/d
    term = _coluna(f76, "Demanda Total Média") - (
        _coluna(f76, "Demanda Industrial")
        + _coluna(f76, "Gás de Uso")
        + _coluna(f76, "Demanda de Refinarias")
    )
    taxa_t = (term.loc[2035] / term.loc[2030]) ** (1 / 5)
    term_i = pd.Series(
        {t: float(term.loc[min(t, 2035)]) * taxa_t ** max(t - 2035, 0) for t in ANOS}
    ) / float(term.loc[ANO_BASE])
    termica25 = float(
        rg.balanco(
            ben,
            pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet"),
            pd.read_parquet(RAIZ / "dados/base/anp/gas_importacao_anual.parquet"),
            [ANO_BASE],
        ).termico[ANO_BASE]
    )
    nao_termica25 = cg["demanda_mercado"] - termica25
    final_gas25 = float(c_gas.loc[ANO_BASE]) / fator

    c_glp = consumo_ref("glp")
    glp25 = float(c_glp.loc[ANO_BASE])

    ce = yaml.safe_load((RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8"))
    gas_eletrico25 = sum(sum(v["geracao_termica"]["gas"]) / 12 for v in ce["subsistemas"].values())
    cal = {
        "ano_base": ANO_BASE,
        "anos": [ANOS[0], ANOS[-1]],
        "unidade": "10³ tep/ano",
        "defasagem_preco": DEFASAGEM_PRECO,
        "setores": setores_cal,
        "atividade": {
            "habitantes_por_domicilio_ano_base": float(hab.loc[ANO_BASE]),
            "populacao_ano_base": float(pop_ref.loc[ANO_BASE]),
        },
        "edificios": cal_ed,
        "energetico": {
            "carga_refino_ano_base": round(carga_refino, 4),
            "refinarias": sorted(ref["refinarias"]),
            "carga_refino_por_refinaria": {
                k: float(r["carga"]) for k, r in sorted(ref["refinarias"].items())
            },
            "producao_petroleo_ano_base": float(ref["producao_petroleo"]),
            "etanol_ano_base": float(f2["demanda_etanol_ano_base"]),
            "pesos_composto": pesos_composto,
        },
        "ligacoes": {
            "eletricidade_consumo_ano_base": round(float(c_el.loc[ANO_BASE]), 3),
            "razao_carga_consumo": {t: round(float(razao.loc[t]), 6) for t in ANOS},
            "gas_tep_por_milhao_m3_dia": round(fator, 6),
            "gas_consumo_final_ano_base": round(float(c_gas.loc[ANO_BASE]), 3),
            "gas_nao_termico_ano_base": round(nao_termica25, 4),
            "gas_termico_ano_base": round(termica25, 4),
            "gas_termico_pde_ano_base": round(float(term.loc[ANO_BASE]), 4),
            "gas_demanda_mercado_ano_base": cg["demanda_mercado"],
            "gas_indice_termico_pde": {t: round(float(term_i.loc[t]), 6) for t in ANOS},
            "geracao_gas_ano_base": round(gas_eletrico25, 3),
            "glp_consumo_ano_base": round(glp25, 3),
        },
        "notas": [
            "Base: BEN 2025 por setor e grupo de fontes. Trajetória: PDE 2035 (figuras 2-2, "
            "2-4, 2-7, 2-9, 2-13 e 2-15), com a razão de participação do PDE aplicada à "
            "composição do BEN; depois de 2035, a tendência segue a inclinação de 2030–2035.",
            "Indústria: a atividade de cada grupo de fontes é a média dos índices de produção dos "
            "segmentos do BEN, pesada pelo consumo de cada um em 2025. A produção de referência "
            "sai do consumo por segmento do PDE e do consumo específico (figuras 2-3, 8-5 e 9-6).",
            "Edifícios: a eletricidade residencial segue também o estoque de eletrodomésticos por "
            "domicílio e a comercial, a área construída; na projeção, as vendas seguem a renda e a "
            "obra nova, o valor adicionado dos serviços.",
            "Cocção: o GLP e a lenha das casas seguem a população, não os domicílios, e a lenha "
            "cai com o PIB per capita.",
            "Setor energético: cada grupo acompanha a oferta que o consome (refino, E&P, "
            "etanol de cana), com elasticidade 1 (óleo diesel: 0) e sem tendência.",
            "Carga do SIN: consumo de eletricidade do modelo vezes a razão carga/consumo do "
            "PDE (geração distribuída, perdas e autoprodução), fixa depois de 2035.",
            "Gás: a parte térmica parte da do BEN em 2025 (serviço público) e acompanha a geração "
            "a gás do despacho do EMM-BR; a não térmica (o resto da demanda de mercado de "
            "2025, com cogeração e autoprodução) cresce com o consumo final de gás.",
            f"PIB das premissas em 2035 difere do caminho das taxas do PDE em {desvio_pib:+.4%}.",
        ],
    }
    (RAIZ / "dados/parametros/calibracao_demandas.yaml").write_text(
        AVISO + yaml.safe_dump(cal, allow_unicode=True, sort_keys=False, width=100), "utf-8"
    )

    # --- premissas (espelho) ----------------------------------------------------------------
    linhas = []
    for k, s in relativa.items():
        for t in ANOS:
            linhas.append(
                {
                    "variavel": "atividade_relativa",
                    "regiao": "BR",
                    "setor": k,
                    "ano": t,
                    "valor": float(s.loc[t]),
                }
            )
    for t in ANOS:
        linhas.append(
            {
                "variavel": "habitantes_por_domicilio",
                "regiao": "BR",
                "setor": "total",
                "ano": t,
                "valor": float(hab.loc[t]),
            }
        )
    # etanol de cana por unidade de demanda de etanol (PDE, figuras 8-7 e 8-9)
    cana_razao = _coluna(_figura(bio, "Figura 8-7"), "E1G cana") / _coluna(
        _figura(bio, "Figura 8-9"), "Demanda total"
    )
    cana_razao = cana_razao / cana_razao.loc[ANO_BASE]
    taxa_cana = float(cana_razao.loc[2035] / cana_razao.loc[2030]) ** (1 / 5)
    for t in ANOS:
        linhas.append(
            {
                "variavel": "etanol_cana_razao",
                "regiao": "BR",
                "setor": "total",
                "ano": t,
                "valor": float(cana_razao.loc[min(t, 2035)]) * taxa_cana ** max(t - 2035, 0),
            }
        )
    pd.DataFrame(linhas).to_parquet(RAIZ / "dados/espelhos/premissas_demandas.parquet", index=False)

    # --- registro ------------------------------------------------------------------------
    grupos_todos = sorted({g for c in setores_cal.values() for g in c["grupos"]} | {"total"})
    rotulos = {
        "eletricidade": "Eletricidade",
        "glp": "GLP",
        "lenha": "Lenha e carvão vegetal",
        "gas_natural": "Gás natural",
        "outros": "Outras fontes",
        "oleo_diesel": "Óleo diesel",
        "carvao": "Carvão mineral e derivados",
        "cana": "Derivados da cana",
        "derivados_petroleo": "Derivados de petróleo (exceto GLP)",
        "nafta": "Nafta",
        "nao_energeticos_petroleo": "Produtos não energéticos de petróleo",
        "total": "Total",
        "pib": "PIB",
        "pib_per_capita": "PIB per capita",
        "domicilios": "Domicílios",
        "populacao": "População",
        "agropecuaria": "Agropecuária (VA)",
        "servicos": "Serviços (VA)",
        "transformacao": "Indústria de transformação (VA)",
        "extrativa": "Indústria extrativa (VA)",
        **ed.ROTULOS,
        **sg.ROTULOS,
    }
    setores_ativ = [
        "pib",
        "pib_per_capita",
        "domicilios",
        "populacao",
        "agropecuaria",
        "servicos",
        "transformacao",
        "extrativa",
        *ed.INDICES,
        *sg.INDICES,
    ]
    (RAIZ / "config/dimensoes_demandas.yaml").write_text(
        AVISO
        + yaml.safe_dump(
            {"setores": {k: rotulos[k] for k in grupos_todos + setores_ativ if k in rotulos}},
            allow_unicode=True,
            sort_keys=False,
        ),
        "utf-8",
    )
    variaveis = {
        "atividade_relativa": {
            "descricao": "Valor adicionado do setor ou produção do segmento industrial, "
            "relativos ao PIB (PDE 2035, referência)",
            "unidade": "índice (ano base = 1)",
            "regioes": ["BR"],
            "setores": ["agropecuaria", "servicos", "transformacao", "extrativa", *sg.INDICES],
            "piso": 0.01,
        },
        "habitantes_por_domicilio": {
            "descricao": "Habitantes por domicílio (PDE 2035)",
            "unidade": "pessoas",
            "regioes": ["BR"],
            "setores": ["total"],
            "piso": 0.01,
        },
        "etanol_cana_razao": {
            "descricao": "Etanol de cana produzido por unidade de demanda de etanol",
            "unidade": "índice (ano base = 1)",
            "regioes": ["BR"],
            "setores": ["total"],
            "piso": 0.01,
        },
        "atividade_indice": {
            "descricao": "Índice da atividade que move as demandas",
            "unidade": "índice (ano base = 1)",
            "regioes": ["BR"],
            "setores": setores_ativ,
            "piso": 0.01,
        },
        "demanda_final_fonte": {
            "descricao": "Consumo final por grupo de fontes, fora do TDM-BR (soma dos setores)",
            "unidade": "10³ tep/ano",
            "regioes": ["BR"],
            "setores": grupos_todos,
            "piso": 1.0,
        },
    }
    for s, c in setores_cal.items():
        variaveis[f"demanda_{s}"] = {
            "descricao": f"Consumo de energia: {s.replace('_', ' ')}",
            "unidade": "10³ tep/ano",
            "regioes": ["BR"],
            "setores": sorted(c["grupos"]) + ["total"],
            "piso": 1.0,
        }
    variaveis["demanda_industrial_segmento"] = {
        "descricao": "Consumo de energia da indústria por segmento",
        "unidade": "10³ tep/ano",
        "regioes": ["BR"],
        "setores": sg.INDICES,
        "piso": 1.0,
    }
    variaveis["gas_plataformas"] = {
        "descricao": "Gás natural das plataformas no consumo do setor energético (parte de "
        "demanda_setor_energetico)",
        "unidade": "10³ tep/ano",
        "regioes": ["BR"],
        "setores": ["total"],
        "piso": 1.0,
    }
    (RAIZ / "config/variaveis_demandas.yaml").write_text(
        AVISO + yaml.safe_dump({"variaveis": variaveis}, allow_unicode=True, sort_keys=False),
        "utf-8",
    )

    # --- relatório da estimação ---------------------------------------------------------
    t = [
        "# Estimação das demandas setoriais (gerado)",
        "",
        "Gerado por `scripts/calibrar_demandas.py`. Dados: BEN 2026 (ano base 2025), consumo "
        "por setor e fonte; valor adicionado em volume do IBGE (tabela 1620, média anual); "
        "população do IBGE.",
        "",
        "## 1. Elasticidade da atividade",
        "",
        "`Δln(consumo) ~ Δln(atividade) + covid` · 2001–2025, anual, Brasil. No residencial, "
        "consumo e PIB por habitante. A dummy vale 1 em 2020 e 2021.",
        "",
        "| setor | grupo | atividade | ε | erro-padrão | t | n |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for e in estim:
        t.append(
            f"| {e['setor']} | {e['grupo']} | {e['atividade']} | {e['eps']:.3f} | "
            f"{e['ep']:.3f} | {e['t']:.2f} | {e['n']} |"
        )
    t += [
        "",
        "Em primeiras diferenças, a estimativa capta a resposta de curto e médio prazo; "
        "a tendência de longo prazo (eletrificação, eficiência, saída da lenha) fica na "
        "tendência calibrada no PDE.",
        "",
        "## 2. Elasticidades usadas",
        "",
        f"Regra: a estimativa própria vale se |t| ≥ {T_MINIMO} e 0 ≤ ε ≤ 2. Senão, a "
        "literatura (eletricidade residencial: 0,539, longo prazo, Schmidt e Lima, 2004, "
        "*Revista Brasileira de Economia* 58(1)). Senão, 0 no residencial (o consumo segue "
        "os domicílios; o GLP, a população) e 1 nos demais (consumo proporcional à "
        "atividade, como o IDM, que multiplica a produção pelo consumo por unidade).",
        "",
        "| setor | grupo | ε | origem |",
        "|---|---|---:|---|",
    ]
    for s, g, eps, origem in fontes_elast:
        t.append(f"| {s} | {g} | {eps:.3f} | {origem} |")
    t += [
        "",
        "Lenha das casas: `ln(lenha por habitante) − 0,20·ln(preço do GLP) ~ ln(PIB per capita) + "
        f"covid`, em níveis, {INICIO_COCCAO}–{ANO_BASE}: {lenha['coef']:.2f} (erro-padrão "
        f"Newey-West {lenha['ep']:.2f}, n = {lenha['n']}). A regra acima não vale para ela porque "
        "a elasticidade é negativa. Escolha e ressalvas em `coccao_residencial.md`.",
        "",
        "Eletricidade dos prédios públicos: `ln(consumo) ~ ln(VA dos serviços) + covid`, em "
        f"níveis, 2001–{ANO_BASE}: {publico['coef']:.2f} (erro-padrão Newey-West "
        f"{publico['ep']:.2f}, n = {publico['n']}). A da seção 1 é de curto prazo. Teste em "
        "`eletricidade_setores.md`.",
        "",
        "## 3. Estoques dos edifícios",
        "",
        "`ln(consumo) − ε·ln(atividade) ~ θ·ln(estoque) + covid`, em níveis, com ε fixo no valor "
        "da seção 2; erro-padrão Newey-West. Escolha e ressalvas em `eletricidade_edificios.md`.",
        "",
        "| consumo | estoque | θ | erro-padrão | t | n |",
        "|---|---|---:|---:|---:|---:|",
        *(
            f"| {s}, {g} | {ed.ROTULOS[ESTOQUES[(s, g)][0]].lower()} | {e['coef']:.3f} | "
            f"{e['ep']:.3f} | {e['t']:.2f} | {e['n']} |"
            for (s, g), e in theta.items()
        ),
        "",
        "Na projeção, as vendas de eletrodomésticos por domicílio seguem o PIB per capita com "
        f"elasticidade {el_vendas['coef']:.2f} (primeiras diferenças, erro-padrão "
        f"{el_vendas['ep']:.2f}, n = {el_vendas['n']}). A área comercial perde "
        f"{100 * ed.DEMOLICAO:.1f}% ao ano e recebe obra nova proporcional ao valor adicionado dos "
        "serviços, com a razão de 2019–2023. Na referência, de 2025 a 2035, o estoque por "
        f"domicílio cresce {_taxa(np.log(est_ref.eletrodomesticos.loc[2035]))} ao ano e a área, "
        f"{_taxa(np.log(est_ref.area_comercial.loc[2035]))}. A tendência desconta o estoque de "
        "referência em todos os anos: como ele não satura e a elasticidade das vendas é pouco "
        "precisa, só age quando um cenário se afasta da referência.",
        "",
        "## 4. Produção dos segmentos industriais na referência",
        "",
        "O PDE 2035 publica o consumo de energia por segmento, não a produção. A produção é o "
        "consumo dividido pelo consumo específico: o da figura 9-6 onde existe; nos demais, uma "
        "variação comum, a que faz a soma reproduzir o efeito intensidade da figura 2-3. O "
        "açúcar é o da figura 8-5. Taxas médias de 2025–2035, % ao ano; depois de 2035 "
        "continuam (açúcar: a de 2030–2035).",
        "",
        "| segmento | consumo no PDE | consumo por unidade | produção | origem do consumo por "
        "unidade | consumo de 2025 no BEN (10³ tep) |",
        "|---|---:|---:|---:|---|---:|",
    ]
    for k, r in partes_ind.iterrows():
        tx3 = [_taxa(x) for x in (r.dln_consumo, r.dln_intensidade, np.log(idx_ref[k].loc[2035]))]
        t.append(
            f"| {sg.ROTULOS[k].removeprefix('Indústria: ')} | {' | '.join(tx3)} | "
            f"{'figura 9-6' if r.intensidade_publicada else 'resíduo'} | "
            f"{cons_seg.loc[k].sum():,.0f} |"
        )
    a_tot = sg.atividade_do_grupo(sg.pesos(cons_seg.sum(axis=1)), ativ_ref.__getitem__)
    t += [
        "",
        f"Média pesada pelo consumo de 2025: {_taxa(np.log(a_tot.loc[2035]))} ao ano, contra "
        f"{_taxa(np.log(ativ_ref['transformacao'].loc[2035]))} do valor adicionado da "
        "transformação.",
        "",
        "## 5. Ano base e ligações",
        "",
        f"Consumo de eletricidade fora do TDM em 2025: {c_el.loc[ANO_BASE]:,.0f} mil tep. "
        f"Razão carga/consumo do PDE em 2035 (2025 = 1): {razao.loc[2035]:.4f}.",
        f"Gás natural em 2025, milhões m³/d: consumo final do BEN {final_gas25:.2f}; demanda "
        f"de mercado {cg['demanda_mercado']:.2f}, dos quais térmica {termica25:.2f} "
        f"(serviço público, BEN) e não térmica {nao_termica25:.2f} (inclui cogeração "
        f"e autoprodução, que o BEN conta como transformação).",
        "",
    ]
    (RAIZ / "docs/estimacao/demandas_br.md").write_text("\n".join(t), "utf-8")

    print(
        f"elasticidades: {len(fontes_elast)}; eletricidade 2025 {c_el.loc[ANO_BASE]:.0f}; "
        f"razão 2035 {razao.loc[2035]:.4f}; gás não térmico {nao_termica25:.2f}, "
        f"térmico {termica25:.2f}; GLP {glp25:.0f}; consumo elétrico 2035/2025 "
        f"{c_el.loc[2035] / c_el.loc[2025]:.4f}, 2050/2025 {c_el.loc[2050] / c_el.loc[2025]:.4f}"
    )
    for s, c in setores_cal.items():
        tot25 = sum(g["base"] for g in c["grupos"].values())
        print(f"  {s}: {tot25:,.0f} mil tep, grupos {list(c['grupos'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
