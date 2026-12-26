"""HSM-BR da fase 5: produção de petróleo e gás pelas reservas da ANP, sem o PDE (EP-5 a EP-10).

O petróleo passa por três trechos:

    até o último ano observado: a produção da ANP                                   (EP-5)
    até o fim da previsão das empresas: Q(t) = Q(t−1) · g(t)                        (EP-6)
    depois: Q(t) = θ · R(t−1), com θ = Q/R no último ano da previsão                (EP-7)
    R(t) = R(t−1) − Q(t) + D(t)                                                     (EP-8)
    D(t) = D₀ · (Pe(t) / P̄)^ε                                                       (EP-9)

R são as reservas totais (3P), D o que entra nelas por ano (descobertas, reavaliações e recursos que
viram reserva), Pe o Brent médio de três anos e P̄ a média histórica.

O gás produzido tem cinco destinos, em milhões de m³/d:

    B(t) = B(t−1) · g_B(t) até o fim da previsão; depois, B/Q constante             (EP-10)
    N(t) = N(t−1) · g_N(t) até o fim da previsão; depois, N/Q constante             (EP-11)
    I = B − N                                                                       (EP-12)
    C = C₀ · (B/B₀)^0,5 e F = F₀                                                    (EP-13)
    disponível = N − C − F                                                          (EP-14)

B é a produção bruta, N o gás não reinjetado, I a reinjeção, C o consumo próprio e F a queima. Com
`cenario_reinjecao: parada`, N/B fica no nível do último ano observado. Equações em
docs/rastreabilidade/hsm.md; escolhas em docs/estimacao/petroleo_reservas.md.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

DIAS = 0.365  # mil b/d -> milhões de barris por ano
CENARIOS = ("tendencia", "alto", "baixo")
REINJECAO = ("empresas", "parada")
DESTINO = "gas_destino"
RESERVAS = "reservas_petroleo"


def adicoes(reservas: pd.Series, producao: pd.Series) -> pd.Series:
    """O que entrou nas reservas em cada ano: variação do estoque mais a produção do ano."""
    return (reservas.diff() + producao).dropna()


def pelas_reservas(estoque: float, teta: float, entrada: float, anos: int) -> np.ndarray:
    """EP-7 e EP-8 com entrada constante: produção dos `anos` seguintes, na unidade do estoque."""
    out = []
    for _ in range(anos):
        q = teta * estoque
        estoque += entrada - q
        out.append(q)
    return np.array(out)


def tendencia_e_reservas(
    producao: float, cresc: float, estoque: float, entrada: float, anos: int, trecho: int
) -> np.ndarray:
    """`trecho` anos na taxa `cresc` (log) e, depois, pelas reservas: o desenho da projeção, com a
    tendência no lugar da previsão das empresas, que não tem edições antigas públicas."""
    out: list[float] = []
    q, teta = producao, 0.0
    for i in range(anos):
        q = q * float(np.exp(cresc)) if i < trecho else teta * estoque
        teta = q / estoque if i < trecho else teta
        estoque += entrada - q
        out.append(q)
    return np.array(out)


def destino_do_gas(
    bruta: float, sem_injecao: float, base: dict[str, float], elasticidade: float
) -> dict[str, float]:
    """EP-12 a EP-14: reinjeção, consumo próprio, queima e o que sobra para o mercado. `base` tem a
    bruta, o consumo próprio e a queima do último ano observado."""
    consumo = base["consumo_proprio"] * (bruta / base["bruta"]) ** elasticidade
    return {
        "bruta": bruta,
        "reinjetado": bruta - sem_injecao,
        "consumo_proprio": consumo,
        "queima": base["queima"],
        "disponivel": sem_injecao - consumo - base["queima"],
    }


class ProducaoReservas(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.base = int(self.cal["ano_base"])
        self.cenario = str(self.entradas.get("cenario_recursos") or "tendencia")
        if self.cenario not in CENARIOS:
            raise ValueError(f"cenario_recursos deve ser um de {CENARIOS}: {self.cenario}")
        self.reinjecao = str(self.entradas.get("cenario_reinjecao") or "empresas")
        if self.reinjecao not in REINJECAO:
            raise ValueError(f"cenario_reinjecao deve ser um de {REINJECAO}: {self.reinjecao}")
        if min(anos) > self.base + 1:
            raise ValueError(f"{self.nome}: a rodada precisa começar até {self.base + 1}")
        self.hist = {int(a): float(v) for a, v in self.cal["brent_historico"].items()}
        self.fim_previsao = max(self.cal["previsao_empresas"])

    def _preco(self, estado: VisaoEstado, ano: int) -> float:
        n = int(self.cal["anos_preco"])
        anos = range(ano - n + 1, ano + 1)
        return sum(
            self.hist[a] if a in self.hist else estado.valor("brent", "MUNDO", ano=a) for a in anos
        ) / len(anos)

    def _estoque(self, estado: VisaoEstado, ano: int, setor: str = "total") -> float:
        if ano <= self.base:
            return self.cal["reservas_3p_ano_base"] if setor != "adicoes" else 0.0
        return estado.valor(RESERVAS, "BR", setor, ano=ano)

    def _producao(self, estado: VisaoEstado, ano: int) -> float:
        obs = self.cal["producao_observada"]
        if ano in obs:
            return obs[ano]
        if ano <= self.fim_previsao:
            anterior = obs.get(ano - 1) or estado.valor("producao_petroleo", "BR", ano=ano - 1)
            return anterior * self.cal["previsao_empresas"][ano]
        f = self.fim_previsao
        teta = estado.valor("producao_petroleo", "BR", ano=f) * DIAS / self._estoque(estado, f - 1)
        return teta * self._estoque(estado, ano - 1) / DIAS

    def _gas(self, estado: VisaoEstado, ano: int, q: float) -> dict[str, float]:
        """EP-10 a EP-14: o destino do gás produzido com `q` mil b/d de petróleo."""
        obs = self.cal["gas_destino_observado"]
        if ano in obs:
            return obs[ano]
        fim = max(obs)
        base = obs[fim]
        prev = self.cal["previsao_gas"]
        b, n = base["bruta"], base["bruta"] - base["reinjetado"]
        for a in range(fim + 1, min(ano, self.fim_previsao) + 1):
            b *= prev["bruta"][a]
            n *= prev["sem_injecao"][a]
        if ano > self.fim_previsao:
            razao = q / estado.valor("producao_petroleo", "BR", ano=self.fim_previsao)
            b, n = b * razao, n * razao
        if self.reinjecao == "parada":
            n = b * (1 - base["reinjetado"] / base["bruta"])
        return destino_do_gas(b, n, base, self.cal["elasticidade_consumo_proprio"])

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        c = self.cal
        q = self._producao(estado, ano)
        pe = self._preco(estado, ano)
        novo = 0.0
        d = 0.0
        if ano > self.base:
            novo = q * self._estoque(estado, ano - 1, "adicoes") / self._estoque(estado, ano - 1)
            preco = (pe / c["preco_medio_historico"]) ** c["elasticidade_preco"]
            d = c["adicoes_ano"][self.cenario] * preco
        velho = q - novo
        r_velho = self._estoque(estado, ano - 1, "atual") - (velho * DIAS if ano > self.base else 0)
        r_novo = self._estoque(estado, ano - 1, "adicoes") + d - novo * DIAS

        destino = self._gas(estado, ano, q)
        gas = destino["disponivel"]

        def por_classe(variavel: str, total: float) -> list[dict]:
            return [
                self.linha(variavel, "BR", total * velho / q, "reserva"),
                self.linha(variavel, "BR", total * novo / q, "adicoes"),
                self.linha(variavel, "BR", total, "total"),
            ]

        return pd.DataFrame(
            [
                self.linha("ep_preco_esperado", "MUNDO", pe),
                self.linha("ep_preco_esperado", "MUNDO", c["preco_medio_historico"], "referencia"),
                *por_classe("producao_petroleo_classe", q),
                *por_classe("producao_gas_liquida", gas),
                *[self.linha(DESTINO, "BR", v, k) for k, v in destino.items()],
                self.linha("producao_petroleo", "BR", q),
                self.linha(RESERVAS, "BR", r_velho, "atual"),
                self.linha(RESERVAS, "BR", r_novo, "adicoes"),
                self.linha(RESERVAS, "BR", r_velho + r_novo, "total"),
            ]
        )
