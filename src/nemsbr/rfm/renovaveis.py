"""RFM-BR: geração distribuída, custo e recurso das renováveis (fase 5).

No NEMS, o Renewable Fuels Module entrega ao EMM a oferta de cada renovável: quanto recurso existe
em cada região, com degraus de custo, e o custo que cai com o aprendizado. A geração distribuída sai
dos módulos de demanda, por difusão conforme o retorno. O RFM-BR junta as três coisas:

- RFM-1, geração distribuída: difusão de Bass com mercado que responde ao retorno (4MD da EPE).
      N(t) = N(t−1) + (p + q·N(t−1)/M(t)) · (M(t) − N(t−1))
      M(t) = MP · (1+g)^(t−2025) · exp(−s·T(t))
      T(t) = T_2025 · custo(t)/custo(2025) · tarifa(2025)/tarifa(t−1)
  T é o tempo de retorno, em anos. A tarifa é a residencial do modelo no ano anterior.
- RFM-2, degraus do recurso de eólica e solar: vão da calibração direto para a ECP.
- RFM-3, custo do investimento em relação ao da calibração da ECP, pelo cenário da entrada
  `custo_renovaveis`. É exógeno: o Brasil segue o preço mundial dos equipamentos.

O índice da capacidade solar do despacho soma a contratada do PDE à geração distribuída daqui.
Equações e notas em docs/rastreabilidade/rfm.md.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

GD = "geracao_distribuida"


def difundir(n: float, mercado: float, p: float, q: float) -> float:
    """RFM-1: capacidade no fim do ano. Quem já instalou não sai quando o mercado encolhe."""
    return n + (p + q * n / mercado) * max(mercado - n, 0.0)


def mercado(cal: dict, ano: int, retorno: float) -> float:
    """MW que o retorno do ano atrai no longo prazo."""
    cresce = (1 + cal["crescimento_mercado"]) ** (ano - cal["ano_base"])
    return cal["mercado_potencial"] * cresce * math.exp(-cal["sensibilidade_retorno"] * retorno)


def _ano(serie: dict, ano: int) -> float:
    return float(serie[min(ano, max(serie))])


class Renovaveis(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        cenario = str(self.entradas.get("custo_renovaveis") or "conservador")
        if cenario not in self.cal["custo"]:
            raise ValueError(
                f"custo_renovaveis deve ser um de {list(self.cal['custo'])}: {cenario}"
            )
        self.custo = self.cal["custo"][cenario]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        gd, sol = self.cal["geracao_distribuida"], self.cal["solar"]
        custo = {f: _ano(s, ano) for f, s in self.custo.items()}
        base = gd["ano_base"]
        n = gd["capacidade_ano_base"]
        razao = 1.0
        if estado.tem("eletricidade_tarifa", "BR", "residencial", ano=ano - 1):
            tarifa = estado.valor("eletricidade_tarifa", "BR", "residencial", ano=ano - 1)
            razao = gd["tarifa_ano_base"] / tarifa
        retorno = gd["retorno_ano_base"] * custo["solar"] * razao
        m = mercado(gd, ano, retorno)
        if ano > base:
            if estado.tem(GD, "BR", "capacidade", ano=ano - 1):
                n = estado.valor(GD, "BR", "capacidade", ano=ano - 1)
            n = difundir(n, m, gd["p"], gd["q"])
        central = _ano(sol["centralizada_contratada"], ano)
        linhas = [self.linha("renovaveis_custo", "BR", v, f) for f, v in custo.items()]
        linhas += [
            self.linha(GD, "BR", n, "capacidade"),
            self.linha(GD, "BR", n - gd["capacidade_ano_base"], "acrescimo"),
            self.linha(GD, "BR", m, "mercado"),
            self.linha("geracao_distribuida_retorno", "BR", retorno),
            self.linha(
                "eletricidade_indice_capacidade",
                "BR",
                (central + n) / sol["capacidade_ano_base"],
                "solar",
            ),
        ]
        return pd.DataFrame(linhas)
