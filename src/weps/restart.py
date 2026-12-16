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

from . import REGIOES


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


# --- Barramento da W1: macro (GLAM com PIB exógeno), preços e consumo dos edifícios --------
# Convenção do WEPS: `q` + combustível + setor para consumo (trilhões de Btu), `qh` para o
# histórico, `p` e `a` para preço e adicional (dólares de 2015 por milhão de Btu); o preço ao
# consumidor é p + a (residential.py:118, commercial.py:115).

# Setores dos edifícios e combustíveis com preço (os demais, biomassa e solar, não têm)
SETORES_EDIFICIOS = ["rs", "cm"]


def _longo(df: pd.DataFrame, variavel: str, setor: str, anos: list[int]) -> pd.DataFrame:
    x = df.reindex(index=REGIOES)[anos].astype(float)
    x = x.stack().rename("valor").reset_index()
    x.columns = ["regiao", "ano", "valor"]
    x["variavel"], x["setor"] = variavel, setor
    return x[COLUNAS]


def chaves(caminho: Path) -> list[str]:
    with pd.HDFStore(caminho, "r") as h:
        return [k[1:] for k in h.keys()]


def ler_barramento(caminho: Path, anos: list[int]) -> pd.DataFrame:
    """Macro (o GLAM com PIB exógeno), preços e consumo dos edifícios, no formato longo."""
    partes = []
    ks = set(chaves(caminho))
    with pd.HDFStore(caminho, "r") as h:
        partes.append(_longo(h["gdp_ppp"], "weps_pib_ppp", "total", anos))
        partes.append(_longo(h["pop"], "weps_populacao", "total", anos))
        partes.append(_longo(h["disinc_ppp"], "weps_renda_disponivel_ppp", "total", anos))
        for r in REGIOES:
            go = h[f"macgo_ppp/{r}"].loc[anos]
            for setor in go.columns:
                x = go[setor].astype(float).rename("valor").reset_index()
                x.columns = ["ano", "valor"]
                x["variavel"], x["regiao"] = "weps_producao_bruta_ppp", r
                x["setor"] = str(setor).lower()
                partes.append(x[COLUNAS])
        for sec in SETORES_EDIFICIOS:
            for k in sorted(ks):
                if k.startswith("q") and len(k) == 5 and k.endswith(sec):  # qhtrs é calor
                    partes.append(_longo(h[k], "weps_consumo", f"{k[1:3]}_{sec}", anos))
                if k.startswith("p") and len(k) == 5 and k.endswith(sec) and f"a{k[1:]}" in ks:
                    preco = h[k] + h[f"a{k[1:]}"]
                    partes.append(_longo(preco, "weps_preco", f"{k[1:3]}_{sec}", anos))
    out = pd.concat(partes, ignore_index=True)
    out["ano"] = out["ano"].astype(int)
    return out


def historico_edificios(caminho: Path, sec: str, ano: int) -> dict[str, dict[str, float]]:
    """Consumo histórico (qh) do ano base por combustível e região, como o original lê
    (residential.py:36, commercial.py:34)."""
    out: dict[str, dict[str, float]] = {}
    with pd.HDFStore(caminho, "r") as h:
        for k in h.keys():
            k = k[1:]
            if k.startswith("qh") and len(k) == 6 and k.endswith(sec):
                out[k[2:4]] = {r: float(h[k].loc[r, ano]) for r in REGIOES}
        if sec == "cm" and "mg" in out:
            # commercial.py:49 (adjust_hist_qty_mg_commercial): onde o histórico de gasolina
            # comercial é zero, usa a participação comercial de uma região parecida
            tot = h["qhmgcm"] + h["qhmgin"] + h["qhmgtr"]
            shr = (h["qhmgcm"] / tot).fillna(0)
            for ref, regs in {
                "CSA": ["BRZ"],
                "OAS": ["JPN", "SKO", "CHI", "IND"],
                "USA": ["EUR"],
                "URA": ["RUS"],
            }.items():
                for r in regs:
                    if out["mg"][r] == 0:
                        out["mg"][r] = float(tot.loc[r, ano] * shr.loc[ref, ano])
    return out
