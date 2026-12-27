"""Preços da energia ao consumidor (fase 4, etapa 3).

`PrecosEnergia` forma, a cada ano:

- PRE-1: preço do gás por origem (US$/MMBtu) = preço de 2025 × Brent / Brent de 2025. Os
  contratos de gás nacional, o da Bolívia e o GNL importado são indexados ao petróleo. O GNL
  leva também a entrada `gas_mundial`, o preço do gás no mundo em relação ao do petróleo.
- PRE-2: custo médio de suprimento = média dos preços por origem, ponderada pela oferta do
  NGMM-BR (as distribuidoras compram uma carteira, não o gás marginal). O gás da Bolívia e o GNL,
  com preço na fronteira, somam a tarifa de transporte, que o contrato do nacional já traz.
- PRE-3: preço ao consumidor por segmento (industrial, comercial, residencial, GNV) = preço de
  2025 + repasse · (custo médio de suprimento − o de 2025); o repasse inclui os tributos
  sobre o valor.
- PRE-4: GLP (P13) e óleo combustível: preço de 2025 + (paridade de importação do IEM-BR em
  reais − a de 2025).
- CO2-3: na fase 5, o preço de carbono soma-se ao do gás, do GLP e do óleo combustível.
- PRE-5: índice do custo do combustível das térmicas a gás, a óleo e a carvão importado
  (EMM-BR), em reais. O do carvão segue a entrada `carvao_mundial` e, nas rodadas ligadas ao
  WEPS, também o preço mundial da EIA.

Os preços ao consumidor vão em R$ de 2025 por GJ (`preco_energia`), para as demandas; o gás
também em US$/MMBtu (`gas_preco`). Equações em docs/rastreabilidade/precos.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

from .carbono import fatores

ORIGENS = ["nacional", "gasoduto", "gnl"]
SEGMENTOS_GAS = ["industrial", "comercial", "residencial", "gnv"]
GJ_POR_MMBTU = 1.055056
GRUPO_GAS = {
    "industrial": "industria",
    "gnv": "transportes",
}  # quem paga o carbono; o resto, prédios


def preco_mundial(entradas: dict, nome: str) -> float:
    """As hipóteses de preço mundial, com 2025 = 1. `gas_mundial`: gás em relação ao petróleo, no
    GNL importado e nas regiões do WHAM cujo gás segue o petróleo (WHM-25). `carvao_mundial`:
    carvão importado, em US$ constantes."""
    v = entradas.get(nome)
    x = 1.0 if v is None else float(v)
    if not x > 0:
        raise ValueError(f"{nome} precisa ser maior que zero: {v}")
    return x


def custo_da_carteira(gas: dict, preco: dict, oferta: dict) -> float:
    """PRE-2, em US$/MMBtu. `gas`: a calibração, de onde vem o transporte."""
    transporte = gas.get("transporte") or {}
    total = sum(oferta[o] for o in ORIGENS)
    return sum((preco[o] + transporte.get(o, 0.0)) * oferta[o] for o in ORIGENS) / total


class PrecosEnergia(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.gas_mundial = preco_mundial(self.entradas, "gas_mundial")
        self.carvao_mundial = preco_mundial(self.entradas, "carvao_mundial")
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.fatores = fatores(self)

    def _carbono(self, estado: VisaoEstado, grupo: str, combustivel: str) -> float:
        """CO2-3: acréscimo do preço de carbono, em R$/GJ."""
        if not self.fatores:
            return 0.0
        return estado.valor("carbono_custo", "BR", grupo) * self.fatores["gj"][combustivel]

    def _oferta(self, estado: VisaoEstado, origem: str) -> float:
        g = self.cal["gas"]
        for a in (estado.ano, estado.ano - 1):
            if estado.tem("gas_oferta", "BR", origem, ano=a):
                return estado.valor("gas_oferta", "BR", origem, ano=a)
        return g["oferta_ano_base"][origem]

    def _oferta_anterior(self, estado: VisaoEstado, origem: str) -> float:
        ano = estado.ano - 1
        if estado.tem("gas_oferta", "BR", origem, ano=ano):
            return estado.valor("gas_oferta", "BR", origem, ano=ano)
        return self.cal["gas"]["oferta_ano_base"][origem]

    def _carvao(self, estado: VisaoEstado) -> float:
        """Trajetória do preço mundial do carvão, 2025 = 1. Aqui, constante."""
        return 1.0

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        g, d = self.cal["gas"], self.cal["derivados"]
        brent = estado.valor("brent", "MUNDO")
        cambio = estado.valor("cambio", "BR")
        fator = brent / self.cal["brent_ano_base"]
        # PRE-1 e PRE-2
        preco_origem = {o: g["preco_origem_ano_base"][o] * fator for o in ORIGENS}
        preco_origem["gnl"] *= self.gas_mundial
        q = {o: self._oferta(estado, o) for o in ORIGENS}
        suprimento = (
            custo_da_carteira(g, preco_origem, q)
            if sum(q.values()) > 0
            else g["suprimento_ano_base"] * fator
        )
        # PRE-3: em US$/MMBtu; o repasse se aplica à variação em reais
        delta_brl = suprimento * cambio - g["suprimento_ano_base"] * self.cal["cambio_ano_base"]
        seg_brl = {
            s: g["segmento_ano_base"][s] * self.cal["cambio_ano_base"] + g["repasse"] * delta_brl
            for s in SEGMENTOS_GAS
        }
        for s in SEGMENTOS_GAS:
            seg_brl[s] += GJ_POR_MMBTU * self._carbono(estado, GRUPO_GAS.get(s, "predios"), "gas")
        linhas = [self.linha("gas_preco", "BR", preco_origem[o], o) for o in ORIGENS]
        linhas.append(self.linha("gas_preco", "BR", suprimento, "suprimento"))
        linhas += [self.linha("gas_preco", "BR", seg_brl[s] / cambio, s) for s in SEGMENTOS_GAS]
        precos_gj = {
            f"gas_{s}" if s != "gnv" else "gnv": v / GJ_POR_MMBTU for s, v in seg_brl.items()
        }
        # PRE-4: GLP e óleo combustível, R$/GJ
        for p, c in d.items():
            paridade = estado.valor("iem_preco_derivado", "BR", f"{p}_importacao") * cambio
            precos_gj[p] = (
                c["preco_ano_base"]
                + c["repasse"] * (paridade - c["paridade_ano_base"]) / c["gj_por_bbl"]
            )
        precos_gj["glp"] += self._carbono(estado, "predios", "glp")
        precos_gj["oleo_combustivel"] += self._carbono(estado, "industria", "oleo_combustivel")
        linhas += [self.linha("preco_energia", "BR", v, k) for k, v in precos_gj.items()]
        # PRE-5: índices do custo do combustível das térmicas
        # com as origens do ano anterior: com as do ano, a térmica na margem muda o preço que a põe
        # na margem, e a rodada fica alternando entre dois despachos
        q = {o: self._oferta_anterior(estado, o) for o in ORIGENS}
        termicas = custo_da_carteira(g, preco_origem, q)
        ind_gas = termicas * cambio / (g["suprimento_ano_base"] * self.cal["cambio_ano_base"])
        oc = estado.valor("iem_preco_derivado", "BR", "oleo_combustivel_importacao") * cambio
        ind_oleo = oc / d["oleo_combustivel"]["paridade_ano_base"]
        ind_carvao = self._carvao(estado) * cambio / self.cal["cambio_ano_base"]
        if ano > self.cal["ano_base"]:
            ind_carvao *= self.carvao_mundial
        linhas += [
            self.linha("eletricidade_indice_combustivel", "BR", ind_carvao, "carvao"),
            self.linha("eletricidade_indice_combustivel", "BR", ind_gas, "gas"),
            self.linha("eletricidade_indice_combustivel", "BR", ind_oleo, "oleo"),
        ]
        return pd.DataFrame(linhas)
