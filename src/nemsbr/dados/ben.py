"""Balanço Energético Nacional (BEN), da EPE: download, leitura e identidades contábeis.

Fonte: Anexo IX do BEN, "Balanços Consolidados (tep)", uma planilha por ano, com as contas
nas linhas (produção, importação, transformação, consumo por setor...) e as fontes nas
colunas (petróleo, gás natural, óleo diesel, eletricidade...). Unidade: 10³ tep.

No barramento, cada fonte vira uma variável (`ben_<fonte>`) e cada conta vira um setor
(`<conta>`), sempre na região BR.
"""

from __future__ import annotations

import hashlib
import re
import unicodedata
import urllib.request
from pathlib import Path

import pandas as pd

EDICAO = "BEN 2026, ano base 2025"
URL_ANEXO_IX = (
    "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/"
    "PublicacoesArquivos/publicacao-145/topico-515/"
    "Anexo%20IX%20-%20Balan%C3%A7os%20Consolidados%20(tep)%20-%201970%20a%202025.xlsx"
)
UNIDADE = "10³ tep"

# A planilha de 2004 chama de "GÁS DE COQUERIA" a fonte que nos outros anos é
# "GÁS DE CIDADE E DE COQUERIA". Unificamos no nome usado nos outros 55 anos.
SINONIMOS_FONTE = {"GÁS DE COQUERIA": "GÁS DE CIDADE E DE COQUERIA"}

# Recuo do rótulo (em espaços) -> nível na hierarquia de contas.
NIVEL_POR_RECUO = {1: 0, 2: 1, 3: 2, 4: 2, 6: 3}

# Inconsistências conhecidas da própria fonte: a identidade não fecha no arquivo da EPE.
# Alcatrão, 1970-1972: oferta interna bruta negativa sem nenhum fluxo que a explique.
EXCECOES_CONHECIDAS = {
    ("oferta interna bruta", 1970, "alcatrao"),
    ("oferta interna bruta", 1971, "alcatrao"),
    ("oferta interna bruta", 1972, "alcatrao"),
    ("oferta interna bruta", 1972, "energia_secundaria_total"),
    ("oferta interna bruta", 1972, "total"),
    ("fechamento", 1970, "alcatrao"),
    ("fechamento", 1971, "alcatrao"),
    ("fechamento", 1972, "alcatrao"),
    ("fechamento", 1972, "energia_secundaria_total"),
    ("fechamento", 1972, "total"),
    ("energia secundária total", 1970, "oferta_interna_bruta"),
    ("energia secundária total", 1971, "oferta_interna_bruta"),
}


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")


def baixar(destino: Path, url: str = URL_ANEXO_IX) -> str:
    """Baixa o Anexo IX e devolve o SHA-256 do arquivo."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r:  # noqa: S310 (URL fixa da EPE)
        conteudo = r.read()
    destino.write_bytes(conteudo)
    return hashlib.sha256(conteudo).hexdigest()


def ler_anexo_ix(caminho: Path) -> pd.DataFrame:
    """Lê todas as planilhas anuais e devolve uma tabela longa.

    Colunas: ano, fonte, fonte_id, conta, conta_id, nivel, ordem_conta, ordem_fonte, valor.
    `nivel` vem do recuo do rótulo da conta (0 = conta principal).
    """
    import openpyxl

    wb = openpyxl.load_workbook(caminho, read_only=True, data_only=True)
    partes = []
    for nome in wb.sheetnames:
        if not nome.strip().isdigit():
            continue
        linhas = list(wb[nome].iter_rows(values_only=True))
        h = next(
            i
            for i, r in enumerate(linhas)
            if r and any(isinstance(c, str) and c.strip() == "CONTA" for c in r)
        )
        col_conta = next(
            j for j, c in enumerate(linhas[h]) if isinstance(c, str) and c.strip() == "CONTA"
        )
        fontes = {
            j: SINONIMOS_FONTE.get(c.strip(), c.strip())
            for j, c in enumerate(linhas[h])
            if isinstance(c, str) and c.strip() and j != col_conta
        }
        ordem = 0
        for r in linhas[h + 1 :]:
            if not r or len(r) <= col_conta or not isinstance(r[col_conta], str):
                continue
            rotulo = r[col_conta]
            if not rotulo.strip():
                continue
            nivel = NIVEL_POR_RECUO[len(rotulo) - len(rotulo.lstrip(" "))]
            conta = " ".join(rotulo.split())
            for k, (j, fonte) in enumerate(fontes.items()):
                v = r[j] if j < len(r) else None
                partes.append((int(nome), fonte, conta, nivel, ordem, k, float(v or 0.0)))
            ordem += 1
            if conta.upper().startswith("AJUSTES"):
                break
    df = pd.DataFrame(
        partes, columns=["ano", "fonte", "conta", "nivel", "ordem_conta", "ordem_fonte", "valor"]
    )
    df["fonte_id"] = df["fonte"].map(slug)
    df["conta_id"] = df["conta"].map(slug)
    return df[
        [
            "ano",
            "fonte",
            "fonte_id",
            "conta",
            "conta_id",
            "nivel",
            "ordem_conta",
            "ordem_fonte",
            "valor",
        ]
    ]


def completar(df: pd.DataFrame) -> pd.DataFrame:
    """Põe zero nas fontes que não existiam nos anos antigos (ex.: biodiesel em 1970).

    Assim toda fonte tem todas as contas em todos os anos, como o barramento exige.
    """
    fontes = df.drop_duplicates("fonte_id")[["fonte_id", "fonte"]]
    contas = df.drop_duplicates("conta_id")[["conta_id", "conta", "nivel", "ordem_conta"]]
    anos = pd.DataFrame({"ano": sorted(df["ano"].unique())})
    grade = anos.merge(fontes, how="cross").merge(contas, how="cross")
    ordem_fonte = df.groupby("fonte_id")["ordem_fonte"].max()
    out = grade.merge(
        df[["ano", "fonte_id", "conta_id", "valor"]], on=["ano", "fonte_id", "conta_id"], how="left"
    )
    out["valor"] = out["valor"].fillna(0.0)
    out["ordem_fonte"] = out["fonte_id"].map(ordem_fonte)
    return out.sort_values(["ano", "ordem_fonte", "ordem_conta"], ignore_index=True)


def para_barramento(df: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "variavel": "ben_" + df["fonte_id"],
            "regiao": "BR",
            "setor": df["conta_id"],
            "ano": df["ano"].astype(int),
            "valor": df["valor"].astype(float),
        }
    )


def de_barramento(estado: pd.DataFrame) -> pd.DataFrame:
    """Inverso de `para_barramento`: (ano, fonte_id, conta_id, valor)."""
    sel = estado[estado["variavel"].str.startswith("ben_")]
    return pd.DataFrame(
        {
            "ano": sel["ano"].astype(int),
            "fonte_id": sel["variavel"].str.removeprefix("ben_"),
            "conta_id": sel["setor"],
            "valor": sel["valor"].astype(float),
        }
    )


# --- identidades contábeis do BEN ------------------------------------------------------
PRIMARIAS = [
    "petroleo",
    "gas_natural",
    "carvao_vapor",
    "carvao_metalurgico",
    "uranio_u3o8",
    "energia_hidraulica",
    "lenha",
    "produtos_da_cana",
    "outras_fontes_primarias",
]
TRANSFORMACOES = [
    "refinarias_de_petroleo",
    "plantas_de_gas_natural",
    "usinas_de_gaseificacao",
    "coquerias",
    "ciclo_do_combustivel_nuclear",
    "centrais_eletricas_de_servico_publico",
    "centrais_eletricas_autoprodutoras",
    "carvoarias",
    "destilarias",
    "outras_transformacoes",
]
SETORES_ENERGETICO = [
    "setor_energetico",
    "residencial",
    "comercial",
    "publico",
    "agropecuario",
    "transportes_total",
    "industrial_total",
    "consumo_nao_identificado",
]
TRANSPORTES = ["rodoviario", "ferroviario", "aereo", "hidroviario"]
INDUSTRIA = [
    "cimento",
    "ferro_gusa_e_aco",
    "ferro_ligas",
    "mineracao_e_pelotizacao",
    "nao_ferrosos_e_outros_da_metalurgia",
    "quimica",
    "alimentos_e_bebidas",
    "textil",
    "papel_e_celulose",
    "ceramica",
    "outros",
]

# (nome, conta do total, [(conta, sinal)])
IDENTIDADES_DE_CONTA = [
    (
        "oferta total",
        "oferta_total",
        [("producao", 1), ("importacao", 1), ("variacao_de_estoques", 1)],
    ),
    (
        "oferta interna bruta",
        "oferta_interna_bruta",
        [("oferta_total", 1), ("exportacao", 1), ("nao_aproveitada", 1), ("reinjecao", 1)],
    ),
    ("total transformação", "total_transformacao", [(c, 1) for c in TRANSFORMACOES]),
    (
        "consumo final",
        "consumo_final",
        [("consumo_final_nao_energetico", 1), ("consumo_final_energetico", 1)],
    ),
    ("consumo final energético", "consumo_final_energetico", [(c, 1) for c in SETORES_ENERGETICO]),
    ("transportes", "transportes_total", [(c, 1) for c in TRANSPORTES]),
    ("indústria", "industrial_total", [(c, 1) for c in INDUSTRIA]),
    (
        "fechamento",
        "consumo_final",  # consumo final = oferta interna + transformação + perdas + ajustes
        [
            ("oferta_interna_bruta", 1),
            ("total_transformacao", 1),
            ("perdas_na_distribuicao_e_armazenagem", 1),
            ("ajustes", 1),
        ],
    ),
]


def checar_identidades(df: pd.DataFrame, tolerancia: float = 1e-4) -> pd.DataFrame:
    """Confere as identidades contábeis em todo ano e fonte.

    O resíduo de cada identidade é comparado com a maior magnitude envolvida (piso de 1
    10³ tep). Devolve uma linha por (identidade, ano, fonte) que passou da tolerância.
    """
    m = df.pivot_table(
        index=["ano", "fonte_id"], columns="conta_id", values="valor", aggfunc="sum"
    ).fillna(0.0)
    falhas = []
    for nome, total, partes in IDENTIDADES_DE_CONTA:
        soma = sum(s * m[c] for c, s in partes)
        escala = pd.concat([m[total].abs()] + [m[c].abs() for c, _ in partes], axis=1).max(axis=1)
        rel = (m[total] - soma).abs() / escala.clip(lower=1.0)
        for (ano, fonte), r in rel[rel > tolerancia].items():
            falhas.append(
                (nome, ano, fonte, float(m.loc[(ano, fonte), total] - soma.loc[(ano, fonte)]), r)
            )
    # Totais por coluna: primária, secundária e geral
    c = df.pivot_table(
        index=["ano", "conta_id"], columns="fonte_id", values="valor", aggfunc="sum"
    ).fillna(0.0)
    secundarias = [
        f
        for f in c.columns
        if f not in PRIMARIAS + ["energia_primaria_total", "energia_secundaria_total", "total"]
    ]
    colunas = [
        ("energia primária total", "energia_primaria_total", PRIMARIAS),
        ("energia secundária total", "energia_secundaria_total", secundarias),
        ("total geral", "total", ["energia_primaria_total", "energia_secundaria_total"]),
    ]
    for nome, total, partes in colunas:
        soma = c[partes].sum(axis=1)
        escala = pd.concat([c[total].abs(), c[partes].abs().max(axis=1)], axis=1).max(axis=1)
        rel = (c[total] - soma).abs() / escala.clip(lower=1.0)
        for (ano, conta), r in rel[rel > tolerancia].items():
            falhas.append(
                (nome, ano, conta, float(c.loc[(ano, conta), total] - soma.loc[(ano, conta)]), r)
            )
    out = pd.DataFrame(
        falhas, columns=["identidade", "ano", "fonte_ou_conta", "residuo", "residuo_relativo"]
    )
    out["excecao_conhecida"] = [
        (i, int(a), f) in EXCECOES_CONHECIDAS
        for i, a, f in zip(out["identidade"], out["ano"], out["fonte_ou_conta"], strict=True)
    ]
    return out
