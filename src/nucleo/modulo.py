"""Base dos módulos e a visão restrita que cada módulo tem do barramento."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .barramento import Barramento
from .contratos import Contrato, ErroContrato


class VisaoEstado:
    """O pedaço do barramento que um módulo pode ver.

    Um módulo só lê o que declarou em `le`, mais as próprias saídas (`grava`),
    e nunca anos posteriores ao que está rodando.

    Com `leituras` (uma lista), cada consulta é anotada nela como (variável, região,
    setor, ano, valor ou None, iteração e módulo da última gravação ou None), para a
    execução passo a passo mostrar o que o módulo recebeu e de onde veio.
    """

    def __init__(
        self,
        barramento: Barramento,
        contrato: Contrato,
        ano: int,
        leituras: list | None = None,
    ):
        self._bar = barramento
        self._contrato = contrato
        self.ano = ano
        self._permitidas = set(contrato.le) | set(contrato.grava)
        self._leituras = leituras

    def _anotar(self, variavel: str, regiao: str, setor: str, ano: int) -> None:
        chave = (variavel, regiao, setor, int(ano))
        orig = self._bar.origem(chave) or (None, None)
        x = self._bar.valor(variavel, int(ano), regiao, setor) if orig[0] is not None else None
        self._leituras.append((variavel, regiao, setor, int(ano), x, *orig))

    def _checar(self, variavel: str, ano: int) -> None:
        if variavel not in self._permitidas:
            raise ErroContrato(
                f"módulo '{self._contrato.modulo}' tentou ler '{variavel}', "
                "que não está declarada no contrato"
            )
        if ano > self.ano:
            raise ErroContrato(
                f"módulo '{self._contrato.modulo}' tentou ler {variavel} de {ano}, "
                f"posterior ao ano em curso ({self.ano})"
            )

    def valor(
        self,
        variavel: str,
        regiao: str,
        setor: str = "total",
        ano: int | None = None,
        padrao: float | None = None,
    ) -> float:
        ano = self.ano if ano is None else ano
        self._checar(variavel, ano)
        if self._leituras is not None:
            self._anotar(variavel, regiao, setor, ano)
        return self._bar.valor(variavel, ano, regiao, setor, padrao=padrao)

    def tem(self, variavel: str, regiao: str, setor: str = "total", ano: int | None = None) -> bool:
        ano = self.ano if ano is None else ano
        self._checar(variavel, ano)
        if self._leituras is not None:
            self._anotar(variavel, regiao, setor, ano)
        return self._bar.tem(variavel, ano, regiao, setor)


class Modulo:
    """Base de todo módulo. Subclasses implementam `rodar`."""

    def __init__(self, contrato: Contrato, raiz: Path, entradas: dict[str, Any] | None = None):
        self.contrato = contrato
        self.raiz = Path(raiz)
        self.entradas = entradas or {}
        self.p = dict(contrato.parametros)

    @property
    def nome(self) -> str:
        return self.contrato.modulo

    def preparar(self, anos: list[int]) -> None:
        """Chamado uma vez antes da rodada (carregar dados, montar modelos)."""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        """Devolve linhas (variavel, regiao, setor, [ano], valor) para o ano."""
        raise NotImplementedError

    def linha(self, variavel: str, regiao: str, valor: float, setor: str = "total") -> dict:
        return {"variavel": variavel, "regiao": regiao, "setor": setor, "valor": float(valor)}
