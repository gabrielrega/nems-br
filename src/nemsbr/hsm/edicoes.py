"""Edições passadas do PDE: produção de petróleo e de gás natural por classe de recurso.

As edições até o PDE 2024 trazem tabelas no PDF; as de 2026 a 2029, planilhas; as de 2030 a 2034, só
gráficos com o rótulo do total. As funções daqui leem o texto de cada página ou planilha e conferem
que as classes somam o total publicado.
"""

from __future__ import annotations

import re

import pandas as pd

ROTULOS = {
    "RT": "reserva",
    "RC": "contingente",
    "RND-E": "nao_descoberto_empresas",
    "RND": "nao_descoberto_empresas",  # PDE 2019: só áreas contratadas
    "RND-U": "nao_descoberto_uniao",
    "União": "nao_descoberto_uniao",
    "TOTAL": "total",
    "Total": "total",
    "TOTAL (LÍQUIDA)": "total",
}
NUMERO = re.compile(r"^(-|\d{1,3}(?:[.,]\d+)?)$")


def _valor(x: str) -> float:
    return 0.0 if x == "-" else float(x.replace(",", "."))


def ler_tabela(texto: str, titulo: str, inicio: int, fim: int) -> pd.DataFrame:
    """Tabela "classe × ano" no texto de uma página: cada rótulo seguido de um número por ano.
    Aceita também a tabela só com os totais, sem rótulo. Linhas: anos; colunas: classes.

    `titulo` só confere que a página é a certa: no PDE 2020 e no de 2019 ele fica longe da tabela.
    A tabela é a primeira cujo cabeçalho tem os anos de `inicio` a `fim`, depois do título quando
    há uma lá."""
    if titulo not in " ".join(texto.split()):
        raise ValueError(f"a página não tem a tabela {titulo!r}")
    itens = [x.strip() for x in texto.splitlines() if x.strip()]
    anos = [str(a) for a in range(inicio, fim + 1)]
    limpos = [x.removesuffix("(*)") for x in itens]
    n = len(anos)
    comecos = [i for i in range(len(itens)) if limpos[i : i + n] == anos]
    ultimo_erro = "sem cabeçalho de anos"
    for i in comecos:
        achadas: dict[str, list[float]] = {}
        j = i + n
        while j < len(itens):
            bloco = itens[j + 1 : j + 1 + n]
            if itens[j] in ROTULOS and len(bloco) == n and all(NUMERO.match(x) for x in bloco):
                classe = ROTULOS[itens[j]]
                if classe in achadas:
                    break
                achadas[classe] = [_valor(x) for x in bloco]
                j += 1 + n
                if classe == "total":
                    break
            elif achadas or j - (i + n) > 3:  # acabou a tabela, ou não é a que se procura
                break
            else:
                j += 1
        if not achadas and all(NUMERO.match(x) for x in itens[i + n : i + 2 * n]):
            achadas["total"] = [_valor(x) for x in itens[i + n : i + 2 * n]]
        if "total" in achadas:
            return pd.DataFrame(achadas, index=pd.Index(range(inicio, fim + 1), name="ano"))
        ultimo_erro = "nenhuma tabela com total"
    raise ValueError(f"{titulo}: {ultimo_erro}")


def ler_rotulos(
    texto: str, titulo: str, inicio: int, fim: int, extremos: tuple[float, float]
) -> pd.DataFrame:
    """Totais de um gráfico, pelos rótulos: a única sequência de números, um por ano, que começa e
    termina nos `extremos` (lidos no gráfico; a página repete a curva da edição anterior)."""
    if titulo not in " ".join(texto.split()):
        raise ValueError(f"a página não tem o gráfico {titulo!r}")
    n = fim - inicio + 1
    itens = [x.strip() for x in texto.splitlines() if x.strip()]
    achados = []
    for i in range(len(itens) - n + 1):
        if all(NUMERO.match(x) and x != "-" for x in itens[i : i + n]):
            v = [_valor(x) for x in itens[i : i + n]]
            if (v[0], v[-1]) == extremos:
                achados.append(v)
    if len(achados) != 1:
        raise ValueError(f"{titulo}: {len(achados)} sequências de {extremos[0]} a {extremos[1]}")
    return pd.DataFrame({"total": achados[0]}, index=pd.Index(range(inicio, fim + 1), name="ano"))


def ler_brent(texto: str, titulo: str, inicio: int, fim: int) -> pd.Series:
    """Primeira coluna (Brent) da tabela de preços: cada ano seguido do preço."""
    if titulo not in " ".join(texto.split()):
        raise ValueError(f"a página não tem a tabela {titulo!r}")
    s = " ".join(texto.split())
    out = {
        a: float(re.search(rf"\b{a} (\d+,\d\d) ", s)[1].replace(",", "."))
        for a in range(inicio, fim + 1)
    }
    return pd.Series(out, name="brent").rename_axis("ano")


def ler_planilha(bruto: pd.DataFrame) -> pd.DataFrame:
    """Aba de uma planilha do PDE 2026, 2027 ou 2029 (lida sem cabeçalho)."""
    rotulo = {c: ROTULOS[v] for c, v in enumerate(_linha(bruto, "Total")) if v in ROTULOS}
    col = next(
        c for c in bruto if pd.to_numeric(bruto[c], errors="coerce").between(2000, 2050).sum() > 5
    )
    ano = pd.to_numeric(bruto[col], errors="coerce")
    d = bruto[ano.between(2000, 2050)]
    out = d[list(rotulo)].rename(columns=rotulo).apply(pd.to_numeric, errors="coerce").fillna(0.0)
    out.index = pd.Index(ano[d.index].astype(int), name="ano")
    return out


def _linha(bruto: pd.DataFrame, texto: str) -> list:
    for _, r in bruto.iterrows():
        v = [str(x).strip() for x in r]
        if texto in v and "RT" in v:
            return v
    raise ValueError("planilha sem o cabeçalho das classes")


def conferir(t: pd.DataFrame, tolerancia: float) -> None:
    """As classes somam o total publicado, ano a ano."""
    classes = [c for c in t if c != "total"]
    if classes and (dif := (t[classes].sum(axis=1) - t.total).abs().max()) > tolerancia:
        raise ValueError(f"as classes não somam o total: diferença de {dif:.3f}")
