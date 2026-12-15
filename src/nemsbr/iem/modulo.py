"""IEM-BR: módulo internacional do NEMS-BR.

Roda no modo de caso de preço do IEM da EIA (IEM-5): o Brent vem de fora (cenário escolhido)
e o módulo calcula os preços que o Brasil enfrenta.

- IEM-6: preço do pesado ácido, `P_hs = r_hs · Brent`.
- IEM-8: preço por tipo de petróleo, `P = (P_hs − a·Brent)/(1 − a)`, com `a` calibrado no ano
  base para o petróleo exportado pelo Brasil e para o importado.
- IEM-10 (adaptada): ajuste do preço do petróleo exportado pelo desvio das exportações em
  relação ao ano base, `P ← P · ((Q_mundo + ΔX)/Q_mundo)^(1/(e_d − e_s))`. A calibração com
  preços realizados já contém o efeito das exportações do ano base; por isso só o desvio entra.
  Enquanto as exportações forem espelho do ano base, ΔX = 0.
- IEM-14 (adaptada): preço FOB de cada derivado, `P = k · Brent`, com `k` calibrado no ano base.

Números de equação: docs/rastreabilidade/iem.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado


def preco_pesado_acido(brent: float, r_hs: float) -> float:
    """IEM-6."""
    return r_hs * brent


def preco_tipo_petroleo(brent: float, p_hs: float, a: float) -> float:
    """IEM-8."""
    return (p_hs - a * brent) / (1 - a)


def ajuste_exportacao(
    preco: float, oferta_mundial: float, delta_exportacao: float, e_oferta: float, e_demanda: float
) -> float:
    """IEM-10 (adaptada ao desvio das exportações)."""
    if oferta_mundial + delta_exportacao <= 0:
        raise ValueError("oferta mundial ajustada não positiva")
    return preco * ((oferta_mundial + delta_exportacao) / oferta_mundial) ** (
        1 / (e_demanda - e_oferta)
    )


class IEMBR(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.eia = yaml.safe_load((self.raiz / self.p["parametros_eia"]).read_text("utf-8"))
        faltam = sorted(set(anos) - set(self.eia["razao_pesado_acido"]))
        if faltam:
            raise ValueError(f"IEM-BR: sem parâmetros da EIA para os anos {faltam}")

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        brent = estado.valor("brent", "MUNDO")
        p_hs = preco_pesado_acido(brent, self.eia["razao_pesado_acido"][ano])
        linhas = [self.linha("iem_preco_pesado_acido", "MUNDO", p_hs)]

        for fluxo, c in self.cal["petroleo"].items():
            p = preco_tipo_petroleo(brent, p_hs, c["coeficiente_tipo"])
            if fluxo.endswith("_exportacao"):
                x = estado.valor("comercio_volume", "BR", fluxo, padrao=c["volume_ano_base"])
                p = ajuste_exportacao(
                    p,
                    self.eia["oferta_mundial_referencia"][ano],
                    x - c["volume_ano_base"],
                    self.eia["elasticidade_oferta"],
                    self.eia["elasticidade_demanda"],
                )
            linhas.append(self.linha("iem_preco_petroleo", "BR", p, fluxo))

        for fluxo, c in self.cal["derivados"].items():
            linhas.append(self.linha("iem_preco_derivado", "BR", c["k"] * brent, fluxo))
        return pd.DataFrame(linhas)
