"""Demanda dos edifícios do WEPS: módulos residencial e comercial (IEO2023).

Porte de models/residential/residential.py e models/commercial/commercial.py do pacote
público do WEPS do IEO2023. Os dois módulos têm a mesma equação dinâmica (EDF-1 a EDF-5 em
docs/rastreabilidade/weps_edificios.md):

    Q[r,f,t] = Q[r,f,T] · A[r,f,t] · P[r,f,t] · E[r,f,t] · M[r,f,t]

- T é o último ano histórico (2021); Q[r,f,T] vem do histórico do restart (qh).
- A (renda ou atividade): ln A_t = α · ln(X_t / X_T) + λ_A · ln A_{t−1}, com X = renda
  disponível per capita (residencial) ou produção bruta dos serviços (comercial)
  (residential.py:188, commercial.py:185).
- P (preço): ln P_t = β · ln(p_t / p_T) + λ_P · ln P_{t−1}, com p = p + a do restart
  (residential.py:155 e 118, commercial.py:152 e 115).
- E (tendência): interpolação linear entre 1 em T e (1 + g)^(2050−T) em 2050
  (residential.py:137, commercial.py:134).
- M: multiplicadores de ajuste da EIA (residential.py:271, commercial.py:268).
- Biomassa e solar, sem preço: crescem a −0,5% e +0,8% ao ano
  (residential.py:227, commercial.py:224).
- Valores abaixo de 0,0001 viram zero (residential.py:472, commercial.py:470).

O caso de preço alto do petróleo (calculate_differences) não entra na W1: só o caso de
referência.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

CRESCIMENTO_SEM_PRECO = {"bm": -0.005, "sl": 0.008}  # residential.py:227, commercial.py:224
MINIMO = 0.0001  # residential.py:472, commercial.py:470


class EdificiosWEPS(Modulo):
    """Parâmetro `setor`: 'rs' (residencial) ou 'cm' (comercial)."""

    def preparar(self, anos: list[int]) -> None:
        cal = yaml.safe_load((self.raiz / self.p["parametros"]).read_text("utf-8"))
        self.sec = self.p["setor"]
        self.T = int(cal["ultimo_ano_historico"])
        self.ultimo = int(cal["ultimo_ano"])
        self.cal = cal["setores"][self.sec]

    def _atividade(self, estado: VisaoEstado, r: str, ano: int) -> float:
        if self.sec == "rs":
            x = estado.valor("weps_renda_disponivel_ppp", r, ano=ano) / estado.valor(
                "weps_populacao", r, ano=ano
            )
        else:
            x = estado.valor("weps_producao_bruta_ppp", r, "services", ano=ano)
        return x / self.cal["atividade_ano_base"][r]

    def _indice(self, serie: list[float], elasticidade: float, defasagem: float) -> float:
        """Recursão ln I_t = e · ln x_t + λ · ln I_{t−1}, com I_T = 1, até o último ano."""
        idx = 1.0
        for x in serie:
            idx = math.exp(elasticidade * math.log(x) + defasagem * math.log(idx))
        return idx

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        anos = list(range(self.T + 1, ano + 1))
        linhas = []
        coef = self.cal["coeficientes"]
        base = self.cal["consumo_ano_base"]
        for f, por_regiao in base.items():
            for r, q0 in por_regiao.items():
                if f not in coef:  # biomassa e solar
                    q = q0 * (1 + CRESCIMENTO_SEM_PRECO[f]) ** (ano - self.T)
                else:
                    c = coef[f][r]
                    ativ = [self._atividade(estado, r, a) for a in anos]
                    p0 = self.cal["preco_ano_base"][f][r]
                    if p0 == 0:  # residential.py:123: preço de calor zero nos EUA vira 1
                        precos = [1.0] * len(anos)
                    else:
                        precos = [
                            estado.valor("weps_preco", r, f"{f}_{self.sec}", ano=a) / p0
                            for a in anos
                        ]
                    i_a = self._indice(ativ, c["elasticidade_atividade"], c["defasagem_atividade"])
                    i_p = self._indice(precos, c["elasticidade_preco"], c["defasagem_preco"])
                    z = (1 + c["tendencia"]) ** (self.ultimo - self.T)
                    i_e = 1 + (ano - self.T) / (self.ultimo - self.T) * (z - 1)
                    m = c["multiplicador"][ano - self.T - 1]
                    q = q0 * i_a * i_p * i_e * m
                if q < MINIMO:
                    q = 0.0
                linhas.append(self.linha("weps_consumo", r, q, f"{f}_{self.sec}"))
        return pd.DataFrame(linhas)
