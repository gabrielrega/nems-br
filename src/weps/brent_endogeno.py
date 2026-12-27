"""Brent pela capacidade da Opep do Oriente Médio (WHM-21).

No WHAM, os cinco países (Arábia Saudita, Iraque, Emirados, Kuwait e Irã) fecham o balanço do
petróleo sem teto. Aqui, eles têm uma capacidade, que é hipótese de cenário. O cenário de Brent é um
piso: enquanto a produção pedida a eles cabe na capacidade, vale o cenário. Quando não cabe, o preço
sobe até caber, porque o Brent mais alto reduz a demanda do mundo e aumenta a oferta dos outros.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import brentq

from nucleo.espelho import Espelho
from nucleo.modulo import VisaoEstado

from .ligacao import WhamLigado, mudou, valores

OPEP = "sup_MID_OPEC"


FOLGA = 0.005  # milhões de b/d: diferença aceita entre a produção pedida e a capacidade


def achar_preco(chamada, capacidade: float, piso: float, maximo: float, perto: float | None = None):
    """Menor preço entre `piso` e `maximo` em que `chamada(preço)` cabe na capacidade. `perto`:
    solução anterior, por onde a busca começa. Devolve o preço e o excesso que sobrou."""

    def f(x: float) -> float:
        return chamada(float(np.exp(x))) - capacidade

    a, b = np.log(piso), np.log(max(maximo, piso))
    if perto is not None and piso < perto < maximo:
        # secante a partir da solução anterior; quase sempre basta um passo
        x0 = np.log(perto)
        f0 = f(x0)
        x = float(np.clip(x0 + 0.005 * np.sign(f0), a, b))
        for _ in range(4):
            if abs(f0) <= FOLGA:
                return float(np.exp(x0)), 0.0
            fx = f(x)
            if fx == f0:
                break
            x0, f0, x = x, fx, x - fx * (x - x0) / (fx - f0)
            if not a < x < b:
                break
    fa = f(a)
    if fa <= 0:
        return piso, 0.0
    fb = f(b)
    if fb > 0:
        return max(maximo, piso), fb
    return float(np.exp(brentq(f, a, b, xtol=1e-4))), 0.0


class BrentDoEquilibrio(Espelho):
    """Grava o cenário em `brent_cenario` e, em `brent`, o preço de equilíbrio que o WHAM achou na
    iteração anterior (na primeira, o do ano anterior, se passar do cenário)."""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        d = super().rodar(estado, ano)
        cenario = float(d.valor.iloc[0])
        antes = estado.valor("brent_equilibrio", "MUNDO", ano=ano - 1, padrao=cenario)
        preco = estado.valor("brent_equilibrio", "MUNDO", padrao=max(antes, cenario))
        return pd.DataFrame(
            [
                self.linha("brent", "MUNDO", preco),
                self.linha("brent_cenario", "MUNDO", cenario),
            ]
        )


class WhamBrent(WhamLigado):
    def preparar(self, anos: list[int]) -> None:
        super().preparar(anos)
        p = yaml.safe_load((self.raiz / self.p["capacidade_opep"]).read_text("utf-8"))
        nivel = self.entradas.get("capacidade_opep") or "constante"
        base = sum(p["capacidade"].values())
        self.capacidade_base = base if nivel == "constante" else float(nivel)
        self.crescimento = float(self.entradas.get("crescimento_capacidade_opep") or 0.0) / 100

    def capacidade(self, ano: int) -> float:
        return self.capacidade_base * (1 + self.crescimento) ** (ano - 2025)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        cenario = estado.valor("brent_cenario", "MUNDO")
        (brasil, refino), oferta = self._brasil(estado), self._oferta_brasil(estado)
        chave = np.array([cenario, *valores(brasil, refino), *oferta])
        antes = self.passadas[ano - 1]
        velho = self.usadas.get(ano)
        if mudou(chave, antes, velho, self.margens.tolerancia(ano, antes)):
            contas: dict[float, tuple] = {}

            def chamada(p: float) -> float:
                if p not in contas:
                    contas[p] = self._resolver(ano, p, brasil, refino, oferta, antes)
                return contas[p][0].resultado.memoria.petroleo.get(OPEP, 0.0)

            maximo = float(self.casos["HP"].brent[ano]) * self.conversao
            cap = self.capacidade(ano)
            preco, excesso = achar_preco(chamada, cap, cenario, maximo, velho[3] if velho else None)
            chamada(preco)
            passadas, e, ieo = contas[preco]
            self.passadas[ano] = passadas
            linhas = self._linhas_ligadas(ano, passadas, e, ieo)
            self.margens.registrar(ano, antes, linhas)
            linhas += [
                self.linha("brent_equilibrio", "MUNDO", preco),
                self.linha("opep_capacidade", "MUNDO", cap),
                self.linha("opep_excesso", "MUNDO", excesso),
            ]
            self.usadas[ano] = (chave, antes, linhas, preco)
        return pd.DataFrame(self.usadas[ano][2] + self._carvao(estado, ano))
