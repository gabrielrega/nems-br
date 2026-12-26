"""Módulo macro (MAM-BR): PIB, população e atividade dos setores (MAC-1 a MAC-8).

O PIB vem da demografia e da tendência da produtividade. O petróleo o desloca quando a rodada sai da
referência (volta.py; entrada `volta_ao_pib`). Os setores somam o
PIB, e os quatro de energia (petróleo e gás, refino, eletricidade) vêm da rodada; o que eles deixam
é repartido entre os demais por um fator comum.
Equações em docs/rastreabilidade/mam.md; escolhas em docs/estimacao/macro.md.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nemsbr.demanda import edificios
from nemsbr.demanda.segmentos import INDICES
from nucleo.modulo import Modulo, VisaoEstado

from .crescimento import soma_amortecida
from .volta import OPCOES, Volta

CENARIOS = ("tendencia", "alto", "baixo")


class Macro(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        dem = yaml.safe_load((self.raiz / self.p["calibracao_demandas"]).read_text("utf-8"))
        self.base = int(self.cal["ano_base"])
        self.cenario = str(self.entradas.get("cenario_pib") or "tendencia")
        if self.cenario not in CENARIOS:
            raise ValueError(f"cenario_pib deve ser um de {CENARIOS}: {self.cenario}")
        self.delta = float(self.entradas.get("pib_delta", 0) or 0) / 100
        self.oferta = dem["energetico"]
        volta = str(self.entradas.get("volta_ao_pib") or "ligada")
        if volta not in OPCOES:
            raise ValueError(f"volta_ao_pib deve ser um de {OPCOES}: {volta}")
        self.volta = Volta(
            yaml.safe_load((self.raiz / self.p["calibracao_volta"]).read_text("utf-8")),
            self.cal["pesos"]["va_petroleo_gas"],
            self.oferta["producao_petroleo_ano_base"],
            volta == "ligada",
        )
        self.estoques = edificios.Projecao(dem["edificios"], self.base)

    def _pib(self, estado: VisaoEstado, ano: int) -> float:
        """MAC-2 e MAC-3: PIB do cenário, ano base = 1."""
        if self.cenario == "alto":
            pib = estado.valor("pib_referencia", "BR")
        else:
            g = self.cal["produtividade"][self.cenario]
            pib = self.cal["idade_ativa_indice"][ano] * math.exp(g * (ano - self.base))
        return pib * (1 + self.delta) ** (ano - self.base)

    @staticmethod
    def _recente(estado: VisaoEstado, variavel: str, setor: str, base: float) -> float:
        """Valor do ano; na primeira passada, o do ano anterior; antes disso, o do ano base."""
        for a in (estado.ano, estado.ano - 1):
            if estado.tem(variavel, "BR", setor, ano=a):
                return estado.valor(variavel, "BR", setor, ano=a)
        return base

    def _energia(self, estado: VisaoEstado) -> dict[str, float]:
        """MAC-5: volume dos setores de energia, da própria rodada (ano base = 1)."""
        o = self.oferta
        carga = sum(
            self._recente(estado, "refino_carga", r, o["carga_refino_por_refinaria"][r])
            for r in o["refinarias"]
        )
        pet = o["producao_petroleo_ano_base"]
        return {
            "va_petroleo_gas": self._recente(estado, "producao_petroleo", "total", pet) / pet,
            "va_refino": carga / o["carga_refino_ano_base"],
            "va_eletricidade": self._recente(estado, "eletricidade_indice_carga", "total", 1.0),
        }

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        c, t = self.cal, ano - self.base
        pib = self._pib(estado, ano)
        volta = self.volta.rodar(estado, ano, pib)
        pib = pib * (1 + volta["preco"]) + volta["volume"]  # MAC-7 e MAC-8
        pop = c["populacao_indice"][ano]
        hab = c["habitantes_por_domicilio"][ano]
        amort = soma_amortecida(t, c["amortecimento"]) if t > 0 else 0.0

        w = c["pesos"]
        va = self._energia(estado)
        livres = {s: pib * math.exp(r * amort) for s, r in c["tendencia_setores"].items()}  # MAC-4
        resto = pib - sum(w[s] * v for s, v in va.items())
        k = resto / sum(w[s] * v for s, v in livres.items())  # MAC-6: a soma dos setores é o PIB
        if k <= 0:
            raise ValueError(f"{self.nome}: os setores de energia passam do PIB em {ano}")
        va |= {s: k * v for s, v in livres.items()}

        def media(*partes: str) -> float:
            return sum(w[s] * va[s] for s in partes) / sum(w[s] for s in partes)

        ind = {
            "pib": pib,
            "pib_per_capita": pib / pop,
            "domicilios": pop * c["habitantes_por_domicilio"][self.base] / hab,
            "populacao": pop,
            "agropecuaria": va["va_agropecuaria"],
            "servicos": va["va_servicos"],
            "transformacao": media("va_refino", "va_transformacao_demais"),
            "extrativa": media("va_petroleo_gas", "va_mineracao"),
        }
        for s in INDICES:
            ind[s] = k * pib * math.exp(c["tendencia_segmentos"][s] * amort)
        ind["ind_outros"] = pib  # DEM-14: o segmento reúne o que o BEN não classifica
        ind |= self.estoques.rodar(ano, ind["domicilios"], ind["pib_per_capita"], ind["servicos"])

        linhas = [
            self.linha("pib_indice", "BR", pib),
            self.linha("habitantes_por_domicilio", "BR", hab),
        ]
        linhas += [self.linha("pib_energia", "BR", x, f"volta_{s}") for s, x in volta.items()]
        linhas += [self.linha("atividade_indice", "BR", v, s) for s, v in ind.items()]
        linhas += [self.linha("participacao_pib", "BR", w[s] * v / pib, s) for s, v in va.items()]
        br = c["populacao_ano_base"] * pop
        linhas.append(self.linha("populacao", "BR", br))
        for r, serie in c["populacao_regional"].items():
            linhas.append(self.linha("populacao", r, br * serie[ano]))
        return pd.DataFrame(linhas)
