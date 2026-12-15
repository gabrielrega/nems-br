"""Mercado de combustíveis automotivos: vendas e preços por UF (ANP), mais as séries macro
que a estimação do transporte usa (IBGE, BCB) e as trajetórias do PDE 2035 (EPE).

Tudo vem de dados abertos e gratuitos:
- ANP: vendas mensais de combustíveis por UF (m³), desde 1990, e o levantamento de preços
  ao consumidor e na distribuição, médias mensais por UF, desde jul/2001.
- IBGE (SIDRA): índice de volume trimestral do PIB (tabela 1620), IPCA (tabela 1737) e
  estimativas de população (tabela 6579).
- BCB (SGS 3698): taxa de câmbio R$/US$, média mensal da venda.
- EPE: arquivos de dados do PDE 2035 (relatório final e cadernos).
"""

from __future__ import annotations

import hashlib
import io
import json
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

ANP = "https://www.gov.br/anp/pt-br"
SHLP = (
    f"{ANP}/assuntos/precos-e-defesa-da-concorrencia/precos/"
    "precos-revenda-e-de-distribuicao-combustiveis/shlp"
)
VDPB = f"{ANP}/centrais-de-conteudo/dados-abertos/arquivos/vdpb"
URLS = {
    "anp_vendas": (
        f"{VDPB}/vendas-derivados-petroleo-e-etanol/vendas-combustiveis-m3-1990-2025.csv"
    ),
    "anp_precos_2001_2012": f"{SHLP}/2001-2012/mensal-estados-2001-a-2012.xlsx",
    "anp_precos_2013": f"{SHLP}/mensal/mensal-estados-desde-jan2013.xlsx",
    "ibge_pib_trimestral": "https://apisidra.ibge.gov.br/values/t/1620/n1/all/v/583/p/all/c11255/90707",
    "ibge_ipca": "https://apisidra.ibge.gov.br/values/t/1737/n1/all/v/2266/p/all",
    "ibge_populacao": "https://apisidra.ibge.gov.br/values/t/6579/n1/all/v/all/p/all",
    "bcb_cambio": "https://api.bcb.gov.br/dados/serie/bcdata.sgs.3698/dados?formato=json",
    "pde_relatorio_final": "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/Documents/PDE%202035_Dados_Relat%C3%B3rio%20Final.zip",
    "pde_cadernos": "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-894/PDE%202035_Dados_Cadernos.zip",
}

MESES = {
    m: i
    for i, m in enumerate(
        ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"], 1
    )
}

# Produtos usados no transporte rodoviário, com o nome em cada arquivo da ANP.
PRODUTOS_VENDAS = {
    "GASOLINA C": "gasolina_c",
    "ETANOL HIDRATADO": "etanol_hidratado",
    "ÓLEO DIESEL": "diesel_b",
}
PRODUTOS_PRECOS = {
    "GASOLINA COMUM": "gasolina_c",
    "ETANOL HIDRATADO": "etanol_hidratado",
    # Diesel comum (S500) até o S10 virar a referência; a ANP troca o rótulo ao longo do tempo.
    "OLEO DIESEL": "diesel_b",
    "ÓLEO DIESEL": "diesel_b",
}


def baixar(nome: str, destino: Path) -> str:
    """Baixa um arquivo para a pasta de trabalho (fora do repositório) e devolve o SHA-256."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    if not destino.exists():
        with urllib.request.urlopen(URLS[nome], timeout=300) as r:  # noqa: S310 (URL fixa)
            destino.write_bytes(r.read())
    return hashlib.sha256(destino.read_bytes()).hexdigest()


def _sem_acento(s: str) -> str:
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return " ".join(s.upper().split())


def mapa_uf(nomes_uf: dict[str, str]) -> dict[str, str]:
    """Nome da UF (como a ANP escreve, com ou sem acento) -> código UF_XX."""
    return {_sem_acento(nome): uf for uf, nome in nomes_uf.items()}


# --- ANP ---------------------------------------------------------------------------------


def ler_vendas(caminho: Path, nomes_uf: dict[str, str]) -> pd.DataFrame:
    """Vendas mensais por UF, só dos três combustíveis rodoviários. Colunas: ano, mes, uf,
    produto, m3."""
    df = pd.read_csv(caminho, sep=";", decimal=",", encoding="utf-8-sig")
    df.columns = ["ano", "mes", "macrorregiao", "uf_nome", "produto", "m3"]
    df = df[df["produto"].isin(PRODUTOS_VENDAS)].copy()
    df["produto"] = df["produto"].map(PRODUTOS_VENDAS)
    df["mes"] = df["mes"].str.strip().str.upper().map(MESES)
    mapa = mapa_uf(nomes_uf)
    df["uf"] = df["uf_nome"].map(_sem_acento).map(mapa)
    if df["uf"].isna().any():
        raise ValueError(f"UF sem código: {sorted(df.loc[df.uf.isna(), 'uf_nome'].unique())}")
    return df[["ano", "mes", "uf", "produto", "m3"]].reset_index(drop=True)


def ler_precos(caminho: Path, nomes_uf: dict[str, str]) -> pd.DataFrame:
    """Preços médios mensais por UF (R$/l nominais). Colunas: ano, mes, uf, produto,
    preco_revenda, preco_distribuicao."""
    bruto = pd.read_excel(caminho, header=None)
    linha = next(i for i in range(60) if str(bruto.iat[i, 0]).strip().upper() == "MÊS")
    df = pd.read_excel(caminho, header=linha)
    df.columns = [_sem_acento(c) for c in df.columns]
    df = df[df["PRODUTO"].isin(PRODUTOS_PRECOS)].copy()
    df["produto"] = df["PRODUTO"].map(PRODUTOS_PRECOS)
    datas = pd.to_datetime(df["MES"])
    df["ano"], df["mes"] = datas.dt.year, datas.dt.month
    mapa = mapa_uf(nomes_uf)
    df["uf"] = df["ESTADO"].map(_sem_acento).map(mapa)
    if df["uf"].isna().any():
        raise ValueError(f"UF sem código: {sorted(df.loc[df.uf.isna(), 'ESTADO'].unique())}")
    out = pd.DataFrame(
        {
            "ano": df["ano"],
            "mes": df["mes"],
            "uf": df["uf"],
            "produto": df["produto"],
            "preco_revenda": pd.to_numeric(df["PRECO MEDIO REVENDA"], errors="coerce"),
            "preco_distribuicao": pd.to_numeric(df["PRECO MEDIO DISTRIBUICAO"], errors="coerce"),
        }
    )
    # Se houver dois rótulos de diesel no mesmo mês, fica a média.
    return out.groupby(["ano", "mes", "uf", "produto"], as_index=False).mean()


# --- IBGE e BCB --------------------------------------------------------------------------


def _sidra(caminho: Path) -> pd.DataFrame:
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    df = pd.DataFrame(dados[1:])
    df["V"] = pd.to_numeric(df["V"], errors="coerce")
    return df


def ler_pib(caminho: Path) -> pd.DataFrame:
    """Índice de volume anual do PIB (média dos quatro trimestres), só anos completos."""
    df = _sidra(caminho)
    df["ano"] = df["D3C"].str[:4].astype(int)
    a = df.groupby("ano")["V"].agg(["mean", "count"])
    a = a[a["count"] == 4]
    return pd.DataFrame({"ano": a.index, "pib_volume": a["mean"].to_numpy()})


def ler_ipca(caminho: Path) -> pd.DataFrame:
    """IPCA mensal (número-índice). Colunas: ano, mes, ipca."""
    df = _sidra(caminho)
    return pd.DataFrame(
        {
            "ano": df["D3C"].str[:4].astype(int),
            "mes": df["D3C"].str[4:].astype(int),
            "ipca": df["V"],
        }
    )


def ler_populacao_ibge(caminho: Path) -> pd.DataFrame:
    df = _sidra(caminho)
    return pd.DataFrame({"ano": df["D3C"].astype(int), "populacao": df["V"] / 1e6})


def ler_cambio(caminho: Path) -> pd.DataFrame:
    """R$/US$, média mensal. Colunas: ano, mes, cambio."""
    d = pd.DataFrame(json.loads(caminho.read_text(encoding="utf-8")))
    datas = pd.to_datetime(d["data"], format="%d/%m/%Y")
    return pd.DataFrame(
        {"ano": datas.dt.year, "mes": datas.dt.month, "cambio": pd.to_numeric(d["valor"])}
    )


# --- PDE 2035 ----------------------------------------------------------------------------


def _figura(arquivo: bytes, aba: str) -> pd.DataFrame:
    """Lê uma aba 'Figura ...' dos arquivos de dados do PDE: cabeçalho na linha que começa
    com 'Ano' (ou vazia, na tabela de frota)."""
    bruto = pd.read_excel(io.BytesIO(arquivo), sheet_name=aba, header=None)
    i = next(i for i in range(4, 12) if bruto.iloc[i].notna().sum() >= 2)
    df = bruto.iloc[i + 1 :].dropna(how="all").dropna(axis=1, how="all")
    df.columns = ["ano"] + [str(c).strip() for c in bruto.iloc[i, 1 : len(df.columns)]]
    return df.reset_index(drop=True)


def ler_zip(caminho: Path) -> dict[str, bytes]:
    """Arquivos do zip do PDE, pelo nome com acentos corrigidos."""
    import re
    import zipfile

    z = zipfile.ZipFile(caminho)
    out = {}
    for info in z.infolist():
        nome = re.sub(r"#U([0-9a-f]{4})", lambda m: chr(int(m.group(1), 16)), info.filename)
        out[nome] = z.read(info)
    return out


def _arquivo(zips: dict[str, bytes], trecho: str) -> bytes:
    achados = [n for n in zips if trecho in n]
    if len(achados) != 1:
        raise ValueError(f"esperava um arquivo do PDE com '{trecho}', achei {achados}")
    return zips[achados[0]]


def ler_pde(final: dict[str, bytes], cadernos: dict[str, bytes]) -> dict[str, pd.DataFrame]:
    eco = _arquivo(final, "Economia e Demografia")
    transp = _arquivo(cadernos, "Setor de Transportes")
    bio = _arquivo(cadernos, "Oferta de Biocombustíveis")

    pop = _figura(eco, "Figura 1-1").iloc[:, :2]
    pop.columns = ["ano", "populacao"]
    pop_reg = _figura(eco, "Figura 1-2")
    pib = _figura(eco, "Figura 1-8").iloc[:, :2]
    pib.columns = ["periodo", "taxa"]
    frota = _figura(transp, "Figura 15")
    frota.columns = ["ano", "flex", "etanol", "gasolina", "diesel", "eletrificado"]
    leves = _figura(transp, "Figura 17")
    leves.columns = [
        "ano",
        "gasolina_c",
        "etanol_hidratado",
        "gas_natural",
        "diesel_b",
        "eletricidade",
        "total",
    ]
    cargas = _figura(transp, "Figura 7")
    transporte_fontes = _figura(transp, "Figura 29")
    transporte_fontes.columns = [
        "ano",
        "diesel_biodiesel",
        "gasolina_c",
        "etanol_hidratado",
        "qav_saf",
        "gas_natural",
        "eletricidade",
        "outros",
    ]
    oferta_etanol = _figura(bio, "Figura 5")
    oferta_etanol.columns = ["ano", "importacao", "e2g", "e1g_cana", "e1g_milho", "total"]
    # Figura 6 do caderno de biocombustíveis: demanda total de etanol (bilhões de litros).
    # Os rótulos das duas primeiras colunas parecem trocados no arquivo da EPE (o anidro
    # aparece maior que o hidratado); o modelo usa só o total e os outros usos.
    demanda_etanol = _figura(bio, "Figura 6")
    demanda_etanol.columns = [
        "ano",
        "coluna_1",
        "coluna_2",
        "outros_energeticos",
        "nao_energetico",
        "total",
    ]
    for df in (
        pop,
        pop_reg,
        frota,
        leves,
        cargas,
        transporte_fontes,
        oferta_etanol,
        demanda_etanol,
    ):
        df["ano"] = df["ano"].astype(int)
    return {
        "populacao": pop.astype({"populacao": float}),
        "populacao_regional": pop_reg,
        "pib_taxas": pib,
        "frota_leve": frota,
        "energia_leves": leves,
        "energia_cargas": cargas,
        "transporte_fontes": transporte_fontes,
        "oferta_etanol": oferta_etanol,
        "demanda_etanol": demanda_etanol,
    }
