"""Liga o módulo de transportes à demanda mundial do WHAM (W3, opcional).

Sem hipótese nova, a demanda de transportes do resto do mundo é a pronta do IEO2023, e nada daqui
roda. Com uma hipótese (a entrada `eletricos_mundo`), o módulo roda duas vezes com os mesmos preços
e a mesma macro, com e sem ela, e só a diferença entra na demanda do WHAM. O Brasil fica fora,
porque vem do NEMS-BR.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import REGIOES
from .transportes import ANOS, COMBUSTIVEIS, HISTORICO, INICIO, TOMADA, Transportes
from .transportes_dados import carregar

CENARIOS = "dados/parametros/eletricos_mundo.yaml"
# combustível do módulo: produto do WHAM e trilhões de Btu por milhão de b/d (gás: por Bcf/d), a
# conversão do próprio WHAM
PRODUTO = {
    "mg": ("gasoline", 1906.03),
    "ds": ("distillate", 2106.05),
    "lg": ("lpg_rf", 1241.0),
    "rs": ("resid", 2294.755),
    "ng": ("natgas", 378.505),
}

SETORES = {
    "mg": "mundo_gasolina",
    "ds": "mundo_diesel",
    "ng": "mundo_gas",
    "el": "mundo_eletricidade",
}


def metas(caminho: Path, cenario: str) -> np.ndarray:
    """Parcela dos carros de tomada nas vendas de particulares, por ano e região: reta no logito
    entre os anos informados e NaN fora deles."""
    tab = yaml.safe_load(caminho.read_text("utf-8"))
    if cenario not in tab["cenarios"]:
        raise ValueError(
            f"eletricos_mundo deve ser eia ou um de {list(tab['cenarios'])}: {cenario}"
        )
    out = np.full((ANOS, len(REGIOES)), np.nan)
    pontos = {r: dict(v) for r, v in tab["observado"].items()}
    for r, v in tab["cenarios"][cenario]["parcelas"].items():
        pontos[r] = pontos.get(r, {}) | v
    for r, v in pontos.items():
        anos = sorted(v)
        logito = [np.log(v[a] / (1 - v[a])) for a in anos]
        for a in range(anos[0], anos[-1] + 1):
            x = np.interp(a, anos, logito)
            out[a - INICIO, REGIOES.index(r)] = 1 / (1 + np.exp(-x))
    return out


class TransporteMundo:
    def __init__(self, raiz: Path, cenario: str):
        par, self.casos = carregar(raiz)
        self.condutores = self.casos["R"].copia()
        self.base = Transportes(par, self.condutores)
        self.com = Transportes(par, self.condutores, segue=self.base)
        self.metas = metas(raiz / CENARIOS, cenario)
        self.feitos: dict[int, tuple] = {}

    def diferenca(self, ano: int, caso: str, peso: float) -> np.ndarray:
        """Consumo com a hipótese menos sem ela: região × combustível, trilhões de Btu."""
        if ano > HISTORICO + 1 and ano - 1 not in self.feitos:
            raise ValueError(f"transporte mundial: falta o ano {ano - 1}")
        chave = (caso, peso)
        feito = self.feitos.get(ano)
        if feito is None or feito[0] != chave:
            self.condutores.interpolar(ano, self.casos["R"], self.casos[caso], peso)
            base = self.base.resolver(ano).sum(1)
            self._deslocar(ano - INICIO)
            d = self.com.resolver(ano).sum(1) - base
            d[REGIOES.index("BRZ")] = 0.0
            self.feitos[ano] = (chave, d)
        return self.feitos[ano][1]

    def _deslocar(self, i: int) -> None:
        """Distância entre a meta e a EIA, no logito; depois da última meta, fica constante."""
        meta = self.metas[i]
        eia = self.base.parte_venda_tec[i, :, 0][:, TOMADA].sum(-1)
        with np.errstate(all="ignore"):
            novo = np.log(meta / (1 - meta)) - np.log(eia / (1 - eia))
        self.com.salto[i] = np.where(np.isfinite(meta), novo, self.com.salto[i - 1])

    def ajustar(self, demanda: pd.DataFrame, ano: int, caso: str, peso: float) -> pd.DataFrame:
        d = self.diferenca(ano, caso, peso)
        muda = {
            (r, produto): d[i, COMBUSTIVEIS.index(f)] / fator
            for f, (produto, fator) in PRODUTO.items()
            for i, r in enumerate(REGIOES)
        }
        out = demanda.copy()
        no_ano = out.ano == ano
        pares = zip(out.ieo[no_ano], out.produto[no_ano], strict=True)
        soma = np.array([muda.get(k, 0.0) for k in pares])
        out.loc[no_ano, "valor"] = np.maximum(out.valor[no_ano] + soma, 0.0)
        return out

    def resumo(self, ano: int) -> list[tuple]:
        """(variável, região, valor, setor) para o barramento."""
        i, d = ano - INICIO, self.feitos[ano][1]
        out = []
        for k, r in enumerate(REGIOES):
            if r == "BRZ":
                continue
            for nome, m in (("mundo_eia", self.base), ("mundo_cenario", self.com)):
                v = m.venda_tec[i, k, 0]
                out.append(("weps_vendas_eletricos", r, 100 * v[TOMADA].sum() / v.sum(), nome))
            for f, nome in SETORES.items():
                out.append(("weps_transporte_diferenca", r, d[k, COMBUSTIVEIS.index(f)], nome))
        return out
