"""NGMM-BR: balanço de gás natural (fase 3, etapa 3), um problema linear por ano.

    min  c_n·q_n + c_b·q_b + c_g·q_g + c_d·q_d
    s.a. q_n ≤ L·(1 − u)           (GAS-1 oferta nacional ao mercado)
         q_b ≤ B, q_g ≤ G          (GAS-2 gasoduto e regaseificação)
         q_n + q_b + q_g + q_d = D (GAS-3 balanço; q_d é demanda não atendida)

L é a produção líquida do E&P, u a fração absorvida nas UPGNs ou indisponível, D a demanda
(ano base × índice do PDE). Os custos só ordenam as fontes. O gás absorvido nas UPGNs
(GAS-4) vai ao refino, que escala o GLP das plantas de gás. Na fase 5, o gás dos projetos novos
soma-se à oferta nacional (GAS-5). Notas em
docs/rastreabilidade/ngmm.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..otimizacao import resolver_highs

PROJETOS = ("raia", "seap")


def resolver_gas(
    oferta_nacional: float,
    limite_gasoduto: float,
    limite_gnl: float,
    demanda: float,
    custos: dict[str, float],
) -> dict[str, float]:
    import pyomo.environ as pyo

    m = pyo.ConcreteModel()
    fontes = ["nacional", "gasoduto", "gnl", "deficit"]
    lim = {
        "nacional": oferta_nacional,
        "gasoduto": limite_gasoduto,
        "gnl": limite_gnl,
        "deficit": None,
    }
    m.q = pyo.Var(fontes, within=pyo.NonNegativeReals, bounds=lambda m, f: (0.0, lim[f]))
    m.balanco = pyo.Constraint(expr=sum(m.q[f] for f in fontes) == demanda)
    m.custo = pyo.Objective(expr=sum(custos[f] * m.q[f] for f in fontes))
    valores, _ = resolver_highs(m)
    return {f: valores.get(m.q[f].name, 0.0) for f in fontes}


class BalancoGas(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        liquida = estado.valor("producao_gas_liquida", "BR", "total")
        u = estado.valor("gas_fracao_upgn", "BR")
        oferta_nac = liquida * (1 - u)
        if "gas_projetos" in self.contrato.le:  # GAS-5: já tratado, não passa pelas UPGNs
            oferta_nac += sum(estado.valor("gas_projetos", "BR", p) for p in PROJETOS)
        demanda = self.cal["demanda_mercado"] * estado.valor("gas_indice_demanda", "BR")
        q = resolver_gas(
            oferta_nac,
            estado.valor("gas_limite_importacao", "BR", "gasoduto"),
            estado.valor("gas_limite_importacao", "BR", "gnl"),
            demanda,
            self.cal["custo_relativo"],
        )
        linhas = [self.linha("gas_oferta", "BR", v, f) for f, v in q.items()]
        linhas += [
            self.linha("gas_oferta", "BR", oferta_nac - q["nacional"], "nao_aproveitado"),
            self.linha("gas_oferta", "BR", q["nacional"] + q["gasoduto"] + q["gnl"], "total"),
            self.linha("gas_demanda", "BR", demanda),
            self.linha("gas_upgn", "BR", liquida * u),
        ]
        return pd.DataFrame(linhas)
