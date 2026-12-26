"""Refino, produção de derivados e produção de petróleo e gás (ANP), mais as tabelas do PDE
2035 que a fase 3 usa como espelho e comparação.

ANP, dados abertos:
- processamento de petróleo por refinaria e matéria-prima (m³, mensal, desde 1990);
- produção de derivados por refinaria, centrais petroquímicas e outros produtores (m³);
- produção nacional de petróleo, LGN e gás natural, e destino do gás (reinjeção, queima,
  consumo próprio e disponível).
EPE: caderno de abastecimento de derivados e capítulo de produção do PDE 2035.
"""

from __future__ import annotations

import io
from pathlib import Path

import pandas as pd

from .mercado import MESES, _arquivo, _figura, baixar  # noqa: F401 (reexporta baixar)
from .mercado import URLS as URLS_FASE2

PPPD = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/pppd"
PPGN = "https://www.gov.br/anp/pt-br/centrais-de-conteudo/dados-abertos/arquivos/ppgn-el"
URLS = {
    "anp_processamento": f"{PPPD}/processamento-petroleo-m3-1990-2025.csv",
    "anp_producao_refinarias": f"{PPPD}/producao-derivados-petroleo-por-refinaria-m3-1990-2025.csv",
    "anp_producao_petroquimicas": (
        f"{PPPD}/producao-derivados-centrais-petroquimicas-m3-2001-2025.csv"
    ),
    "anp_producao_outros": f"{PPPD}/producao-derivados-outros-produtores-m3-2001-2026.csv",
    "anp_producao_petroleo": f"{PPGN}/producao-petroleo-m3.csv",
    "anp_producao_lgn": f"{PPGN}/producao-lgn-m3.csv",
    "anp_producao_gas": f"{PPGN}/producao-gas-natural-1000m3.csv",
    "anp_gas_consumo_proprio": f"{PPGN}/consumo-proprio-gn1000m3.csv",
    "anp_gas_queima": f"{PPGN}/queima-e-perda-gn-1000m3.csv",
    "anp_gas_disponivel": f"{PPGN}/gn-disponivel-1000m3.csv",
    "anp_gas_reinjecao": f"{PPGN}/reinjecao-gn-1000m3",  # sem extensão no site da ANP
}
# Os arquivos do PDE já vêm da fase 2.
URLS_PDE = {k: URLS_FASE2[k] for k in ("pde_relatorio_final", "pde_cadernos")}

# Nomes de refinaria na ANP e no PDE -> identificador do modelo.
REFINARIAS = {
    "REPLAN": "replan",
    "RLAM": "refmat",
    "REFMAT": "refmat",
    "REFINARIA DE MATARIPE": "refmat",
    "REVAP": "revap",
    "REDUC": "reduc",
    "REPAR": "repar",
    "REFAP": "refap",
    "RPBC": "rpbc",
    "REGAP": "regap",
    "RNEST": "rnest",
    "RECAP": "recap",
    "REAM": "ream",
    "REMAN": "ream",
    "RPCC": "potiguar",
    "3R POTIGUAR (EX-RPCC)": "potiguar",
    "3R POTIGUAR (EX-3R POTIGUAR (EX-RPCC))": "potiguar",
    "RIOGRANDENSE": "riograndense",
    "RIOGRANDENSE - RPR": "riograndense",
    "MANGUINHOS": "refit",
    "REFIT": "refit",
    "SSOIL": "ssoil",
    "SSOIL ENERGY": "ssoil",
    "LUBNOR": "lubnor",
    "DAX OIL": "dax",
}
# Produtos da ANP -> produtos do modelo (os mesmos identificadores do comércio exterior).
PRODUTOS = {
    "GLP": "glp",
    "NAFTA": "nafta",
    "GASOLINA A": "gasolina_a",
    "QUEROSENE DE AVIAÇÃO": "querosene_de_aviacao",
    "ÓLEO DIESEL": "oleo_diesel",
    "ÓLEO COMBUSTÍVEL": "oleo_combustivel",
    "COQUE": "coque",
    "ASFALTO": "asfalto",
    "LUBRIFICANTE": "lubrificante",
    "SOLVENTE": "solvente",
    "PARAFINA": "parafina",
    "OUTROS NÃO ENERGÉTICOS": "outros",
    "GASOLINA DE AVIAÇÃO": "outros",
    "QUEROSENE ILUMINANTE": "outros",
    "OUTROS ENERGÉTICOS": "outros",
}


def _csv(caminho: Path) -> pd.DataFrame:
    df = pd.read_csv(caminho, sep=";", decimal=",", encoding="utf-8-sig")
    df.columns = [str(c).strip() for c in df.columns]
    return df


def _mes(df: pd.DataFrame) -> pd.Series:
    return df["MÊS"].astype(str).str.strip().str.upper().map(MESES)


def _ref(nome: str) -> str | None:
    return REFINARIAS.get(" ".join(str(nome).upper().split()))


def ler_processamento(caminho: Path) -> pd.DataFrame:
    """Carga processada por refinaria: ano, mes, refinaria, materia_prima, m3."""
    df = _csv(caminho)
    mp = {
        "PETRÓLEO NACIONAL": "petroleo_nacional",
        "PETRÓLEO IMPORTADO": "petroleo_importado",
        "OUTRAS CARGAS": "outras_cargas",
    }
    out = pd.DataFrame(
        {
            "ano": df["ANO"],
            "mes": _mes(df),
            "refinaria": df["REFINARIA"].map(_ref),
            "materia_prima": df["MATÉRIA PRIMA"].str.strip().map(mp),
            "m3": df["PROCESSADO"],
        }
    )
    return out.dropna(subset=["refinaria", "materia_prima"]).reset_index(drop=True)


def ler_producao_refinarias(caminho: Path) -> pd.DataFrame:
    df = _csv(caminho)
    out = pd.DataFrame(
        {
            "ano": df["ANO"],
            "mes": _mes(df),
            "refinaria": df["REFINARIA"].map(_ref),
            "produto": df["PRODUTO"].str.strip().map(PRODUTOS),
            "m3": df["PRODUÇÃO"],
        }
    )
    return out.dropna(subset=["refinaria", "produto"]).reset_index(drop=True)


def ler_producao_outros(caminho: Path, origem: str) -> pd.DataFrame:
    """Centrais petroquímicas ou outros produtores: ano, mes, origem, produto, m3."""
    df = _csv(caminho)
    return (
        pd.DataFrame(
            {
                "ano": df["ANO"],
                "mes": _mes(df),
                "origem": origem,
                "produto": df["PRODUTO"].str.strip().map(PRODUTOS),
                "m3": df["PRODUÇÃO"],
            }
        )
        .dropna(subset=["produto"])
        .reset_index(drop=True)
    )


def ler_producao_nacional(caminho: Path, variavel: str) -> pd.DataFrame:
    """Séries nacionais de E&P (petróleo, LGN, gás): ano, mes, localizacao, variavel, valor.

    Os arquivos trazem uma linha por mês, UF e localização (terra, mar, pré-sal, pós-sal).
    """
    df = _csv(caminho)
    valor = df.columns[-1]
    loc = next((c for c in df.columns if "LOCALIZA" in c.upper()), None)
    return pd.DataFrame(
        {
            "ano": df["ANO"],
            "mes": _mes(df),
            "localizacao": df[loc].astype(str).str.strip() if loc else "total",
            "variavel": variavel,
            "valor": pd.to_numeric(df[valor], errors="coerce"),
        }
    )


def ler_pde_fase3(final: dict[str, bytes], cadernos: dict[str, bytes]) -> dict[str, pd.DataFrame]:
    abast = _arquivo(cadernos, "Abastecimento de Derivados")
    prod = _arquivo(final, "Produção de Petróleo e Gás")
    out: dict[str, pd.DataFrame] = {}
    cap = pd.read_excel(io.BytesIO(abast), sheet_name="Tabela 1", header=None)
    i = next(i for i in range(10) if str(cap.iat[i, 0]).strip() == "Refinarias")
    cap = cap.iloc[i + 1 :, :3].dropna()
    cap.columns = ["refinaria", "localizacao", "capacidade_mil_bbl_dia"]
    cap = cap[pd.to_numeric(cap["capacidade_mil_bbl_dia"], errors="coerce").notna()]
    cap["refinaria"] = cap["refinaria"].map(_ref)
    out["refino_capacidade"] = cap.astype({"capacidade_mil_bbl_dia": float})
    for aba, nome, colunas in [
        ("Figura 8", "refino_capacidade_total", ["ano", "milhao_bbl_dia"]),
        ("Figura 10", "refino_utilizacao", ["ano", "fator"]),
        ("Figura 11", "petroleo_nacional_carga", ["ano", "fracao"]),
        (
            "Figura 15",
            "refino_perfil",
            ["ano", "glp", "nafta", "gasolina", "qav", "diesel", "oleo_combustivel", "outros"],
        ),
        ("Figura 16", "balanco_derivados", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 18", "balanco_glp", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 19", "balanco_gasolina_a", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 20", "balanco_nafta", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 21", "balanco_qav", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 22", "balanco_diesel_a", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 24", "balanco_oleo_combustivel", ["ano", "producao", "demanda", "saldo"]),
        ("Figura 25", "balanco_outros_secundarios", ["ano", "producao", "demanda", "saldo"]),
    ]:
        df = _figura(abast, aba).iloc[:, : len(colunas)]
        df.columns = colunas
        df = df[pd.to_numeric(df["ano"], errors="coerce").notna()]
        out[nome] = df.astype(float).astype({"ano": int})
    for aba, nome in [("Figura 5-2", "producao_petroleo"), ("Figura 5-6", "producao_gas_liquida")]:
        df = _figura(prod, aba)
        df = df[pd.to_numeric(df["ano"], errors="coerce").notna()]
        out[nome] = pd.DataFrame(
            {"ano": df["ano"].astype(int), "total": df.iloc[:, -1].astype(float)}
        )
    return out
