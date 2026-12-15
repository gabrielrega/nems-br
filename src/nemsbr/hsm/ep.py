"""HSM-BR: produção de petróleo e gás natural (fase 3, etapa 2).

Parte das trajetórias de referência do PDE 2035 por classe de recurso (reserva, contingente,
não descoberto de empresas e da União) e aplica a resposta a preço só às classes que ainda
dependem de decisão de investimento:

    Q_c(t) = Q_ref,c(t) · (Pe(t) / Pe_ref(t))^ε        para c ≠ reserva       (EP-1)
    Pe(t)  = média do Brent de t−7 a t−3                                       (EP-2)

A reserva (campos em produção e projetos contratados) segue a referência (EP-3). O gás
líquido de cada classe acompanha o petróleo da mesma classe (EP-4). Equações e notas em
docs/rastreabilidade/hsm.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

CLASSES = ["reserva", "contingente", "nao_descoberto_empresas", "nao_descoberto_uniao"]


def preco_esperado(precos: dict[int, float], ano: int, janela: tuple[int, int]) -> float:
    """EP-2: média simples do Brent de `ano − janela[0]` a `ano − janela[1]`."""
    anos = range(ano - janela[0], ano - janela[1] + 1)
    return sum(precos[a] for a in anos) / len(anos)


def resposta_preco(
    referencia: float, esperado: float, esperado_ref: float, elasticidade: float
) -> float:
    """EP-1."""
    return referencia * (esperado / esperado_ref) ** elasticidade


class ProducaoEP(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        j = self.cal["janela_expectativa"]
        self.janela = (int(j["de"]), int(j["ate"]))
        self.hist = {int(a): float(v) for a, v in self.cal["brent_historico"].items()}

    def _brent(self, estado: VisaoEstado, variavel: str, ano: int) -> float:
        """Brent de um ano passado: do barramento se a rodada já passou por ele; senão, o
        histórico; para anos futuros fora da rodada, a referência do PDE."""
        if ano in self.hist and (variavel == "brent_referencia" or ano <= self.cal["ano_base"]):
            return self.hist[ano]
        if estado.tem(variavel, "MUNDO", ano=ano):
            return estado.valor(variavel, "MUNDO", ano=ano)
        return (
            estado.valor("brent_referencia", "MUNDO", ano=ano)
            if estado.tem("brent_referencia", "MUNDO", ano=ano)
            else self.hist[max(self.hist)]
        )

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        anos = range(ano - self.janela[0], ano - self.janela[1] + 1)
        pe = preco_esperado({a: self._brent(estado, "brent", a) for a in anos}, ano, self.janela)
        pe_ref = preco_esperado(
            {a: self._brent(estado, "brent_referencia", a) for a in anos}, ano, self.janela
        )
        eps = self.cal["elasticidade_oferta"]
        responde = set(self.cal["classes_que_respondem_a_preco"])
        linhas = [
            self.linha("ep_preco_esperado", "MUNDO", pe),
            self.linha("ep_preco_esperado", "MUNDO", pe_ref, "referencia"),
        ]
        tot_o = tot_g = 0.0
        for c in CLASSES:
            ref_o = estado.valor("ep_referencia_petroleo", "BR", c)
            ref_g = estado.valor("ep_referencia_gas", "BR", c)
            fator = resposta_preco(1.0, pe, pe_ref, eps) if c in responde else 1.0
            linhas += [
                self.linha("producao_petroleo_classe", "BR", ref_o * fator, c),
                self.linha("producao_gas_liquida", "BR", ref_g * fator, c),
            ]
            tot_o += ref_o * fator
            tot_g += ref_g * fator
        linhas += [
            self.linha("producao_petroleo_classe", "BR", tot_o, "total"),
            self.linha("producao_gas_liquida", "BR", tot_g, "total"),
            self.linha("producao_petroleo", "BR", tot_o),
        ]
        return pd.DataFrame(linhas)
