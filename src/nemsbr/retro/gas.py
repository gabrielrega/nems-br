"""Balanço de gás realizado para o teste retroativo (fase 5, etapa 3): NGMM-BR.

O gás disponível é o da ANP (produção menos reinjeção, queima e consumo próprio do E&P). As
UPGNs, a importação e os usos vêm do BEN, convertidos pela razão entre a produção do BEN e a da
ANP. O BEN conta o gás produzido a 0,993 tep por mil m³ e o importado a 0,880 (gás seco); aqui
tudo está na mesma energia por m³, a da produção, e por isso o volume importado sai menor que o
do Anuário. A divisão da importação entre gasoduto e GNL é a do Anuário da ANP.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

DIAS = 365.0  # como em scripts/calibrar_gas.py
USOS_TERMICOS = "CENTRAIS ELÉTRICAS DE SERVIÇO PÚBLICO"
PERDAS_E_TRANSFORMACAO = [
    "CENTRAIS ELÉTRICAS AUTOPRODUTORAS",
    "OUTRAS TRANSFORMAÇÕES",
    "PERDAS NA DISTRIBUIÇÃO E ARMAZENAGEM",
]


def ler_linhas_anuario(arquivo: Path, linhas: dict[str, str]) -> pd.DataFrame:
    """Linhas de uma tabela anual do Anuário, pelo começo do rótulo (índice: ano)."""
    d = pd.read_excel(arquivo, header=None)
    for i in range(12):
        anos = pd.to_numeric(d.iloc[i, 1:], errors="coerce")
        if anos.between(1990, 2100).sum() >= 5:
            break
    else:
        raise ValueError(f"{arquivo.name}: cabeçalho de anos não encontrado")
    colunas = [c for c in anos.index if 1990 <= anos[c] <= 2100]
    out = {}
    for prefixo, nome in linhas.items():
        achadas = d.index[d[0].astype(str).str.strip().str.startswith(prefixo)]
        if len(achadas) == 0:
            raise ValueError(f"{arquivo.name}: linha '{prefixo}' não encontrada")
        v = pd.to_numeric(d.loc[achadas[0], colunas], errors="coerce").fillna(0.0)
        out[nome] = pd.Series(v.to_numpy(float), index=anos[colunas].astype(int))
    return pd.DataFrame(out)


def balanco(
    ben: pd.DataFrame, ep: pd.DataFrame, importacao: pd.DataFrame, anos: list[int]
) -> pd.DataFrame:
    """Milhões de m³/d por ano. `demanda` é o que fecha a oferta (nacional mais importação);
    `demanda_usos` soma os usos do BEN, sem o consumo próprio do E&P, e serve de conferência."""
    b = ben[ben.fonte == "GÁS NATURAL"].pivot_table(index="ano", columns="conta", values="valor")
    e = ep.groupby(["ano", "variavel"]).valor.sum().unstack() / 1e3 / DIAS
    fator = b["PRODUÇÃO"] / e.gas_producao_mil_m3  # tep mil por milhão de m³/d
    b = b.div(fator, axis=0)
    t = pd.DataFrame(index=anos)
    t["tep_por_milhao_m3_dia"] = fator
    t["disponivel"] = e.gas_disponivel_mil_m3
    t["upgn"] = -b["PLANTAS DE GÁS NATURAL"]
    t["fracao_upgn"] = t.upgn / t.disponivel
    t["nacional"] = t.disponivel - t.upgn
    t["importacao"] = b["IMPORTAÇÃO"]
    i = importacao.pivot(index="ano", columns="origem", values="valor")
    t["gasoduto"] = t.importacao * i.gasoduto / i.total
    t["gnl"] = t.importacao - t.gasoduto
    t["demanda"] = t.nacional + t.importacao
    t["termico"] = -b[USOS_TERMICOS]
    t["nao_termico"] = t.demanda - t.termico
    t["demanda_usos"] = (
        b["CONSUMO FINAL"]
        - e.gas_consumo_proprio_mil_m3
        + t.termico
        - b[PERDAS_E_TRANSFORMACAO].sum(axis=1)
    )
    return t.loc[anos]
