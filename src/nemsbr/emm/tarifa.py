"""EFP-BR: tarifa de eletricidade por custo médio (fase 4, etapa 3b).

No NEMS, o submódulo de finanças e preços do EMM (EFP) forma o preço da eletricidade pelo
custo médio dos serviços regulados: receita requerida (custos de capital, operação e
combustível) dividida pela energia vendida. No Brasil, a tarifa do consumidor cativo repassa
o custo médio da energia comprada pela distribuidora, mais transmissão, distribuição,
encargos e tributos. O EFP-BR segue essa estrutura (TAR-1 a TAR-3):

    custo médio (R$/MWh de carga) = [E_2025 · c_2025                       energia existente
                                     + 8760 · Σ_g (CVU_g·T_g − CVU_g,2025·T_g,2025)   variável
                                     + Σ_g ΔCap_g · anuidade_g ] / E(t)    capacidade nova
    tarifa da classe = tarifa de 2025 + (custo médio − c_2025)

E é a energia da carga do SIN; c_2025, o custo médio da energia comprada pelas distribuidoras
em 2025; T, a geração térmica do despacho; ΔCap, a capacidade acrescentada desde
2025 (MW), pelo PDE ou pela ECP. Na fase 5, as térmicas, as baterias e as ampliações de
hidrelétricas contratadas entram pela receita fixa dos leilões de reserva de capacidade. A anuidade
vem do investimento, do O&M fixo e dos encargos do PDE 2035. Transmissão, distribuição e encargos
ficam constantes por MWh. Equações em
docs/rastreabilidade/precos.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

from ..precos.carbono import fatores
from .despacho import CARVAO_IMPORTADO, PESO_COMBUSTIVEL, TERMICAS, carbono_por_mwh

HORAS = 8760.0


class TarifaEletricidade(Modulo):
    def preparar(self, anos: list[int]) -> None:
        cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.e = cal["eletricidade"]
        self.fontes_novas = {}
        self.fatores_co2 = fatores(self)
        if "calibracao_expansao" in self.p:
            ecp = yaml.safe_load((self.raiz / self.p["calibracao_expansao"]).read_text("utf-8"))
            self.fontes_novas = ecp["fontes"]
            # as contratadas pagam a mesma anuidade das que a ECP constrói; sem os números do PDE
            anuidade = {f: ecp["fontes"][f]["anuidade"] for f in ecp["capacidade_ano_base"]}
            self.e = {
                **self.e,
                "capacidade_pde_ano_base": ecp["capacidade_ano_base"],
                "anuidade_capacidade": anuidade,
            }

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        e = self.e
        carga = estado.valor("eletricidade_geracao", "BR", "carga")
        # TAR-1: variação do custo variável das térmicas (R$/ano)
        variavel = 0.0
        co2 = carbono_por_mwh(estado, self.fatores_co2)
        for g in TERMICAS:
            cvu25 = e["custo_variavel_ano_base"][g]
            ind = 1.0
            if g in ("gas", "oleo"):
                ind = estado.valor("eletricidade_indice_combustivel", "BR", g)
            cvu = cvu25 * (1 - PESO_COMBUSTIVEL + PESO_COMBUSTIVEL * ind) + co2.get(g, 0.0)
            t = estado.valor("eletricidade_geracao", "BR", g)
            variavel += HORAS * (cvu * t - cvu25 * e["geracao_termica_ano_base"][g])
        # ELE-12: o carvão importado, do Norte e do Nordeste, segue o preço mundial
        if estado.tem("eletricidade_indice_combustivel", "BR", "carvao"):
            ind = estado.valor("eletricidade_indice_combustivel", "BR", "carvao")
            t = sum(
                estado.valor("eletricidade_geracao", r, "carvao") for r in CARVAO_IMPORTADO.values()
            )
            cvu25 = e["custo_variavel_ano_base"]["carvao"]
            variavel += HORAS * cvu25 * PESO_COMBUSTIVEL * (ind - 1) * t
        # TAR-2: anuidade da capacidade nova (R$/ano); MW × R$/kW.ano × 1000
        nova = 0.0
        reserva = "eletricidade_receita_reserva" in self.contrato.le
        for f, cap25 in e["capacidade_pde_ano_base"].items():
            if reserva and f in ("gas", "carvao", "oleo"):
                continue  # custam a receita fixa do contrato, e não a anuidade
            ind = estado.valor("eletricidade_indice_capacidade", "BR", f)
            acrescimo = cap25 * (ind - 1)
            if f == "solar" and "solar_centralizada_contratada" in self.contrato.le:
                # só as usinas: quem paga a geração distribuída é o dono dela, e não a tarifa
                acrescimo = estado.valor("solar_centralizada_contratada", "BR")
            nova += max(0.0, acrescimo) * e["anuidade_capacidade"][f] * 1000
        if reserva:
            nova += estado.valor("eletricidade_receita_reserva", "BR") * 1e6
        # com a ECP, também a capacidade que ela construiu, ao custo do ano de cada uma
        for f in self.fontes_novas:
            nova += estado.valor("eletricidade_anuidade_nova", "BR", f) * 1e6
        energia = carga * HORAS
        existente = e["carga_ano_base"] * HORAS * e["custo_energia_ano_base"]
        custo = (existente + variavel + nova) / energia
        linhas = [
            self.linha("eletricidade_custo", "BR", custo, "total"),
            self.linha("eletricidade_custo", "BR", existente / energia, "existente"),
            self.linha("eletricidade_custo", "BR", variavel / energia, "variavel"),
            self.linha("eletricidade_custo", "BR", nova / energia, "capacidade_nova"),
        ]
        # TAR-3: tarifa por classe
        delta = custo - e["custo_energia_ano_base"]
        for c, t25 in e["tarifa_ano_base"].items():
            linhas.append(self.linha("eletricidade_tarifa", "BR", t25 + delta, c))
        return pd.DataFrame(linhas)
