"""Barramento de estado: tabela longa (variável, região, setor, ano, valor).

Substitui o arquivo "restart" do NEMS e do WEPS. Os módulos só conversam por aqui.
Guarda o valor corrente de cada chave e o histórico de todas as iterações, que
alimenta o diagnóstico de convergência.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .registro import CHAVES, COLUNAS, Registro

Chave = tuple[str, str, str, int]


class Barramento:
    def __init__(self, registro: Registro):
        self.registro = registro
        self._estado: dict[Chave, float] = {}
        self._historico: list[tuple[str, str, str, int, int, str, float]] = []
        self._origem: dict[Chave, tuple[int, str]] = {}  # última gravação: (iteração, módulo)

    # --- escrita -----------------------------------------------------------
    def gravar(self, df: pd.DataFrame, *, iteracao: int, modulo: str) -> None:
        self.gravar_linhas(
            df[COLUNAS].itertuples(index=False, name=None), iteracao=iteracao, modulo=modulo
        )

    def gravar_linhas(self, linhas, *, iteracao: int, modulo: str) -> None:
        """Grava linhas (variável, região, setor, ano, valor)."""
        for v, r, s, a, x in linhas:
            chave = (v, r, s, int(a))
            self._estado[chave] = float(x)
            self._origem[chave] = (iteracao, modulo)
            self._historico.append((v, r, s, int(a), iteracao, modulo, float(x)))

    def semear(self, df: pd.DataFrame, origem: str = "semente") -> None:
        """Grava valores iniciais (por exemplo, o ano base) com iteração 0."""
        self.gravar(df, iteracao=0, modulo=origem)

    # --- leitura -----------------------------------------------------------
    def valor(
        self,
        variavel: str,
        ano: int,
        regiao: str,
        setor: str = "total",
        padrao: float | None = None,
    ) -> float:
        chave = (variavel, regiao, setor, int(ano))
        if chave in self._estado:
            return self._estado[chave]
        if padrao is not None:
            return padrao
        raise KeyError(f"barramento sem valor para {chave}")

    def tem(self, variavel: str, ano: int, regiao: str, setor: str = "total") -> bool:
        return (variavel, regiao, setor, int(ano)) in self._estado

    def ler(self, variavel: str | None = None, ano: int | None = None) -> pd.DataFrame:
        linhas = [
            (*k, x)
            for k, x in self._estado.items()
            if (variavel is None or k[0] == variavel) and (ano is None or k[3] == ano)
        ]
        return pd.DataFrame(linhas, columns=COLUNAS)

    def valores_do_ano(self, ano: int) -> dict[Chave, float]:
        return {k: x for k, x in self._estado.items() if k[3] == ano}

    def origem(self, chave: Chave) -> tuple[int, str] | None:
        """Iteração e módulo da última gravação da chave (None se nunca foi gravada)."""
        return self._origem.get(chave)

    def registro_do_ano(self, ano: int) -> list[tuple[str, str, str, float, int, str]]:
        """Estado do ano com a origem de cada valor: (variável, região, setor, valor,
        iteração, módulo da última gravação)."""
        return [
            (k[0], k[1], k[2], x, *self._origem.get(k, (0, "?")))
            for k, x in self._estado.items()
            if k[3] == ano
        ]

    def estado(self) -> pd.DataFrame:
        df = pd.DataFrame([(*k, x) for k, x in self._estado.items()], columns=COLUNAS)
        return df.sort_values(CHAVES, ignore_index=True)

    def historico(self) -> pd.DataFrame:
        return pd.DataFrame(self._historico, columns=CHAVES + ["iteracao", "modulo", "valor"])

    # --- persistência ------------------------------------------------------
    def salvar(self, pasta: str | Path) -> None:
        pasta = Path(pasta)
        pasta.mkdir(parents=True, exist_ok=True)
        self.estado().to_parquet(pasta / "estado.parquet", index=False)
        self.historico().to_parquet(pasta / "historico.parquet", index=False)

    @classmethod
    def carregar(cls, pasta: str | Path, registro: Registro) -> Barramento:
        pasta = Path(pasta)
        bar = cls(registro)
        estado = pd.read_parquet(pasta / "estado.parquet")
        for v, r, s, a, x in estado[COLUNAS].itertuples(index=False, name=None):
            bar._estado[(v, r, s, int(a))] = float(x)
        hist = pd.read_parquet(pasta / "historico.parquet")
        bar._historico = list(
            hist[CHAVES + ["iteracao", "modulo", "valor"]].itertuples(index=False, name=None)
        )
        for v, r, s, a, it, mod, _ in bar._historico:
            bar._origem[(v, r, s, int(a))] = (int(it), mod)
        return bar
