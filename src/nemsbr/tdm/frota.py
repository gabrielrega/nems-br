"""Frota de veículos leves do TDM-BR: vendas, sucateamento e estoque por safra e combustível.

Análogo ao estoque de veículos leves do TDM da EIA (vendas por tecnologia, sobrevivência por
idade, estoque). Três peças:

- FRT-1, sobrevivência (inventário de emissões veiculares do MMA, forma de Gompertz):
      S(t) = 1 − exp(−exp(a + b·t)),  t = idade em anos.
  `a` é o do inventário; `b` é recalibrado para que o estoque reproduza a frota estimada pela
  Anfavea (Anuário 2026, tabela 1.11).
- FRT-2, estoque: N_t = Σ_v V_v · S(t − v), por categoria (automóveis, comerciais leves) e
  combustível (gasolina, etanol, flex, eletrificado, diesel).
- FRT-3, vendas de leves por habitante, com ajuste parcial em direção à posse desejada:
      ln v_t = a + λ·ln v_{t−1} + c·(k·exp(β·(Y_t − 1)) − ln p_{t−1}),
  v = vendas por habitante, Y = PIB per capita (2025 = 1), p = frota por habitante; o termo
  k·exp(β·(Y − 1)) é o log da posse desejada (Gompertz, Dargay e Gately), que satura. As vendas
  se repartem por categoria e combustível em participações dadas (a dos eletrificados é uma
  trajetória da rodada).

- FRT-4, parcelas do consumo Otto por tipo de veículo: o estoque pesado pela quilometragem anual
  por idade do inventário do MMA (carro novo roda mais). Dá a fração flex e a do etanol dedicado.

O que entra no Otto: gasolina, etanol, flex e uma fração `peso_eletrificado` dos eletrificados
(híbridos consomem combustível, elétricos não).
Equações em docs/rastreabilidade/tdm.md.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

CATEGORIAS = ["automoveis", "comerciais_leves"]
COMBUSTIVEIS = ["gasolina", "etanol", "flex", "eletrificado", "diesel"]


def sobrevivencia(t, a: float, b: float):
    """FRT-1: fração que continua em circulação na idade t (anos)."""
    return 1 - np.exp(-np.exp(a + b * np.asarray(t, dtype=float)))


def quilometragem(t):
    """Intensidade de uso de referência de automóveis e comerciais leves do ciclo Otto na idade
    t, em km/ano (Inventário Nacional de Emissões por Veículos, MMA, 2013, tabela 34; mantida na
    edição de 2025, tabela B.1). No ano da venda, metade do ano."""
    t = np.asarray(t, dtype=float)
    return np.where(t == 0, 10_000.0, np.maximum(20_000.0 - 600.0 * t, 2_000.0))


def estoque(
    vendas: pd.DataFrame, ano: int, curvas: dict[str, tuple[float, float]], uso: bool = False
) -> pd.Series:
    """FRT-2: estoque no fim de `ano` por combustível; com `uso`, pesado pela quilometragem da
    idade (veículos·km). `vendas`: ano, categoria, combustivel, unidades."""
    v = vendas[vendas.ano <= ano]
    s = np.zeros(len(v))
    for c, (a, b) in curvas.items():
        m = (v.categoria == c).to_numpy()
        s[m] = sobrevivencia(ano - v.ano.to_numpy()[m], a, b)
    if uso:
        s *= quilometragem(ano - v.ano.to_numpy())
    return (v.unidades * s).groupby(v.combustivel).sum().reindex(COMBUSTIVEIS, fill_value=0.0)


def otto_efetiva(n: pd.Series, peso_eletrificado: float) -> float:
    return float(n["gasolina"] + n["etanol"] + n["flex"] + peso_eletrificado * n["eletrificado"])


def parcelas_uso(
    vendas: pd.DataFrame, ano: int, curvas: dict[str, tuple[float, float]], peso_eletrificado: float
) -> tuple[float, float]:
    """FRT-4: parcelas dos flex e dos carros só a etanol no uso da frota Otto efetiva."""
    k = estoque(vendas, ano, curvas, uso=True)
    otto = otto_efetiva(k, peso_eletrificado)
    return float(k["flex"]) / otto, float(k["etanol"]) / otto


class ModeloFrota:
    """Lógica da frota (FRT-1 a FRT-3), fora do barramento: usada pelo módulo `Frota` e pela
    calibração (para achar a trajetória dos eletrificados)."""

    def __init__(self, cal: dict, vendas_historicas: pd.DataFrame, ultimo: int, e_alvo: float):
        self.cal = cal
        self.ultimo = ultimo
        self.hist = vendas_historicas[vendas_historicas.ano <= ultimo].copy()
        self.curvas = {c: tuple(v) for c, v in cal["sucateamento"].items()}
        self.e_alvo = e_alvo
        self.projetadas: dict[int, pd.DataFrame] = {}

    def participacoes(self, ano: int) -> dict[tuple[str, str], float]:
        """Participação de cada (categoria, combustível) nas vendas de leves: a do ano base da
        calibração, com a dos eletrificados indo em linha reta até o alvo."""
        c = self.cal
        ini, fim = int(c["ano_base"]), int(c["ano_alvo_eletrificados"])
        base = {tuple(k.split(":")): v for k, v in c["participacoes_base"].items()}
        e0 = sum(v for (_, comb), v in base.items() if comb == "eletrificado")
        w = min(max((ano - ini) / (fim - ini), 0.0), 1.0)
        e = e0 + w * (self.e_alvo - e0)
        return {
            k: v * e / e0 if k[1] == "eletrificado" else v * (1 - e) / (1 - e0)
            for k, v in base.items()
        }

    def vendas_ate(self, ano: int) -> pd.DataFrame:
        partes = [self.hist] + [v for a, v in self.projetadas.items() if a <= ano]
        return pd.concat(partes, ignore_index=True)

    def projetar_ano(
        self, ano: int, pib_indice: float, populacao: float, vendas_pc_ant: float, posse_ant: float
    ) -> None:
        """FRT-3: vendas do ano (população em milhões; v e p por habitante)."""
        c, g = self.cal, self.cal["vendas"]
        y = pib_indice * c["populacao_ano_base"] / populacao * c["pib_per_capita_relativo_2025"]
        alvo = g["k"] * math.exp(g["beta"] * (y - 1))
        lv = g["a"] + g["lambda"] * math.log(vendas_pc_ant) + g["c"] * (alvo - math.log(posse_ant))
        total = math.exp(lv) * populacao * 1e6
        self.projetadas[ano] = pd.DataFrame(
            [(ano, cat, comb, total * w) for (cat, comb), w in self.participacoes(ano).items()],
            columns=["ano", "categoria", "combustivel", "unidades"],
        )

    def estado(self, ano: int) -> tuple[pd.Series, pd.Series]:
        """Estoque e vendas do ano por combustível."""
        vend = self.vendas_ate(ano)
        v_ano = vend[vend.ano == ano].groupby("combustivel").unidades.sum()
        return estoque(vend, ano, self.curvas), v_ano.reindex(COMBUSTIVEIS, fill_value=0.0)


class Frota(Modulo):
    """Frota de veículos leves (FRT-1 a FRT-4), sobre `ModeloFrota`.

    Parâmetros: `calibracao` (YAML, bloco `frota`) e `vendas_historicas` (Parquet da Anfavea).
    Entradas: `vendas_leves` = `equacao` (padrão: vendas da Anfavea até o ano base da
    calibração, equação de posse depois) ou `realizadas` (vendas da Anfavea até o último ano
    com dado; para o teste retroativo condicional); `eletrificados_alvo`: participação dos
    eletrificados nas vendas de leves no ano alvo (padrão: a calibrada no PDE 2035).
    """

    def preparar(self, anos: list[int]) -> None:
        cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))["frota"]
        hist = pd.read_parquet(Path(self.raiz) / self.p["vendas_historicas"])
        modo = self.entradas.get("vendas_leves") or "equacao"
        if modo not in ("equacao", "realizadas"):
            raise ValueError(f"vendas_leves deve ser 'equacao' ou 'realizadas': {modo}")
        ultimo = int(cal["ano_base"]) if modo == "equacao" else int(hist.ano.max())
        alvo = self.entradas.get("eletrificados_alvo")
        e_alvo = float(alvo) if alvo not in (None, "") else float(cal["eletrificados_alvo"])
        self.modelo = ModeloFrota(cal, hist, ultimo, e_alvo)
        self.cal = cal

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        m, c = self.modelo, self.cal
        if ano > m.ultimo:
            if estado.tem("frota_leve", "BR", "total", ano=ano - 1):
                pop_ant = estado.valor("populacao", "BR", ano=ano - 1) * 1e6
                v_ant = estado.valor("vendas_leves", "BR", "total", ano=ano - 1) / pop_ant
                p_ant = estado.valor("frota_leve", "BR", "total", ano=ano - 1) / pop_ant
            else:  # primeiro ano da rodada: o ano base da calibração
                v_ant, p_ant = c["vendas_por_habitante_ano_base"], c["posse_ano_base"]
            m.projetar_ano(
                ano,
                estado.valor("pib_indice", "BR"),
                estado.valor("populacao", "BR"),
                v_ant,
                p_ant,
            )
        n, v_ano = m.estado(ano)
        otto = otto_efetiva(n, c["peso_eletrificado"])
        f, e = parcelas_uso(m.vendas_ate(ano), ano, m.curvas, c["peso_eletrificado"])
        linhas = [self.linha("frota_leve", "BR", float(n[k]), k) for k in COMBUSTIVEIS]
        linhas += [
            self.linha("frota_leve", "BR", float(n.sum()), "total"),
            self.linha("frota_leve", "BR", otto, "otto_efetiva"),
            self.linha("fracao_flex", "BR", f),
            self.linha("fracao_etanol_dedicado", "BR", e),
        ]
        linhas += [self.linha("vendas_leves", "BR", float(v_ano[k]), k) for k in COMBUSTIVEIS]
        linhas.append(self.linha("vendas_leves", "BR", float(v_ano.sum()), "total"))
        return pd.DataFrame(linhas)
