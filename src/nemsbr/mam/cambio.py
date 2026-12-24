"""Câmbio real como cenário da rodada (CAM-1, fase 5).

R$ de 2025 por US$ de 2025. Não há equação que o determine: a entrada `cenario_cambio` escolhe o
nível de longo prazo, pelo nome de um cenário da calibração ou por um número. O câmbio sai do nível
do ano base e chega ao novo em linha reta, em log, entre `ultimo_igual` e `ano_chegada`:

    ln e(t) = ln e(2025) + w(t) · [ln E − ln e(2025)]

Escolhas e história em docs/estimacao/cambio.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado


def nivel_final(cal: dict, entrada: object) -> float:
    """Nível de longo prazo do cenário, pelo nome ou pelo número."""
    nome = "referencia" if entrada in (None, "") else str(entrada).strip()
    if nome in cal["cenarios"]:
        return float(cal["cenarios"][nome])
    try:
        nivel = float(nome.replace(",", "."))
    except ValueError:
        opcoes = ", ".join(cal["cenarios"])
        raise ValueError(
            f"cenario_cambio deve ser {opcoes} ou um número em R$/US$: {nome}"
        ) from None
    minimo, maximo = cal["limites"]
    if not minimo <= nivel <= maximo:
        raise ValueError(f"cenario_cambio fora de {minimo} a {maximo} R$/US$: {nivel}")
    return nivel


def trajetoria(cal: dict, nivel: float, ano: int) -> float:
    base, ini, fim = cal["cambio_ano_base"], cal["ultimo_igual"], cal["ano_chegada"]
    w = min(max((ano - ini) / (fim - ini), 0.0), 1.0)
    return base * (nivel / base) ** w


class Cambio(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.nivel = nivel_final(self.cal, self.entradas.get("cenario_cambio"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        return pd.DataFrame([self.linha("cambio", "BR", trajetoria(self.cal, self.nivel, ano))])
