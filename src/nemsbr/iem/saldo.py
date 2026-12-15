"""Saldo externo de petróleo e derivados (IEM-18, adaptada).

No NEMS, as quantidades importadas e exportadas saem do problema linear do refino (LFMM).
Até o refino existir (fase 3), o NEMS-BR calcula o valor do comércio por identidade:
valor = volume × dias × preço, com o volume vindo do barramento (hoje, espelho do ano base)
e o preço vindo do IEM-BR.
"""

from __future__ import annotations

import calendar

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado


def valor_anual(volume_mil_bbl_dia: float, preco: float, ano: int) -> float:
    """US$ milhões por ano."""
    dias = 366 if calendar.isleap(ano) else 365
    return volume_mil_bbl_dia * 1000 * dias * preco / 1e6


class SaldoExterno(Modulo):
    def preparar(self, anos: list[int]) -> None:
        cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.fluxos_petroleo = list(cal["petroleo"])
        self.fluxos_derivados = list(cal["derivados"])

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        linhas, saldo = [], {"petroleo": 0.0, "derivados": 0.0}
        for fluxo in self.fluxos_petroleo + self.fluxos_derivados:
            grupo = "petroleo" if fluxo in self.fluxos_petroleo else "derivados"
            var_preco = "iem_preco_petroleo" if grupo == "petroleo" else "iem_preco_derivado"
            v = valor_anual(
                estado.valor("comercio_volume", "BR", fluxo),
                estado.valor(var_preco, "BR", fluxo),
                ano,
            )
            linhas.append(self.linha("comercio_valor", "BR", v, fluxo))
            saldo[grupo] += v if fluxo.endswith("_exportacao") else -v
        linhas += [
            self.linha("comercio_valor", "BR", saldo["petroleo"], "saldo_petroleo"),
            self.linha("comercio_valor", "BR", saldo["derivados"], "saldo_derivados"),
            self.linha(
                "comercio_valor", "BR", saldo["petroleo"] + saldo["derivados"], "saldo_total"
            ),
        ]
        return pd.DataFrame(linhas)
