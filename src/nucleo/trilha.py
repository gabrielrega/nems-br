"""Trilha da rodada: o que aconteceu em cada passo, gravado em disco.

O integrador emite um evento a cada módulo, iteração e ano. O `GravadorTrilha` anota esses
eventos durante a rodada e os grava em `<rodada>/trilha/`; a `Trilha` os lê de volta, em
qualquer ordem, para a interface percorrer a rodada pronta sem executar o modelo de novo.

  passos.parquet     um passo por linha: módulo, fim de iteração ou fim de ano
  leituras.parquet   cada consulta de um módulo ao barramento, com a origem do valor
  gravacoes.parquet  cada valor gravado: saída bruta, valor gravado (depois da relaxação),
                     valor da iteração anterior e λ
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .integrador import Detalhe, Evento, StatusAno

PASTA = "trilha"
_PASSOS = [
    "passo",
    "tipo",
    "ano",
    "iteracao",
    "modulo",
    "indice",
    "total",
    "variacao",
    "variavel_mais_lenta",
    "convergiu",
]
_LEITURAS = ["passo", "variavel", "regiao", "setor", "ano", "valor", "iteracao", "modulo"]
_GRAVACOES = [
    "passo",
    "variavel",
    "regiao",
    "setor",
    "ano",
    "bruto",
    "gravado",
    "anterior",
    "lambda",
]


class GravadorTrilha:
    def __init__(self):
        self._passos: list[tuple] = []
        self._leituras: list[tuple] = []
        self._gravacoes: list[tuple] = []

    def anotar(self, ev: Evento) -> None:
        k = len(self._passos)
        convergiu = bool(ev.status.convergiu) if ev.status is not None else None
        lenta = ev.status.variavel_mais_lenta if ev.status is not None else ev.variavel_mais_lenta
        self._passos.append(
            (
                k,
                ev.tipo,
                ev.ano,
                ev.iteracao,
                ev.modulo,
                ev.indice,
                ev.total,
                ev.variacao,
                lenta,
                convergiu,
            )
        )
        det = ev.detalhe
        if det is None:
            return
        self._leituras.extend((k, *lei) for lei in det.leituras)
        for (v, r, s, a, x), lin in zip(det.bruto, det.gravado, strict=True):
            c = (v, r, s, a)
            self._gravacoes.append((k, *c, x, lin[4], det.anterior.get(c), det.lambdas.get(c)))

    def salvar(self, pasta: str | Path) -> None:
        pasta = Path(pasta) / PASTA
        pasta.mkdir(parents=True, exist_ok=True)
        passos = pd.DataFrame(self._passos, columns=_PASSOS).astype(
            {"indice": "Int64", "total": "Int64", "convergiu": "boolean", "variacao": float}
        )
        leituras = pd.DataFrame(self._leituras, columns=_LEITURAS).astype(
            {"valor": float, "iteracao": "Int64"}
        )
        gravacoes = pd.DataFrame(self._gravacoes, columns=_GRAVACOES).astype(
            {"anterior": float, "lambda": float}
        )
        for nome, df in (("leituras", leituras), ("gravacoes", gravacoes), ("passos", passos)):
            df.to_parquet(pasta / f"{nome}.parquet", index=False, compression="zstd")


def _nada(x):
    """None no lugar de NaN/NA; o resto, em tipos do Python."""
    if pd.isna(x):
        return None
    return x.item() if hasattr(x, "item") else x


class Trilha:
    """Leitura de uma trilha gravada, com acesso direto a qualquer passo."""

    def __init__(self, passos: pd.DataFrame, leituras: pd.DataFrame, gravacoes: pd.DataFrame):
        self._passos = passos
        self._leituras = leituras
        self._gravacoes = gravacoes
        n = np.arange(len(passos) + 1)
        self._ini_lei = np.searchsorted(leituras["passo"].to_numpy(), n)
        self._ini_grav = np.searchsorted(gravacoes["passo"].to_numpy(), n)
        self._ano_grav = gravacoes["ano"].to_numpy()
        self.tipos: list[str] = passos["tipo"].tolist()
        self.anos: list[int] = passos["ano"].tolist()
        self.iteracoes: list[int] = passos["iteracao"].tolist()
        self.modulos: list[str | None] = [_nada(m) for m in passos["modulo"]]

    @staticmethod
    def existe(pasta: str | Path) -> bool:
        return (Path(pasta) / PASTA / "passos.parquet").exists()

    @classmethod
    def carregar(cls, pasta: str | Path) -> Trilha:
        p = Path(pasta) / PASTA
        return cls(
            *(pd.read_parquet(p / f"{n}.parquet") for n in ("passos", "leituras", "gravacoes"))
        )

    def __len__(self) -> int:
        return len(self._passos)

    def evento(self, k: int) -> Evento:
        """O evento do passo `k`, igual ao que o integrador emitiu durante a rodada."""
        p = self._passos.iloc[k]
        tipo, ano, it = p["tipo"], int(p["ano"]), int(p["iteracao"])
        variacao, lenta = _nada(p["variacao"]), _nada(p["variavel_mais_lenta"])
        status = None
        if tipo == "ano":
            status = StatusAno(ano, it, bool(p["convergiu"]), variacao, lenta)
            lenta = None  # no evento de fim de ano, só o status traz a variável
        return Evento(
            tipo,
            ano,
            it,
            _nada(p["modulo"]),
            _nada(p["indice"]),
            _nada(p["total"]),
            variacao,
            lenta,
            status,
            self.detalhe(k) if tipo == "modulo" else None,
        )

    def detalhe(self, k: int) -> Detalhe:
        lei = self._leituras.iloc[self._ini_lei[k] : self._ini_lei[k + 1]]
        leituras = [
            (v, r, s, a, _nada(x), _nada(it), _nada(m))
            for v, r, s, a, x, it, m in lei[_LEITURAS[1:]].itertuples(index=False, name=None)
        ]
        bruto, gravado, anterior, lambdas = [], [], {}, {}
        grav = self._gravacoes.iloc[self._ini_grav[k] : self._ini_grav[k + 1]]
        for v, r, s, a, x, g, ant, lam in grav[_GRAVACOES[1:]].itertuples(index=False, name=None):
            c = (v, r, s, a)
            bruto.append((*c, x))
            gravado.append((*c, g))
            if not pd.isna(ant):
                anterior[c] = ant
            if not pd.isna(lam):
                lambdas[c] = lam
        return Detalhe(leituras, bruto, gravado, anterior, lambdas)

    def registro_do_ano(self, k: int, ano: int) -> list[tuple[str, str, str, float, int, str]]:
        """O barramento do ano logo depois do passo `k`, com a origem de cada valor:
        (variável, região, setor, valor, iteração, módulo da última gravação)."""
        fim = self._ini_grav[k + 1]
        g = self._gravacoes.iloc[np.flatnonzero(self._ano_grav[:fim] == ano)]
        ultimos: dict[tuple, tuple] = {}
        colunas = ["variavel", "regiao", "setor", "gravado", "passo"]
        for v, r, s, x, p in g[colunas].itertuples(index=False, name=None):
            ultimos[(v, r, s)] = (x, self.iteracoes[p], self.modulos[p])
        return [(*c, *o) for c, o in ultimos.items()]
