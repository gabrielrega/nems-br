"""Fronteira única do Brasil entre o NEMS-BR e o WEPS (passo 3 de docs/weps_brasil.md).

`config/fronteira_brasil.yaml` diz, para cada grandeza, de onde ela sai em cada modelo, a definição
e o que já está ligado. Este módulo calcula as três colunas (NEMS-BR, WEPS da rodada e EIA) e acha
os dados do Brasil que ainda saem de uma parcela da América do Sul e Central.
"""

from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path

import pandas as pd
import yaml

BRASIL, VIZINHA = "BRZ", "CSA"
BASE = 2026
ARQUIVO = "config/fronteira_brasil.yaml"
ANOS_PARCELA = list(range(2022, 2051))


def ler(raiz: Path) -> dict:
    return yaml.safe_load((raiz / ARQUIVO).read_text("utf-8"))


def _soma_barramento(tabela: pd.DataFrame, regiao: str, termos: list[dict]) -> pd.Series:
    """`tabela`: (variavel, regiao, setor) × ano."""
    total = 0.0
    for t in termos:
        x = tabela.loc[(t["variavel"], regiao), :]
        fora = t.get("exceto", [])
        setores = [s for s in x.index if fnmatch(s, t["setor"]) and s.rsplit("_", 1)[0] not in fora]
        if not setores:
            raise KeyError(f"{t['variavel']}/{t['setor']} não existe na região {regiao}")
        if t["setor"] == "*" and "total" in setores:
            setores = ["total"]
        total = total + x.loc[setores].sum() * t.get("fator", 1.0)
    return total


def _soma_restart(store: pd.HDFStore, chaves: list[str], termos: list[dict]) -> pd.Series:
    total = 0.0
    for t in termos:
        fora = tuple(t.get("exceto", []))
        ks = [k for k in chaves if fnmatch(k, t["serie"]) and k.count("/") == t["serie"].count("/")]
        ks = [k for k in ks if not (fora and k.startswith(fora))]
        if not ks:
            raise KeyError(f"{t['serie']} não existe no restart")
        for k in ks:
            x = store[k]
            if BRASIL in x.index:
                total = total + x.loc[BRASIL].astype(float) * t.get("fator", 1.0)
    return total


def _indice(x: pd.Series, item: dict) -> pd.Series:
    return x / x[BASE] * 100 if item.get("indice") else x


def do_barramento(fronteira: dict, tabela: pd.DataFrame, lado: str) -> dict[str, pd.Series]:
    """Os itens calculados numa rodada. `lado`: `nems` (região BR) ou `weps` (BRZ)."""
    regiao = {"nems": "BR", "weps": BRASIL}[lado]
    return {
        nome: _indice(_soma_barramento(tabela, regiao, i[lado]), i)
        for nome, i in fronteira["itens"].items()
        if lado in i
    }


def da_eia(fronteira: dict, restart: Path) -> dict[str, pd.Series]:
    with pd.HDFStore(restart, "r") as store:
        chaves = [k[1:] for k in store.keys()]
        return {
            nome: _indice(_soma_restart(store, chaves, i["eia"]), i)
            for nome, i in fronteira["itens"].items()
            if "eia" in i
        }


def sai_de_parcela(brasil: pd.Series, vizinha: pd.Series) -> bool:
    """A série do Brasil é uma razão fixa da região vizinha, e não só duas séries constantes ou que
    crescem à mesma taxa."""
    brasil, vizinha = brasil.astype(float), vizinha.astype(float)
    if brasil.abs().max() < 1e-9 or vizinha.abs().min() < 1e-9:
        return False
    razao = brasil / vizinha
    if razao.std() > 1e-4 * abs(razao.mean()) or abs(razao.mean() - 1) < 1e-6:
        return False
    # constante, ou à taxa constante: a razão fixa não prova nada
    taxa = brasil.pct_change().dropna()
    return bool(taxa.std() > 1e-4)


def parcelas_no_restart(restart: Path, series: list[str] | None = None) -> set[str]:
    achadas = set()
    with pd.HDFStore(restart, "r") as store:
        for k in series or [k[1:] for k in store.keys() if not k.startswith("/_")]:
            x = store[k]
            if not isinstance(x, pd.DataFrame) or not {BRASIL, VIZINHA} <= set(x.index):
                continue
            anos = [a for a in ANOS_PARCELA if a in x.columns]
            if len(anos) > 10 and sai_de_parcela(x.loc[BRASIL, anos], x.loc[VIZINHA, anos]):
                achadas.add(k)
    return achadas
