"""O Brasil do NEMS-BR dentro do WHAM (WHM-17).

A produção de petróleo e gás do Brasil sai do HSM-BR, com o mesmo Brent que o WHAM recebe. O papel é
o que o AEO tem para os Estados Unidos no modelo da EIA: a trajetória nacional entra dada, e o WHAM
resolve o resto do mundo em volta dela.
"""

from __future__ import annotations

import pandas as pd

from nemsbr.hsm import calibracao as ce
from nemsbr.hsm.reservas import DESTINO, ProducaoReservas
from nucleo.modulo import Modulo, VisaoEstado


class BrentParaBrasil(Modulo):
    """Do Brent do WHAM (US$ de 2015) ao do NEMS-BR (US$ de 2025), pelo índice de preços ao
    consumidor dos EUA, o mesmo que a calibração do HSM-BR usa."""

    def preparar(self, anos: list[int]) -> None:
        ipc = pd.read_parquet(self.raiz / "dados/base/eua/cpi_anual.parquet")
        ipc = ipc.set_index("ano").valor
        self.conversao = float(ipc[2025] / ipc[2015])
        self.fator = float(self.entradas.get("fator_brent") or 1.0)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        caso = estado.valor("weps_brent", "MUNDO") * (self.fator if ano > 2022 else 1.0)
        return pd.DataFrame([self.linha("brent", "MUNDO", caso * self.conversao)])


class ProducaoBrasil(ProducaoReservas):
    """O HSM-BR da fase 5, que começa no ano-base dele (2025). Antes disso, grava o observado (ANP e
    EIA), que o WHAM não usa: até 2024 a produção de petróleo segue o STEO."""

    def preparar(self, anos: list[int]) -> None:
        super().preparar([a for a in anos if a >= 2025])
        base = self.raiz / "dados/base"
        ep = pd.read_parquet(base / "anp/ep_nacional_mensal.parquet")
        passado = [a for a in anos if a < self.base]
        self.prod = ce.realizado(ep, passado)
        self.destino = ce.destino_realizado(ep, passado)
        res = pd.read_parquet(base / "anp/reservas_petroleo.parquet")
        self.res_3p = res[res.medida == "3P"].set_index("ano").milhoes_barris
        ipc = pd.read_parquet(base / "eua/cpi_anual.parquet").set_index("ano").valor
        brent = pd.read_parquet(base / "eia/brent_historico.parquet").set_index("ano").valor
        self.brent_real = brent * ipc[self.base] / ipc

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        if ano >= self.base:
            return super().rodar(estado, ano)
        oleo, gas = float(self.prod.petroleo[ano]), float(self.prod.gas[ano])
        n = int(self.cal["anos_preco"])
        return pd.DataFrame(
            [
                self.linha(
                    "ep_preco_esperado", "MUNDO", self.brent_real.loc[ano - n + 1 : ano].mean()
                ),
                self.linha("producao_petroleo_classe", "BR", oleo),
                self.linha("producao_gas_liquida", "BR", gas),
                *[self.linha(DESTINO, "BR", v, k) for k, v in self.destino.loc[ano].items()],
                self.linha("producao_petroleo", "BR", oleo),
                self.linha("reservas_petroleo", "BR", float(self.res_3p[ano])),
            ]
        )
