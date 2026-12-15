"""Módulo espelho: devolve uma trajetória de referência no lugar de um módulo real.

É assim que o sistema roda do começo ao fim antes de cada módulo existir. A fonte
é um arquivo Parquet ou CSV no formato do barramento (variavel, regiao, setor, ano, valor).
O caminho da fonte pode usar campos das entradas da rodada, como {cenario_brent}.
"""

from __future__ import annotations

import pandas as pd

from .contratos import ErroContrato
from .modulo import Modulo, VisaoEstado
from .registro import COLUNAS


class Espelho(Modulo):
    def preparar(self, anos: list[int]) -> None:
        try:
            rel = self.contrato.fonte.format(**self.entradas)
        except KeyError as e:
            raise ErroContrato(
                f"espelho '{self.nome}': a fonte usa {e}, que não foi dado nas entradas da rodada"
            ) from None
        caminho = self.raiz / rel
        if not caminho.exists():
            raise ErroContrato(f"espelho '{self.nome}': fonte não encontrada: {caminho}")
        if caminho.suffix == ".parquet":
            dados = pd.read_parquet(caminho)
        else:
            dados = pd.read_csv(caminho)
        faltam = [c for c in COLUNAS if c not in dados.columns]
        if faltam:
            raise ErroContrato(f"espelho '{self.nome}': a fonte não tem as colunas {faltam}")
        dados = dados[dados["variavel"].isin(self.contrato.grava)]
        # Setores que outro módulo passou a calcular (parâmetro `excluir_setores` do contrato).
        for variavel, setores in (self.p.get("excluir_setores") or {}).items():
            dados = dados[~((dados["variavel"] == variavel) & dados["setor"].isin(setores))]
        anos_sem_dado = sorted(set(anos) - set(dados["ano"].astype(int)))
        if anos_sem_dado:
            raise ErroContrato(f"espelho '{self.nome}': a fonte não cobre os anos {anos_sem_dado}")
        self.fonte_resolvida = caminho
        self._dados = dados[COLUNAS].copy()

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        return self._dados[self._dados["ano"].astype(int) == ano].copy()
