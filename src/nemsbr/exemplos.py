"""Módulos de EXEMPLO da fase 0. Não são parte do NEMS-BR.

Servem só para exercitar o núcleo (integrador, relaxação, convergência e interface)
enquanto o IEM-BR não existe. As fórmulas e os parâmetros são fictícios.
Saem do repositório quando o IEM-BR entrar (fase 1).

O par forma um laço de ponto fixo: o preço depende da demanda, e a demanda do preço.
"""

from __future__ import annotations

import pandas as pd

from nucleo import Modulo, VisaoEstado


class PrecoDerivadoExemplo(Modulo):
    """preço = brent * fator + margem_ref * (demanda / demanda_ref) ** beta"""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        p = self.p
        brent = estado.valor("brent", "MUNDO")
        demanda = estado.valor("demo_demanda_derivado", "BR", "demo", padrao=p["demanda_ref"])
        preco = brent * p["fator"] + p["margem_ref"] * (demanda / p["demanda_ref"]) ** p["beta"]
        return pd.DataFrame([self.linha("demo_preco_derivado", "BR", preco, "demo")])


class DemandaDerivadoExemplo(Modulo):
    """demanda = demanda_ref * (1 + crescimento) ** (ano - ano_ref)
    * (preco / preco_ref) ** elasticidade"""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        p = self.p
        preco = estado.valor("demo_preco_derivado", "BR", "demo")
        tendencia = (1 + p["crescimento"]) ** (ano - p["ano_ref"])
        demanda = p["demanda_ref"] * tendencia * (preco / p["preco_ref"]) ** p["elasticidade"]
        return pd.DataFrame([self.linha("demo_demanda_derivado", "BR", demanda, "demo")])
