"""O que as abas compartilham numa sessão: a lista de cenários, a escolha e as cores."""

from __future__ import annotations

import os
import subprocess
from functools import lru_cache
from pathlib import Path

import pandas as pd
from shiny import reactive, ui

from interface import catalogo
from interface.catalogo import Cenario
from interface.entradas import CONFIG_PADRAO, texto_mudanca
from interface.fila import Fila
from interface.graficos import CORES
from interface.indicadores import ANO_BASE, HISTORICO, Dados, Medida
from nucleo import execucao

MAX_COMPARADOS = 3


def achar_raiz() -> Path:
    if "NEMS_RAIZ" in os.environ:
        return Path(os.environ["NEMS_RAIZ"]).resolve()
    return Path(__file__).resolve().parents[2]


RAIZ = achar_raiz()
FILA = Fila(RAIZ)


def versao_atual() -> str | None:
    """A versão do modelo e dos dados no commit atual (mudanças sem commit não contam)."""
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=RAIZ, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
    return catalogo.versao_modelo(RAIZ, commit)


def base_sugerida(cenarios: list[Cenario]) -> str | None:
    """A referência mais nova do modelo completo; sem ela, o cenário mais novo."""
    visiveis = [c for c in cenarios if not c.arquivado]
    for c in visiveis:
        if c.config == CONFIG_PADRAO and not c.mudou:
            return c.id
    return visiveis[0].id if visiveis else None


def diferencas(base: Cenario, outro: Cenario) -> list[str]:
    """O que `outro` tem de diferente de `base`, em palavras."""
    if base.config != outro.config:
        return [outro.modelo, *(texto_mudanca(k, v) for k, v in outro.mudou.items())]
    return [texto_mudanca(k, v) for k, v in outro.entradas.items() if v != base.entradas.get(k)]


class Tela:
    def __init__(self, input, session):
        self.input, self.session = input, session
        self.versao = reactive.value(0)  # muda quando cenários ou preços do Brent mudam
        self.partida = reactive.value(None)  # (configuração, entradas) para o Novo cenário
        self.indicador = reactive.value("producao_petroleo")
        self._cores: dict[str, str] = {}
        self._dados: dict[str, Dados] = {}
        self._pedido: tuple[str | None, list[str]] | None = None
        self.cenarios = reactive.calc(self._cenarios)
        self.escolhidos = reactive.calc(self._escolhidos)

    def avisar(self) -> None:
        with reactive.isolate():
            self.versao.set(self.versao() + 1)

    def _cenarios(self) -> list[Cenario]:
        self.versao()
        return catalogo.listar(RAIZ)

    def visiveis(self) -> list[Cenario]:
        return [c for c in self.cenarios() if not c.arquivado]

    def titulos(self) -> dict[str, str]:
        return {c.id: c.titulo for c in self.visiveis()}

    def _escolhidos(self) -> list[Cenario]:
        """A base e os comparados, nessa ordem."""
        por_id = {c.id: c for c in self.cenarios()}
        ids = [self.input.g_base(), *(self.input.g_outros() or ())]
        out = [por_id[i] for i in dict.fromkeys(ids) if i in por_id][: MAX_COMPARADOS + 1]
        # a cor acompanha o cenário enquanto ele estiver na tela
        self._cores = {i: c for i, c in self._cores.items() if i in {x.id for x in out}}
        for c in out:
            if c.id not in self._cores:
                self._cores[c.id] = next(
                    x for x in CORES[: MAX_COMPARADOS + 1] if x not in self._cores.values()
                )
        return out

    def cor(self, rid: str) -> str:
        return self._cores.get(rid, CORES[0])

    def dados(self, rid: str) -> Dados:
        if rid not in self._dados:
            if len(self._dados) > 24:
                self._dados.clear()
            estado, obs, defl = catalogo.estado(RAIZ, rid), observado(), None
            if obs is not None and estado["ano"].min() < ANO_BASE:
                # o teste retroativo roda com o Brent em dólares correntes
                defl = obs.medir(Medida((("deflator_dolar", "total"),)))
            self._dados[rid] = Dados(estado, defl)
        return self._dados[rid]

    def abrir(self, base: str | None, outros: list[str], aba: str = "Painel") -> None:
        """Põe cenários na tela e vai para a aba. O pedido é aplicado junto com as listas."""
        self._pedido = (base, outros)
        self.avisar()
        ui.update_navset("abas", selected=aba)

    def atualizar_escolha(self) -> None:
        titulos = self.titulos()
        with reactive.isolate():
            base, outros = self.input.g_base(), list(self.input.g_outros() or ())
        if self._pedido is not None:
            base, outros = self._pedido[0] or base, self._pedido[1]
            self._pedido = None
        if base not in titulos:
            base = base_sugerida(self.cenarios())
        outros = [i for i in outros if i in titulos and i != base][:MAX_COMPARADOS]
        ui.update_select("g_base", choices=titulos, selected=base)
        ui.update_selectize("g_outros", choices=titulos, selected=outros)


@lru_cache(maxsize=1)
def observado() -> Dados | None:
    """As séries observadas de 2010 a 2025, com os nomes de variável do modelo."""
    arq = RAIZ / HISTORICO
    return Dados(pd.read_parquet(arq)) if arq.exists() else None


def pasta(rid: str) -> Path:
    return RAIZ / "rodadas" / rid


def rodando() -> bool:
    return execucao.em_curso(RAIZ) is not None or bool(FILA.espera)
