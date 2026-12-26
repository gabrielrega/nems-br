"""CCATS-BR: captura e armazenamento de CO2 (CAP-1 a CAP-4, fase 5).

Como o módulo CCATS do NEMS, compara o preço de carbono com o custo de capturar, transportar e
armazenar em cada tipo de fonte:

    custo_f = captura_f (NETL) + transporte e armazenamento                                  (CAP-1)
    φ_f(t) = φ_f(t−1) + φ_max / N, se o preço pago pela indústria cobre custo_f              (CAP-2)
    capturado_f(t) = φ_f(t) · CO2_f(t) + projetos em construção                              (CAP-3)
    emissão líquida = emissão − capturado                                                    (CAP-4)

Fontes: fermentação do etanol (CO2 biogênico, conta como remoção), hidrogênio das refinarias e coque
da siderurgia. A captura das unidades novas de reforma é decidida no HMM-BR. Nenhum resultado volta
aos outros módulos. Equações em docs/rastreabilidade/hmm_ccats.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

FONTES = ("etanol", "hidrogenio", "siderurgia")


def custo_total(cal: dict) -> dict[str, float]:
    """CAP-1, US$ de 2025 por t de CO2."""
    c = cal["captura"]
    return {
        f: v * cal["fator_2018_para_2025"] + c["transporte_e_armazenamento"]
        for f, v in c["custo_2018"].items()
    }


class Captura(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.custo = custo_total(self.cal)
        fs = str(self.entradas.get("projeto_fs") or "sim")
        if fs not in ("sim", "nao"):
            raise ValueError(f"projeto_fs deve ser 'sim' ou 'nao': {fs}")
        self.projetos = [self.cal["captura"]["projetos"]["fs"]] if fs == "sim" else []

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        c = self.cal["captura"]
        preco = estado.valor("carbono_custo", "BR", "industria") / estado.valor("cambio", "BR")
        producao = {
            r: estado.valor("hidrogenio_producao", "BR", r)
            for r in ("existente", "smr", "smr_ccs", "eletrolise")
        }
        h2 = sum(producao.values())
        reforma = estado.valor("emissoes_hidrogenio", "BR")
        com_gas = h2 - producao["eletrolise"]
        co2 = {
            "etanol": estado.valor("etanol_producao", "BR", "total") * c["etanol_t_por_m3"] / 1e3,
            "hidrogenio": reforma * (producao["existente"] + producao["smr"]) / com_gas
            if com_gas > 0
            else 0.0,
            "siderurgia": estado.valor("emissoes", "BR", "coque_siderurgia"),
        }
        linhas, capturado = [], {}
        for f in FONTES:
            fracao = estado.valor("captura_fracao", "BR", f, ano=ano - 1, padrao=0.0)
            if ano >= c["primeiro_ano"] and preco >= self.custo[f]:
                fracao += c["fracao_maxima"] / c["anos_de_adaptacao"]
            fracao = min(fracao, c["fracao_maxima"])
            firme = 0.0
            if f == "etanol":
                firme = sum(p["mt"] for p in self.projetos if ano >= p["inicio"])
            capturado[f] = min(max(fracao * co2[f], firme), c["fracao_maxima"] * co2[f])
            linhas.append(self.linha("captura_fracao", "BR", fracao, f))
        nova = self.cal["hidrogenio"]["rotas"]["smr_ccs"]["captura"]
        capturado["hidrogenio_novo"] = (
            reforma * producao["smr_ccs"] / com_gas * nova if com_gas > 0 else 0.0
        )
        total = sum(capturado.values())
        linhas += [self.linha("co2_capturado", "BR", v, f) for f, v in capturado.items()]
        linhas += [
            self.linha("co2_capturado", "BR", total, "total"),
            self.linha(
                "emissoes_liquidas",
                "BR",
                estado.valor("emissoes", "BR", "total") - total + capturado["siderurgia"],
            ),
            self.linha(
                "emissoes_liquidas",
                "BR",
                estado.valor("emissoes", "BR", "total_com_coque") - total,
                "total_com_coque",
            ),
        ]
        return pd.DataFrame(linhas)
