"""Preço de carbono como cenário da rodada (CO2-1 a CO2-3, fase 5).

A entrada `cenario_carbono` escolhe a trajetória do preço, em US$ de 2025 por tonelada de CO2, pelo
nome de um cenário da calibração ou por um número, e `cobertura_carbono` diz quem paga:

    P(t)   = linha reta entre os pontos do cenário; zero até `ultimo_zero`          (CO2-1)
    K_g(t) = câmbio · P(t) se o grupo g está coberto; senão 0                       (CO2-2)
    acréscimo no preço do combustível f = K_g · fator_f                             (CO2-3)

CO2-3 fica nos módulos que formam os preços: gás, GLP e óleo combustível, gasolina e diesel, e o
custo variável das térmicas. Escolhas e fontes em docs/estimacao/carbono.md.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

GRUPOS = ("predios", "industria", "transportes", "eletricidade")


def pontos_do_cenario(cal: dict, entrada: object) -> dict[int, float]:
    """Pontos {ano: US$/t} do cenário, pelo nome ou pelo número (nível de `ano_chegada` em
    diante)."""
    nome = "zero" if entrada in (None, "") else str(entrada).strip()
    if nome in cal["cenarios"]:
        return {int(a): float(v) for a, v in cal["cenarios"][nome].items()}
    try:
        nivel = float(nome.replace(",", "."))
    except ValueError:
        opcoes = ", ".join(cal["cenarios"])
        raise ValueError(
            f"cenario_carbono deve ser {opcoes} ou um número em US$/t: {nome}"
        ) from None
    if not 0 <= nivel <= cal["limite"]:
        raise ValueError(f"cenario_carbono fora de 0 a {cal['limite']} US$/t: {nivel}")
    return {cal["ano_chegada"]: nivel}


def trajetoria(cal: dict, pontos: dict[int, float], ano: int) -> float:
    """CO2-1: interpolação linear, a partir de zero em `ultimo_zero`; constante no fim."""
    antes, p0 = cal["ultimo_zero"], 0.0
    if ano <= antes:
        return 0.0
    for a in sorted(pontos):
        if ano <= a:
            return p0 + (pontos[a] - p0) * (ano - antes) / (a - antes)
        antes, p0 = a, pontos[a]
    return p0


def cobertos(cal: dict, entrada: object) -> list[str]:
    nome = "todos" if entrada in (None, "") else str(entrada).strip()
    if nome not in cal["coberturas"]:
        raise ValueError(f"cobertura_carbono deve ser {', '.join(cal['coberturas'])}: {nome}")
    return cal["coberturas"][nome]


def fatores(modulo: Modulo) -> dict | None:
    """Fatores de emissão por combustível, se o módulo está numa rodada com preço de carbono."""
    if "carbono_custo" not in modulo.contrato.le:
        return None
    arquivo = Path(modulo.raiz) / modulo.p["calibracao_carbono"]
    return yaml.safe_load(arquivo.read_text("utf-8"))["fatores"]


class Carbono(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.pontos = pontos_do_cenario(self.cal, self.entradas.get("cenario_carbono"))
        self.cobertos = cobertos(self.cal, self.entradas.get("cobertura_carbono"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        preco = trajetoria(self.cal, self.pontos, ano)
        reais = preco * estado.valor("cambio", "BR")
        linhas = [self.linha("preco_carbono", "BR", preco)]
        linhas += [
            self.linha("carbono_custo", "BR", reais if g in self.cobertos else 0.0, g)
            for g in GRUPOS
        ]
        return pd.DataFrame(linhas)
