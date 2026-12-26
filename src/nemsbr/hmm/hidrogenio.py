"""HMM-BR: demanda e oferta de hidrogênio (HID-1 a HID-5, fase 5).

Como o Hydrogen Market Module do NEMS, compara três rotas pelo custo nivelado: reforma do gás,
reforma com captura e eletrólise. A demanda é a das refinarias e das fábricas de amônia. As unidades
existentes atendem o que podem; o que falta é repartido entre as rotas:

    H(t) = H_ref(2025) · carga(t)/carga(2025) + amônia(t)                                   (HID-1)
    c_i = capital_i · FRC + fixo_i + variável_i + gás_i · Pg + eletricidade_i · Pe
          + CO2 emitido_i · K + CO2 capturado_i · transporte e armazenamento                 (HID-2)
    parcela_i = exp(−c_i/θ) / Σ_j exp(−c_j/θ)                                                (HID-3)

O gás e a eletricidade que o hidrogênio acrescenta (ou poupa) vão para o balanço de gás e a carga
(HID-4). Equações em docs/rastreabilidade/hmm_ccats.md.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

KG_POR_MIL_T = 1e6
MMBTU_POR_M3 = 0.0373  # poder calorífico superior de 9.400 kcal/m³, como no balanço de gás
MIL_TEP_POR_GWH = 0.086
ANO_APRENDIZADO = 2035


def recente(estado: VisaoEstado, variavel: str, setor: str, base: float) -> float:
    """Valor do ano; na primeira passada, o do ano anterior; antes disso, `base`."""
    for a in (estado.ano, estado.ano - 1):
        if estado.tem(variavel, "BR", setor, ano=a):
            return estado.valor(variavel, "BR", setor, ano=a)
    return base


def degrau(pontos: dict[int, float], ano: int) -> float:
    return next((float(pontos[a]) for a in sorted(pontos, reverse=True) if ano >= a), 0.0)


def custos(
    cal: dict, ano: int, gas: float, eletricidade: float, carbono: float, armazenar: float
) -> dict[str, float]:
    """HID-2, US$ de 2025 por kg. `gas` em US$/MMBtu, `eletricidade` em US$/kWh, `carbono` e
    `armazenar` em US$/t de CO2."""
    h, i, n = cal["hidrogenio"], cal["hidrogenio"]["taxa"], cal["hidrogenio"]["prazo"]
    frc = i / (1 - (1 + i) ** -n)
    base = cal["ano_base"]
    x = min(max(ano - base, 0) / (ANO_APRENDIZADO - base), 1.0)
    out = {}
    for r, c in h["rotas"].items():
        capital = c["capital"] * (1 - c["aprendizado_2035"] * x)
        fixo = cal["fator_2023_para_2025"] * (capital * frc + c["fixo"] + c["variavel"])
        capturado = c["co2_kg"] * c["captura"] / 1e3
        emitido = c["co2_kg"] / 1e3 - capturado
        energia = c["gas_mmbtu"] * gas + c["eletricidade_kwh"] * eletricidade
        out[r] = fixo + energia + emitido * carbono + capturado * armazenar
    return out


def parcelas(custo: dict[str, float], dispersao: float) -> dict[str, float]:
    """HID-3."""
    menor = min(custo.values())
    peso = {r: math.exp(-(c - menor) / dispersao) for r, c in custo.items()}
    soma = sum(peso.values())
    return {r: p / soma for r, p in peso.items()}


class Hidrogenio(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        dem = yaml.safe_load((self.raiz / self.p["calibracao_demandas"]).read_text("utf-8"))
        self.carga = dem["energetico"]["carga_refino_ano_base"]
        self.por_refinaria = dem["energetico"]["carga_refino_por_refinaria"]
        cenarios = self.cal["hidrogenio"]["amonia"]
        nome = str(self.entradas.get("cenario_amonia") or "atuais")
        if nome not in cenarios:
            raise ValueError(f"cenario_amonia deve ser um de {tuple(cenarios)}: {nome}")
        self.amonia = cenarios[nome]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        h = self.cal["hidrogenio"]
        carga = sum(recente(estado, "refino_carga", r, v) for r, v in self.por_refinaria.items())
        demanda = {
            "refino": h["demanda_refino"] * carga / self.carga,
            "amonia": degrau(self.amonia, ano),
        }
        total = sum(demanda.values())

        cambio = estado.valor("cambio", "BR")
        custo = custos(
            self.cal,
            ano,
            estado.valor("gas_preco", "BR", "suprimento"),
            estado.valor("eletricidade_tarifa", "BR", "industrial") / cambio / 1e3,
            estado.valor("carbono_custo", "BR", "industria") / cambio,
            self.cal["captura"]["transporte_e_armazenamento"],
        )
        novas = {
            r: estado.valor("hidrogenio_producao", "BR", r, ano=ano - 1, padrao=0.0) for r in custo
        }
        resta = max(1 - (ano - self.cal["ano_base"]) / h["vida_util"], 0.0)
        capacidade = (h["demanda_refino"] + h["capacidade_ociosa"] + demanda["amonia"]) * resta
        falta = max(total - capacidade - sum(novas.values()), 0.0)
        for r, p in parcelas(custo, h["dispersao"]).items():
            novas[r] += p * falta
        sobra = sum(novas.values())
        if sobra > total:  # a demanda caiu: todas as novas produzem menos
            novas = {r: v * total / sobra for r, v in novas.items()}
        producao = {"existente": total - sum(novas.values()), **novas}

        rotas = {"existente": h["rotas"]["smr"], **h["rotas"]}
        gas = sum(v * rotas[r]["gas_mmbtu"] for r, v in producao.items())
        # o gás das refinarias já está na demanda do modelo, com a carga; o da amônia, não
        ja_conta = demanda["refino"] * h["rotas"]["smr"]["gas_mmbtu"]
        kwh = sum(
            v * (rotas[r]["eletricidade_kwh"] - h["rotas"]["smr"]["eletricidade_kwh"])
            for r, v in producao.items()
        )
        linhas = [self.linha("hidrogenio_demanda", "BR", v, s) for s, v in demanda.items()]
        linhas.append(self.linha("hidrogenio_demanda", "BR", total, "total"))
        linhas += [self.linha("hidrogenio_producao", "BR", v, r) for r, v in producao.items()]
        linhas += [self.linha("hidrogenio_custo", "BR", v, r) for r, v in custo.items()]
        linhas += [
            self.linha(  # milhões de m³/d
                "hidrogenio_gas", "BR", (gas - ja_conta) * KG_POR_MIL_T / MMBTU_POR_M3 / 365 / 1e6
            ),
            self.linha(  # 10³ tep: mil t × kWh/kg = GWh
                "hidrogenio_eletricidade", "BR", kwh * MIL_TEP_POR_GWH
            ),
        ]
        return pd.DataFrame(linhas)
