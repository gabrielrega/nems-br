"""Volta da energia ao PIB (MAC-7 e MAC-8, fase 5).

O PIB do cenário macro vale para o petróleo da rodada de referência. Quando o preço ou a produção
saem dela, o PIB sai junto, como nas respostas do MAM em torno do caso de referência:

- MAC-7, preço: o ganho de renda com o comércio de petróleo e derivados, nas quantidades da
  referência,
      S(t) = câmbio · Σ_f ±Q_ref(f, t) · [P(f, t) − P_ref(f, t)] / PIB(t)
      ln do efeito = a0 · S(t) + a1 · S(t−1)
- MAC-8, volume: o valor adicionado do petróleo a mais ou a menos,
      w · [A(t) − A_ref(t)], com w o peso do petróleo e gás no PIB de 2025.

Coeficientes e teste em docs/estimacao/volta_ao_pib.md.
"""

from __future__ import annotations

import math

from nucleo.modulo import VisaoEstado

OPCOES = ("ligada", "desligada")


def ganho_de_renda(
    volume_ref: dict[str, float],
    preco: dict[str, float],
    preco_ref: dict[str, float],
    cambio: float,
    pib_reais: float,
) -> float:
    """MAC-7: S, fração do PIB. Volumes em mil bbl/d, preços em US$/bbl, PIB em milhões de R$."""
    s = 0.0
    for f, q in volume_ref.items():
        sinal = 1 if f.endswith("_exportacao") else -1
        s += sinal * q * 365 / 1e3 * (preco[f] - preco_ref[f])  # milhões de US$
    return cambio * s / pib_reais


class Volta:
    def __init__(self, cal: dict, peso_petroleo: float, producao_base: float, ligada: bool):
        self.cal, self.peso, self.producao_base = cal, peso_petroleo, producao_base
        self.ligada = ligada

    def _ganho(self, estado: VisaoEstado, ano: int, pib: float) -> float | None:
        """S do ano; None quando o ano ainda não tem preço ou referência."""
        volume, preco, preco_ref = {}, {}, {}
        for f in self.cal["fluxos"]:
            v = "iem_preco_petroleo" if f.startswith("petroleo_") else "iem_preco_derivado"
            if not estado.tem("pivo_preco", "BR", f, ano=ano) or not estado.tem(
                v, "BR", f, ano=ano
            ):
                return None
            volume[f] = estado.valor("pivo_volume", "BR", f, ano=ano)
            preco_ref[f] = estado.valor("pivo_preco", "BR", f, ano=ano)
            preco[f] = estado.valor(v, "BR", f, ano=ano)
        cambio = estado.valor("cambio", "BR", ano=ano)
        return ganho_de_renda(volume, preco, preco_ref, cambio, self.cal["pib_ano_base"] * pib)

    def rodar(self, estado: VisaoEstado, ano: int, pib: float) -> dict[str, float]:
        """Efeitos no ano: `ganho` (S) e `preco`, em fração do PIB, e `volume` (PIB de 2025 = 1)."""
        nada = {"ganho": 0.0, "preco": 0.0, "volume": 0.0}
        if not self.ligada:
            return nada
        antes = 0.0
        if estado.tem("pib_energia", "BR", "volta_ganho", ano=ano - 1):
            antes = estado.valor("pib_energia", "BR", "volta_ganho", ano=ano - 1)
        agora = self._ganho(estado, ano, pib)
        if agora is None:  # primeira passada do ano: o preço ainda não saiu
            agora = antes
        a0, a1 = self.cal["resposta"]
        volume = 0.0
        for a in (ano, ano - 1):
            if estado.tem("producao_petroleo", "BR", ano=a) and estado.tem(
                "pivo_producao_petroleo", "BR", ano=a
            ):
                q = estado.valor("producao_petroleo", "BR", ano=a)
                ref = estado.valor("pivo_producao_petroleo", "BR", ano=a)
                volume = self.peso * (q - ref) / self.producao_base
                break
        return {"ganho": agora, "preco": math.expm1(a0 * agora + a1 * antes), "volume": volume}
