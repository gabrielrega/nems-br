"""Produção física da indústria por segmento do BEN (motor do IDM-BR).

O IDM do NEMS multiplica a produção física de cada indústria pelo consumo por unidade. Aqui
fica a produção dos 11 segmentos industriais do BEN, de quatro fontes oficiais:

- BEN, tabela 7.8: produção em toneladas de cimento, aço bruto, ferroligas, não ferrosos e
  papel e celulose, na mesma edição do consumo;
- Conab: produção de açúcar por safra;
- IBGE, PIM-PF: índices de volume por atividade (tabela 8888), por grupo (8885) e da indústria
  extrativa de Minas Gerais e do Pará (8888 por UF);
- IBGE, PIA-Empresa: gasto com energia por atividade (1842) e valor da transformação da
  extrativa por UF (1849), usados como pesos.

Regra: toneladas quando existem; índice da PIM-PF nos demais. Desenho e limites em
`docs/estimacao/producao_segmentos.md`.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from nemsbr.dados.mercado import _sidra

ANO_INI = 2002  # início da PIM-PF na CNAE 2.0
ANO_FIM = 2025
ANO_INDICE = 2022  # = 100, a base da PIM-PF

SIDRA = "https://apisidra.ibge.gov.br/values"
_MESES = f"p/{ANO_INI}01-{ANO_FIM}12"
URLS = {
    "ben_capitulo_7": (
        "https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/"
        "PublicacoesArquivos/publicacao-145/topico-515/"
        "Cap%C3%ADtulo%207%20(Energia%20e%20Socioeconomia)%20-%201970%20a%202025.xlsx"
    ),
    "conab_cana": (
        "https://portaldeinformacoes.conab.gov.br/downloads/arquivos/SerieHistoricaCana.txt"
    ),
    "ibge_pim_atividades": f"{SIDRA}/t/8888/n1/all/v/12606/{_MESES}/c544/all",
    "ibge_pim_grupos": f"{SIDRA}/t/8885/n1/all/v/12606/{_MESES}/c542/all",
    "ibge_pim_extrativa_uf": f"{SIDRA}/t/8888/n3/15,31/v/12606/{_MESES}/c544/129315",
    "ibge_pia_energia": f"{SIDRA}/t/1842/n1/all/v/831/p/2022,2023/c12762/all",
    "ibge_pia_extrativa_uf": f"{SIDRA}/t/1849/n3/15,31/v/811/p/2022/c12762/116880",
}

# Tabela 7.8 do BEN: título do bloco -> segmento do BEN.
BLOCOS_BEN = {
    "CIMENTO": "cimento",
    "FERRO-GUSA E AÇO": "ferro_gusa_e_aco",
    "FERROLIGAS": "ferro_ligas",
    "NÃO-FERROSOS E OUTROS METALÚRGICOS": "nao_ferrosos_e_outros_da_metalurgia",
    "PAPEL E CELULOSE": "papel_e_celulose",
}

# Segmentos que seguem uma série só da PIM-PF (código CNAE 2.0).
PIM_DIRETA = {"quimica": "20", "textil": "13", "ceramica": "23.4"}

# Segmentos compostos, pesados pelo gasto com energia na PIA. Ficam fora de "outros" as
# atividades 18 e 33, que só têm índice desde 2012 (menos de 2% do gasto do segmento), e a 19
# (refino e biocombustíveis), que no BEN é setor energético.
ALIMENTOS_SEM_ACUCAR = ["10.1", "10.2", "10.3", "10.4", "10.5", "10.6", "10.8", "10.9", "11"]
OUTROS = [
    *["12", "14", "15", "16", "21", "22", "23.1", "23.3", "23.9"],
    *["25", "26", "27", "28", "29", "30", "31", "32"],
]
PIM_ACUCAR = "10.7"
PIM_NAO_FERROSOS = "24.4"
UF_MINERACAO = {"Pará": "PA", "Minas Gerais": "MG"}

# A tonelagem de não ferrosos do BEN cai 27% em 2025 sem queda no consumo de energia nem na
# PIM-PF; nesse ano o índice segue a variação da PIM-PF.
ANOS_NAO_FERROSOS_PIM = [2025]

SEGMENTOS = [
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


# --- leitura -----------------------------------------------------------------------------


def ler_tabela_78(caminho: Path) -> pd.DataFrame:
    """Produção e consumo de energia por segmento na tabela 7.8 do BEN.
    Colunas: ano, segmento, mil_t, consumo_mil_tep. Célula vazia ou zero vira NaN na produção:
    é ano sem dado (ferroligas antes de 1973, não ferrosos antes de 1981)."""
    x = pd.read_excel(caminho, sheet_name="7.8", header=None)
    rotulo = x.apply(lambda r: next((str(v).strip() for v in r if isinstance(v, str)), ""), axis=1)
    i_ano = rotulo[rotulo.str.startswith("UNIDADE")].index[0]
    anos = pd.to_numeric(x.loc[i_ano], errors="coerce").dropna().astype(int)
    if anos.iloc[0] != 1970 or not (anos.diff().dropna() == 1).all():
        raise ValueError(f"tabela 7.8: anos fora do esperado ({anos.iloc[0]}–{anos.iloc[-1]})")
    partes = []
    for titulo, segmento in BLOCOS_BEN.items():
        i = rotulo[rotulo == titulo].index
        if len(i) != 1:
            raise ValueError(f"tabela 7.8: bloco {titulo!r} não encontrado")
        prod, cons = i[0] + 1, i[0] + 2
        if not rotulo[prod].startswith("PRODUÇÃO") or rotulo[cons] != "CONSUMO TOTAL":
            raise ValueError(f"tabela 7.8: linhas inesperadas em {titulo!r}")
        p = pd.to_numeric(x.loc[prod, anos.index], errors="coerce").to_numpy(dtype=float)
        c = pd.to_numeric(x.loc[cons, anos.index], errors="coerce").to_numpy(dtype=float)
        partes.append(
            pd.DataFrame({"ano": anos.to_numpy(), "segmento": segmento, "mil_t": p, "consumo": c})
        )
    d = pd.concat(partes, ignore_index=True).rename(columns={"consumo": "consumo_mil_tep"})
    d["mil_t"] = d["mil_t"].where(d["mil_t"] > 0)
    return d


def ler_acucar(caminho: Path) -> pd.DataFrame:
    """Produção de açúcar por safra, mil t. A safra t/t+1 (abril a março) conta no ano t, em que
    cai quase toda a moagem. Colunas: ano, safra, acucar_mil_t."""
    d = pd.read_csv(caminho, sep=";", encoding="latin1", dtype=str)
    d = d.apply(lambda c: c.str.strip())
    d["v"] = pd.to_numeric(d["producao_acucar_mil_t"].str.replace(",", "."), errors="coerce")
    a = d.groupby("ano_agricola")["v"].sum()
    out = pd.DataFrame(
        {"ano": a.index.str[:4].astype(int), "safra": a.index, "acucar_mil_t": a.to_numpy()}
    )
    return out[out.ano <= ANO_FIM].reset_index(drop=True)


def ler_cana(caminho: Path) -> pd.DataFrame:
    """ATR total da cana (mil t) e etanol de cana (mil m³) por safra, soma das UFs. A safra t/t+1
    conta no ano t, como em `ler_acucar`. Índice: ano. Colunas: atr, etanol_cana, anidro_cana."""
    d = pd.read_csv(caminho, sep=";", encoding="latin1", dtype=str)
    d = d.rename(columns=str.strip).apply(lambda c: c.str.strip())

    def num(c: str) -> pd.Series:
        return pd.to_numeric(d[c].str.replace(",", "."), errors="coerce").fillna(0.0)

    x = pd.DataFrame(
        {
            "ano": d["ano_agricola"].str[:4].astype(int),
            "atr": num("producao_mil_t") * num("produtcao_atr_kg_t") / 1e3,
            "etanol_cana": num("producao_etanol_total_mil_l") / 1e3,
            "anidro_cana": num("producao_etanol_anidro_mil_l") / 1e3,
        }
    )
    return x.groupby("ano").sum()


def _codigo_cnae(nome: str) -> str:
    """'3.10 Fabricação de...' (tabela 8888) -> '10'; '10.7 Fabricação...' (8885, PIA) -> '10.7'."""
    return nome.split(" ")[0]


def ler_pim(caminho: Path, secoes: bool = False) -> pd.DataFrame:
    """Média anual do índice da PIM-PF (2022 = 100), só anos com 12 meses.
    Colunas: ano, uf, codigo, atividade, indice. `secoes` indica a tabela 8888, em que o código
    da CNAE vem depois de '3.'."""
    d = _sidra(caminho)
    d["ano"] = d["D3C"].str[:4].astype(int)
    a = d.groupby(["ano", "D1N", "D4N"])["V"].agg(["mean", "count"]).reset_index()
    a = a[a["count"] == 12]
    codigo = a["D4N"].map(_codigo_cnae)
    if secoes:
        codigo = codigo.str.replace(r"^3\.", "", regex=True)
    return pd.DataFrame(
        {
            "ano": a["ano"],
            "uf": a["D1N"].map(UF_MINERACAO).fillna("BR"),
            "codigo": codigo,
            "atividade": a["D4N"].str.split(" ", n=1).str[1],
            "indice": a["mean"],
        }
    ).reset_index(drop=True)


def ler_pesos_energia(caminho: Path) -> pd.Series:
    """Compras de energia elétrica e combustíveis por atividade, soma de 2022 e 2023, R$ mil."""
    d = _sidra(caminho)
    return d.groupby(d["D4N"].map(_codigo_cnae))["V"].sum(min_count=2).dropna()


def ler_pesos_mineracao(caminho: Path) -> pd.Series:
    """Valor da transformação industrial da extrativa em MG e PA, 2022, R$ mil."""
    d = _sidra(caminho)
    return d.set_index(d["D1N"].map(UF_MINERACAO))["V"]


# --- índices por segmento ------------------------------------------------------------------


def _base100(s: pd.Series) -> pd.Series:
    return 100 * s / s.loc[ANO_INDICE]


def media_ponderada(indices: pd.DataFrame, pesos: pd.Series) -> pd.Series:
    """Índice de Laspeyres com pesos do ano base dos índices (linhas: anos; colunas: séries)."""
    w = pesos.reindex(indices.columns)
    if w.isna().any() or indices.isna().any().any():
        faltam = sorted({*w.index[w.isna()], *indices.columns[indices.isna().any()]})
        raise ValueError(f"índice ou peso ausente: {faltam}")
    return _base100(indices @ (w / w.sum()))


def encadear(principal: pd.Series, auxiliar: pd.Series, anos: list[int]) -> pd.Series:
    """Preenche `anos` da série principal com a variação da auxiliar a partir do ano mais
    próximo que a principal tem."""
    s = principal.drop([a for a in anos if a in principal.index]).dropna()
    novos = {}
    for a in anos:
        ref = min(s.index, key=lambda b: abs(b - a))
        novos[a] = s.loc[ref] * auxiliar.loc[a] / auxiliar.loc[ref]
    return pd.concat([s, pd.Series(novos, dtype=float)]).sort_index()


def montar_segmentos(
    tab78: pd.DataFrame,
    acucar: pd.DataFrame,
    pim: pd.DataFrame,
    pesos_energia: pd.Series,
    pesos_mineracao: pd.Series,
    parcela_cana: float,
) -> pd.DataFrame:
    """Índice de produção (2022 = 100) de cada segmento do BEN, ANO_INI–ANO_FIM, mais os dois
    componentes de alimentos e bebidas. `parcela_cana` é a participação dos produtos da cana no
    consumo de energia do segmento em 2022.
    Colunas: ano, segmento, componente, indice, mil_t, origem."""
    anos = list(range(ANO_INI, ANO_FIM + 1))
    br = pim[pim.uf == "BR"].pivot(index="ano", columns="codigo", values="indice").reindex(anos)
    ton = tab78.pivot(index="ano", columns="segmento", values="mil_t")
    idx: dict[tuple[str, str], pd.Series] = {}
    nivel: dict[tuple[str, str], pd.Series] = {}
    origem: dict[tuple[str, str], pd.Series] = {}

    def guardar(seg, s, orig, comp="total", t=None, encadeados=()):
        chave = (seg, comp)
        idx[chave] = _base100(s).reindex(anos)
        nivel[chave] = (t if t is not None else pd.Series(dtype=float)).reindex(anos)
        o = pd.Series(orig, index=anos)
        o[list(encadeados)] = "pim_encadeada"
        origem[chave] = o

    for seg in BLOCOS_BEN.values():
        t = ton[seg]
        if seg == "nao_ferrosos_e_outros_da_metalurgia":
            s = encadear(t.loc[ANO_INI:], br[PIM_NAO_FERROSOS], ANOS_NAO_FERROSOS_PIM)
            guardar(seg, s, "toneladas", t=t, encadeados=ANOS_NAO_FERROSOS_PIM)
        else:
            guardar(seg, t, "toneladas", t=t)
    for seg, cod in PIM_DIRETA.items():
        guardar(seg, br[cod], "pim")
    guardar("outros", media_ponderada(br[OUTROS], pesos_energia), "pim")

    ufs = pim[pim.uf != "BR"].pivot(index="ano", columns="uf", values="indice").reindex(anos)
    guardar("mineracao_e_pelotizacao", media_ponderada(ufs, pesos_mineracao), "pim")

    t = acucar.set_index("ano")["acucar_mil_t"]
    antes = [a for a in anos if a < t.index.min()]
    acu = encadear(t, br[PIM_ACUCAR], antes)
    seg = "alimentos_e_bebidas"
    guardar(seg, acu, "toneladas", "acucar", t, antes)
    demais = media_ponderada(br[ALIMENTOS_SEM_ACUCAR], pesos_energia)
    guardar(seg, demais, "pim", "exceto_acucar")
    partes = pd.DataFrame({c: idx[(seg, c)] for c in ("acucar", "exceto_acucar")})
    w = pd.Series({"acucar": parcela_cana, "exceto_acucar": 1 - parcela_cana})
    guardar(seg, media_ponderada(partes, w), "composta")

    out = pd.concat(
        pd.DataFrame(
            {
                "ano": anos,
                "segmento": s,
                "componente": c,
                "indice": idx[(s, c)].to_numpy(),
                "mil_t": nivel[(s, c)].to_numpy(),
                "origem": origem[(s, c)].to_numpy(),
            }
        )
        for s, c in idx
    )
    if out.indice.isna().any():
        raise ValueError("índice de produção com falha")
    return out.sort_values(["segmento", "componente", "ano"]).reset_index(drop=True)
