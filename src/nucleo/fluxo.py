"""Mapa das passagens entre módulos, derivado dos contratos e da ordem da rodada.

Cada variável que um módulo lê vem de algum módulo que a grava. Como o integrador roda os
módulos em sequência (Gauss-Seidel), há dois tipos de passagem:

- **adiante**: o fornecedor roda antes do leitor, e o leitor recebe o valor desta mesma
  iteração;
- **retorno**: o fornecedor só roda depois do leitor, e o leitor recebe o valor da iteração
  anterior. São as passagens de retorno que obrigam o ano a iterar.

Se mais de um módulo grava a variável, o fornecedor é o último a gravar antes do leitor
(ou, num retorno, o último da sequência). Os módulos ligados por passagens de ida e de
volta formam um laço (componente fortemente conexo do grafo).

Também mede, a partir do histórico de uma rodada, quanto as saídas de cada módulo mudaram
de uma iteração para a outra: é assim que se vê uma mudança atravessar as passagens.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
import yaml

from .contratos import Contrato
from .registro import Registro


@dataclass(frozen=True)
class Passagem:
    variavel: str
    de: str  # módulo que grava
    para: str  # módulo que lê
    tipo: str  # "adiante" ou "retorno"
    sobrescreve: tuple[str, ...] = ()  # outros módulos que gravam a mesma variável


@dataclass
class Fluxo:
    modulos: list[str]
    tipos: dict[str, str]  # módulo -> espelho, real ou nativo
    descricoes: dict[str, str]
    le: dict[str, tuple[str, ...]]
    grava: dict[str, tuple[str, ...]]
    passagens: list[Passagem]
    exogenas: dict[str, list[str]] = field(default_factory=dict)  # módulo -> lidas sem fornecedor
    lacos: list[list[str]] = field(default_factory=list)  # componentes com mais de um módulo

    @classmethod
    def de_contratos(cls, contratos: list[Contrato]) -> Fluxo:
        nomes = [c.modulo for c in contratos]
        escritores: dict[str, list[int]] = defaultdict(list)
        for i, c in enumerate(contratos):
            for v in c.grava:
                escritores[v].append(i)

        passagens: list[Passagem] = []
        exogenas: dict[str, list[str]] = {}
        for j, c in enumerate(contratos):
            for v in c.le:
                quem = [i for i in escritores.get(v, []) if i != j]
                if not quem:
                    if j not in escritores.get(v, []):
                        exogenas.setdefault(c.modulo, []).append(v)
                    continue
                antes = [i for i in quem if i < j]
                i, tipo = (max(antes), "adiante") if antes else (max(quem), "retorno")
                outros = tuple(nomes[k] for k in escritores[v] if k not in (i, j))
                passagens.append(Passagem(v, nomes[i], nomes[j], tipo, outros))

        fluxo = cls(
            modulos=nomes,
            tipos={c.modulo: c.tipo for c in contratos},
            descricoes={c.modulo: " ".join(c.descricao.split()) for c in contratos},
            le={c.modulo: c.le for c in contratos},
            grava={c.modulo: c.grava for c in contratos},
            passagens=passagens,
            exogenas=exogenas,
        )
        fluxo.lacos = fluxo._componentes()
        return fluxo

    @classmethod
    def de_config(cls, arquivo_config: str | Path, raiz: str | Path = ".") -> Fluxo:
        """Lê a configuração de rodada e os contratos, sem instanciar os módulos."""
        raiz = Path(raiz)
        cfg = yaml.safe_load((raiz / arquivo_config).read_text(encoding="utf-8"))
        registro = Registro.carregar(raiz / "config")
        return cls.de_contratos(
            [Contrato.carregar(raiz / m["contrato"], registro) for m in cfg["modulos"]]
        )

    # --- consultas -----------------------------------------------------------
    def ligacoes(self) -> pd.DataFrame:
        """Uma linha por par de módulos ligados: de, para, tipo, nº de variáveis e quais."""
        if not self.passagens:
            return pd.DataFrame(columns=["de", "para", "tipo", "n", "variaveis"])
        df = pd.DataFrame([p.__dict__ for p in self.passagens])
        out = (
            df.groupby(["de", "para", "tipo"], sort=False)["variavel"]
            .agg(n="size", variaveis=lambda s: tuple(sorted(s)))
            .reset_index()
        )
        ordem = {m: k for k, m in enumerate(self.modulos)}
        return out.sort_values(["de", "para"], key=lambda s: s.map(ordem), ignore_index=True)

    def entradas(self, modulo: str) -> list[Passagem]:
        return [p for p in self.passagens if p.para == modulo]

    def saidas(self, modulo: str) -> list[Passagem]:
        return [p for p in self.passagens if p.de == modulo]

    def laco_de(self, modulo: str) -> int | None:
        for k, comp in enumerate(self.lacos):
            if modulo in comp:
                return k
        return None

    def matriz(self) -> pd.DataFrame:
        """Matriz de estrutura (linhas: quem grava; colunas: quem lê), em nº de variáveis.

        Com os módulos na ordem da rodada, acima da diagonal ficam as passagens adiante e
        abaixo dela as de retorno.
        """
        m = pd.DataFrame(0, index=self.modulos, columns=self.modulos, dtype=int)
        for p in self.passagens:
            m.loc[p.de, p.para] += 1
        return m

    # --- laços ---------------------------------------------------------------
    def _componentes(self) -> list[list[str]]:
        """Componentes fortemente conexos (Tarjan), só os com mais de um módulo."""
        viz: dict[str, set[str]] = {m: set() for m in self.modulos}
        for p in self.passagens:
            viz[p.de].add(p.para)
        indice: dict[str, int] = {}
        baixo: dict[str, int] = {}
        pilha: list[str] = []
        na_pilha: set[str] = set()
        comps: list[list[str]] = []
        contador = [0]

        def visitar(v: str) -> None:
            indice[v] = baixo[v] = contador[0]
            contador[0] += 1
            pilha.append(v)
            na_pilha.add(v)
            for w in sorted(viz[v], key=self.modulos.index):
                if w not in indice:
                    visitar(w)
                    baixo[v] = min(baixo[v], baixo[w])
                elif w in na_pilha:
                    baixo[v] = min(baixo[v], indice[w])
            if baixo[v] == indice[v]:
                comp = []
                while True:
                    w = pilha.pop()
                    na_pilha.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                if len(comp) > 1:
                    comps.append(sorted(comp, key=self.modulos.index))

        for m in self.modulos:
            if m not in indice:
                visitar(m)
        return sorted(comps, key=lambda c: self.modulos.index(c[0]))


def variacao_por_iteracao(historico: pd.DataFrame, ano: int, registro: Registro) -> pd.DataFrame:
    """Maior variação relativa das saídas de cada módulo em cada iteração de um ano.

    Compara o que o módulo gravou na iteração k com o que ele mesmo gravou na k-1, com o
    mesmo piso do integrador: |x_k - x_{k-1}| / max(|x_{k-1}|, piso). Devolve uma tabela
    com módulos nas linhas e iterações nas colunas (a primeira iteração fica vazia).
    """
    h = historico[(historico["ano"] == ano) & (historico["iteracao"] > 0)]
    if h.empty:
        return pd.DataFrame()
    h = h.sort_values("iteracao")
    chave = ["modulo", "variavel", "regiao", "setor"]
    anterior = h.groupby(chave)["valor"].shift(1)
    piso = (
        h["variavel"]
        .map(
            {
                n: registro.variaveis[n].piso
                for n in h["variavel"].unique()
                if n in registro.variaveis
            }
        )
        .fillna(1e-9)
    )
    rel = (h["valor"] - anterior).abs() / pd.concat([anterior.abs(), piso], axis=1).max(axis=1)
    tab = h.assign(variacao=rel).pivot_table(
        index="modulo", columns="iteracao", values="variacao", aggfunc="max", dropna=False
    )
    ordem = list(dict.fromkeys(h["modulo"]))
    return tab.reindex(ordem)
