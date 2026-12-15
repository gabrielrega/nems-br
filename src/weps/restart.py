"""Leitura do restart do WEPS (IEO2023).

O restart do WEPS é um HDFStore do pandas: cada variável é um DataFrame (regiões × anos,
ou anos × 1 coluna `val`), e variáveis com subtipo ficam em `<variavel>_subtype/<subtipo>`.
A tabela `_variablelisting` descreve cada variável (dimensões, unidade, módulo dono).

Isto é o que a validação por ponto fixo da trilha WEPS (W1) vai usar: ler os valores
convergidos publicados e colocá-los no formato do barramento.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from nucleo.registro import COLUNAS


class RestartWEPS:
    def __init__(self, caminho: str | Path):
        self.caminho = Path(caminho)
        self._store = pd.HDFStore(self.caminho, mode="r")
        self.listagem = self._store["/_variablelisting"]

    def fechar(self) -> None:
        self._store.close()

    def __enter__(self) -> RestartWEPS:
        return self

    def __exit__(self, *exc) -> None:
        self.fechar()

    def variaveis(self) -> list[str]:
        return sorted(
            k[1:] for k in self._store.keys() if not k.startswith("/_") and k.count("/") == 1
        )

    def subtipos(self, variavel: str) -> list[str]:
        prefixo = f"/{variavel}_subtype/"
        return sorted(k[len(prefixo) :] for k in self._store.keys() if k.startswith(prefixo))

    def ler(self, variavel: str, subtipo: str | None = None) -> pd.DataFrame:
        chave = f"/{variavel}_subtype/{subtipo}" if subtipo else f"/{variavel}"
        return self._store[chave]

    def para_barramento(
        self, variavel: str, subtipo: str | None = None, prefixo: str = "weps_"
    ) -> pd.DataFrame:
        """Converte para (variavel, regiao, setor, ano, valor).

        Séries só no tempo (coluna `val`) vão para a região MUNDO; o subtipo, quando há,
        vira o setor.
        """
        df = self.ler(variavel, subtipo)
        setor = subtipo.lower() if subtipo else "total"
        if list(df.columns) == ["val"]:
            longo = pd.DataFrame(
                {"regiao": "MUNDO", "ano": df.index, "valor": df["val"].to_numpy()}
            )
        else:
            longo = (
                df.rename_axis(index="regiao", columns="ano").stack().rename("valor").reset_index()
            )
        longo["ano"] = longo["ano"].astype(int)
        longo["variavel"] = prefixo + variavel
        longo["setor"] = setor
        return longo[COLUNAS]
