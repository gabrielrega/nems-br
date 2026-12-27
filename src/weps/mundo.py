"""Balanço das regiões do mundo nas mesmas grandezas, com a W3 ligada ou desligada (BAL-W1).

Consumo primário por fonte, energia entregue por setor, eletricidade, geração, carvão, CO2, PIB e
população. O WHAM da rodada ligada grava as 15 regiões de fora; o Brasil, que aqui fica de fora, e o
total do mundo são de `regiao_brasil.py`.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from . import REGIOES, w3_dados
from .w3_dados import ANO0, ANOS, ARQUIVO, FONTES, SETORES, C, S

BRASIL = REGIOES.index("BRZ")
TWH = 3.412  # trilhões de Btu por TWh
MT_POR_TONELADA_CURTA = 0.907185
# eletricidade, calor e hidrogênio são transformados: contá-los somaria a mesma energia duas vezes
FONTES_PRIMARIAS = {
    "mundo_liquidos": ["cd", "ds", "et", "jf", "ks", "lg", "mg", "ob", "op", "pc", "rs", "sp"],
    "mundo_gas": ["ng"],
    "mundo_carvao": ["cl"],
    "mundo_nuclear": ["nu"],
    "mundo_hidro": ["he"],
    "mundo_eolica": ["wn"],
    "mundo_solar": ["sl"],
    "mundo_outras": ["gt", "bm", "ws", "or"],
}
GRUPOS_FONTE = {
    "mundo_carvao": ["cl"],
    "mundo_gas": ["ng"],
    "mundo_oleo": ["ds", "rs", "cd"],
    "mundo_nuclear": ["nu"],
    "mundo_hidro": ["he"],
    "mundo_eolica": ["wn"],
    "mundo_solar": ["sl"],
    "mundo_outras": ["gt", "bm", "ws", "or"],
}
GRUPOS_EMISSAO = {
    "mundo_carvao": ["cl"],
    "mundo_gas": ["ng"],
    "mundo_petroleo": ["cd", "ds", "jf", "ks", "lg", "mg", "op", "pc", "rs", "sp"],
}
GRUPOS_SETOR = {
    "mundo_edificios": ["rs", "cm"],
    "mundo_industria": ["in"],
    "mundo_transportes": ["tr"],
    "mundo_usinas": ["pg", "dh"],
    "mundo_nao_especificado": ["un"],
}
COMERCIO_CARVAO = ("mundo_consumo", "mundo_producao", "mundo_imp", "mundo_exp")
# variável: setores. É o que o Brasil precisa responder para entrar no balanço.
GRANDEZAS = {
    "weps_mundo_consumo": list(FONTES_PRIMARIAS),
    "weps_mundo_setor": list(GRUPOS_SETOR),
    "weps_mundo_eletricidade": ["total"],
    "weps_mundo_geracao": list(GRUPOS_FONTE),
    "weps_mundo_carvao": list(COMERCIO_CARVAO),
    "weps_mundo_emissoes": list(GRUPOS_EMISSAO),
    "weps_mundo_pib": ["total"],
    "weps_mundo_populacao": ["total"],
}
LIDOS = ("consumo", "geracao", "carvao", "emissoes", "pib")


class Pronto:
    """O IEO2023 no Brent da rodada, sem a W3: interpola os casos de preço."""

    def __init__(self, raiz: Path):
        with np.load(raiz / ARQUIVO) as z:
            self.dados = {
                f"{c}_{k}": z[f"{c}_{k}"].astype(float)
                for c in ("R", "HP", "LP")
                for k in (*LIDOS, "preco")
            }

    def ano(self, ano: int, caso: str, peso: float) -> dict[str, np.ndarray]:
        t, d = ano - ANO0, self.dados
        x = {k: (1 - peso) * d[f"R_{k}"][..., t] + peso * d[f"{caso}_{k}"][..., t] for k in LIDOS}
        x["carvao"] = x["carvao"] * MT_POR_TONELADA_CURTA
        return x

    def preco_carvao(self, ano: int, caso: str, peso: float) -> float:
        return preco_carvao(self.dados, ano, caso, peso)


def preco_carvao(dados: dict[str, np.ndarray], ano: int, caso: str, peso: float) -> float:
    """WHM-26: preço do carvão térmico no Japão, que importa tudo o que usa, 2025 = 1."""
    i, r = w3_dados.PRECOS.index("cl"), REGIOES.index("JPN")
    p = (1 - peso) * dados["R_preco"][i, 0, r] + peso * dados[f"{caso}_preco"][i, 0, r]
    return float(p[ano - ANO0] / p[2025 - ANO0])


def populacao(raiz: Path) -> pd.DataFrame:
    """Milhões, região × ano, do IEO2023."""
    d = pd.read_parquet(raiz / "build/weps/barramento_ieo2023_r.parquet")
    d = d[(d.variavel == "weps_populacao") & d.ano.isin(ANOS)]
    return d.pivot(index="regiao", columns="ano", values="valor")


def fatores_brasil(raiz: Path) -> dict[str, np.ndarray]:
    """Convenções da EIA para o Brasil, por ano: trilhões de Btu por TWh das fontes sem combustível
    e da biomassa, trilhões de Btu por milhão de t de carvão e o PIB em 2025. São razões, e não
    níveis: o Brasil da EIA não entra no balanço."""
    with np.load(raiz / ARQUIVO) as z:
        q, g = z["R_consumo"][:, :, BRASIL].astype(float), z["R_geracao"][:, BRASIL].astype(float)
        cl, pib = z["R_carvao"][0, BRASIL].astype(float), z["R_pib"][BRASIL].astype(float)
    out = {f: q[C[f], S["pg"]] / g[FONTES.index(f)] for f in ("nu", "he", "wn", "sl", "bm")}
    out["carvao_mt"] = q[C["cl"]].sum(0) / (cl * MT_POR_TONELADA_CURTA)
    return out | {"pib_2025": np.array(pib[2025 - ANO0])}


def trocar_brasil_no_carvao(base: np.ndarray, importacao: float) -> np.ndarray:
    """BAL-W2: a importação do Brasil da EIA sai, a do NEMS-BR entra, e os exportadores dividem a
    diferença na proporção do que exportam. `base`: consumo, produção, importação, exportação."""
    x = base.copy()
    d = (importacao - base[2, BRASIL]) * base[3] / base[3].sum()
    x[3] += d
    x[1] = np.maximum(x[1] + d, 0.0)
    return x


def linhas(x: dict[str, np.ndarray], pop: pd.Series) -> list[tuple[str, str, float, str]]:
    """(variável, região, valor, setor) das 15 regiões de fora. `x`: consumo (combustível × setor ×
    região), geração, emissões e PIB de um ano."""
    out = []
    finais = [S[s] for s in SETORES if s not in ("pg", "dh")]
    q = x["consumo"]
    for k, r in enumerate(REGIOES):
        if k == BRASIL:
            continue
        for g, combs in FONTES_PRIMARIAS.items():
            v = float(sum(q[C[f], :, k].sum() for f in combs))
            out.append(("weps_mundo_consumo", r, v, g))
        for g, setores in GRUPOS_SETOR.items():
            v = float(q[:, [S[s] for s in setores], k].sum())
            out.append(("weps_mundo_setor", r, v, g))
        out.append(
            ("weps_mundo_eletricidade", r, float(q[C["el"], finais, k].sum()) / TWH, "total")
        )
        for g, fontes in GRUPOS_FONTE.items():
            v = float(sum(x["geracao"][FONTES.index(f), k] for f in fontes))
            out.append(("weps_mundo_geracao", r, v, g))
        for g, combs in GRUPOS_EMISSAO.items():
            v = float(sum(x["emissoes"][C[f], :, k].sum() for f in combs))
            out.append(("weps_mundo_emissoes", r, v, g))
        out.append(("weps_mundo_pib", r, float(x["pib"][k]), "total"))
        out.append(("weps_mundo_populacao", r, float(pop[r]), "total"))
    return out


def linhas_carvao(x: np.ndarray) -> list[tuple[str, str, float, str]]:
    return [
        ("weps_mundo_carvao", r, float(x[n, k]), g)
        for k, r in enumerate(REGIOES)
        if k != BRASIL
        for n, g in enumerate(COMERCIO_CARVAO)
    ]
