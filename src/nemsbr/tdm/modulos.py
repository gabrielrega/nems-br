"""Módulos da fase 2: preços ao consumidor, transporte (TDM-BR), mercado de etanol e balanço
de gasolina e diesel.

O laço da fase 2, em cada ano:
  IEM-BR (paridade) → preços ao consumidor → transporte → mercado de etanol → (preço do etanol
  volta aos preços ao consumidor na iteração seguinte) e balanço → saldo externo.

Equações e números de rastreabilidade em docs/rastreabilidade/tdm.md.
"""

from __future__ import annotations

import calendar
import math

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..precos.carbono import fatores
from .constantes import BBL_POR_M3, LITROS_POR_BARRIL, TEP_M3, tep_por_m3_gasolina_c

REGIOES = ["N", "NE", "CO", "SE", "S"]


def _carregar(modulo: Modulo) -> None:
    modulo.cal = yaml.safe_load((modulo.raiz / modulo.p["calibracao"]).read_text("utf-8"))
    if "parametros" in modulo.p:
        modulo.par = yaml.safe_load((modulo.raiz / modulo.p["parametros"]).read_text("utf-8"))[
            "adotado"
        ]


def logit_flex(
    alfa: float,
    gama: float,
    preco_gasolina_c: float,
    preco_etanol: float,
    mistura: float,
    inercia: float = 0.0,
    s_anterior: float = 0.5,
) -> float:
    """TDM-2: participação do etanol hidratado no consumo dos flex, com ajuste parcial em
    direção à escolha de longo prazo (`inercia` = peso do logit do ano anterior)."""
    x = (
        preco_gasolina_c
        - preco_etanol * tep_por_m3_gasolina_c(mistura) / TEP_M3["etanol_hidratado"]
    )
    ant = math.log(s_anterior / (1 - s_anterior))
    return 1 / (1 + math.exp(-(alfa + gama * x + inercia * ant)))


def custo_otto(
    s_flex: float,
    fracao_flex: float,
    preco_gasolina_c: float,
    preco_etanol: float,
    mistura: float,
    fracao_etanol: float = 0.0,
) -> float:
    """TDM-3: custo médio do mix Otto por tep (R$ mil por tep)."""
    fe = fracao_etanol + fracao_flex * s_flex
    return (1 - fe) * preco_gasolina_c / tep_por_m3_gasolina_c(
        mistura
    ) + fe * preco_etanol / TEP_M3["etanol_hidratado"]


def preco_etanol_mercado(
    preco_base: float, demanda: float, oferta_referencia: float, elasticidade: float
) -> float:
    """ETN-1: preço que iguala a oferta `S = S_ref·(P/P_base)^ε` à demanda."""
    return preco_base * (demanda / oferta_referencia) ** (1 / elasticidade)


class PrecosConsumidor(Modulo):
    """Preços ao consumidor por macrorregião, em R$ de 2025/l (PRC-1 a PRC-3)."""

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.fatores = fatores(self)

    def _preco_etanol(self, estado: VisaoEstado, ano: int) -> float:
        for a in (ano, ano - 1):
            if estado.tem("preco_etanol", "BR", ano=a):
                return estado.valor("preco_etanol", "BR", ano=a)
        return self.cal["preco_etanol_ano_base"]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        cambio = estado.valor("cambio", "BR")
        m = estado.valor("mistura_anidro", "BR")
        b = estado.valor("mistura_biodiesel", "BR")
        pga = (
            estado.valor("iem_preco_derivado", "BR", "gasolina_a_importacao")
            * cambio
            / (LITROS_POR_BARRIL)
        )
        pda = (
            estado.valor("iem_preco_derivado", "BR", "oleo_diesel_importacao")
            * cambio
            / (LITROS_POR_BARRIL)
        )
        p_eth = self._preco_etanol(estado, ano)
        co2 = {"gasolina_a": 0.0, "diesel_a": 0.0}  # CO2-3, R$/l do derivado puro
        if self.fatores:
            custo = estado.valor("carbono_custo", "BR", "transportes")
            co2 = {k: custo * self.fatores["litro"][k] for k in co2}
        linhas = [
            self.linha("paridade_importacao", "BR", pga, "gasolina_a"),
            self.linha("paridade_importacao", "BR", pda, "diesel_a"),
        ]
        soma = {"gasolina_c": [0.0, 0.0], "etanol_hidratado": [0.0, 0.0], "diesel_b": [0.0, 0.0]}
        for r in REGIOES:
            c = self.cal["regioes"][r]
            precos = {
                "gasolina_c": c["fixo_gasolina_c"]
                + (1 - m) * (pga + co2["gasolina_a"])
                + m * p_eth,
                "etanol_hidratado": p_eth + c["diferencial_etanol"],
                "diesel_b": c["fixo_diesel_b"] + (1 - b) * (pda + co2["diesel_a"]),
            }
            for setor, p in precos.items():
                linhas.append(self.linha("preco_consumidor", r, p, setor))
                peso = c[f"volume_{setor}"]
                soma[setor][0] += p * peso
                soma[setor][1] += peso
        for setor, (num, den) in soma.items():
            linhas.append(self.linha("preco_consumidor", "BR", num / den, setor))
        return pd.DataFrame(linhas)


class Transporte(Modulo):
    """TDM-BR: demanda rodoviária de gasolina C, etanol hidratado e diesel B (TDM-1 a TDM-7).

    Otto: frota Otto efetiva (módulo de frota) × intensidade de uso por veículo. Diesel:
    trajetória de referência com desvio de renda (o PIB do cenário contra o de referência).
    """

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        c, m25 = self.cal, self.cal["mistura_anidro_ano_base"]
        # TDM-8: com a calibração do frete, o diesel segue a atividade, e não a trajetória do PDE
        self.frete = None
        if "calibracao_frete" in self.p:
            frete = yaml.safe_load((self.raiz / self.p["calibracao_frete"]).read_text("utf-8"))
            self.frete = frete
            modal = str(self.entradas.get("ferrovia") or "constante")
            if modal not in ("pde", "constante"):
                raise ValueError(f"ferrovia deve ser 'pde' ou 'constante': {modal}")
            self.modal = frete["parcela_rodoviaria"] if modal == "pde" else None
            self.ganho_caminhoes = float(self.entradas.get("ganho_caminhoes") or 0) / 100
            e = self.entradas.get("elasticidade_diesel")
            self.e_diesel = frete["preco"]["elasticidade"] if e in (None, "") else float(e)
            if not frete["preco"]["minimo"] <= self.e_diesel <= 0:
                raise ValueError(
                    f"elasticidade_diesel fora de {frete['preco']['minimo']} a 0: {self.e_diesel}"
                )
        self.regional = None
        if "calibracao_regional" in self.p:
            x = yaml.safe_load((self.raiz / self.p["calibracao_regional"]).read_text("utf-8"))
            self.regional = {**x, "inclinacao": x["inclinacao"][c["ano_base"]]}
        self.diesel_regional = None
        if "calibracao_diesel_regional" in self.p:  # TDM-11: atividade de cada região
            x = yaml.safe_load(
                (self.raiz / self.p["calibracao_diesel_regional"]).read_text("utf-8")
            )
            modo = str(self.p.get("atividade_regional", "prevista"))
            self.diesel_regional = x["indice"][c["ano_base"]][modo]
        if "calibracao_eletrificados" in self.p:  # FRT-7: bases com os pesos por tecnologia
            ele = yaml.safe_load(
                (self.raiz / self.p["calibracao_eletrificados"]).read_text("utf-8")
            )
            c = self.cal = {**c, **ele["base"], "frota": {**c["frota"], **ele["base"]}}
        self.e_otto25 = {
            r: c["regioes"][r]["volume_gasolina_c"] * tep_por_m3_gasolina_c(m25)
            + c["regioes"][r]["volume_etanol_hidratado"] * TEP_M3["etanol_hidratado"]
            for r in REGIOES
        }
        self.custo25 = {
            r: custo_otto(
                c["regioes"][r]["participacao_flex"],
                c["fracao_flex_ano_base"],
                c["regioes"][r]["preco_gasolina_c"],
                c["regioes"][r]["preco_etanol_hidratado"],
                m25,
                c["fracao_etanol_dedicado_ano_base"]
                * c["regioes"][r]["intensidade_etanol_dedicado"],
            )
            for r in REGIOES
        }

    def _ln_frete(self, estado: VisaoEstado, ano: int) -> float:
        """TDM-8: ln do diesel em relação ao ano base: atividade que gera carga, parcela das
        rodovias e ganho de eficiência dos caminhões acima do histórico."""
        c = self.frete
        ativ = sum(w * estado.valor("atividade_indice", "BR", k) for k, w in c["pesos"].items())
        x = c["elasticidade"] * math.log(ativ)
        w, t = c["parcela_caminhoes"], ano - self.cal["ano_base"]
        caminhoes = 1.0
        if self.modal:
            caminhoes = self.modal[min(ano, max(self.modal))] / self.modal[self.cal["ano_base"]]
        caminhoes /= (1 + self.ganho_caminhoes) ** max(t, 0)
        return x + math.log(1 - w + w * caminhoes)

    def _diesel_por_regiao(self, ano: int) -> dict[str, float]:
        """TDM-11: o diesel de cada região em relação à média do país, base = 1. Não muda o total
        do país, a preços iguais."""
        if self.diesel_regional is None:
            return dict.fromkeys(REGIOES, 1.0)
        ind = self.diesel_regional[min(ano, max(self.diesel_regional))]
        vol = {r: self.cal["regioes"][r]["volume_diesel_b"] for r in REGIOES}
        media = sum(vol[r] * ind[r] for r in REGIOES) / sum(vol.values())
        return {r: ind[r] / media for r in REGIOES}

    def _ln_preco_diesel(self, estado: VisaoEstado, ano: int, r: str, preco: float) -> float:
        """TDM-9: resposta do diesel ao preço, em ajuste parcial, pelo desvio da referência.
        Na rodada de referência não há pivô, e o desvio é zero; no teste retroativo, que não lê o
        pivô, a referência é o preço do ano base."""
        if "preco_diesel_referencia" not in self.contrato.le:
            ref = self.cal["regioes"][r]["preco_diesel_b"]
        elif estado.tem("preco_diesel_referencia", r, ano=ano):
            ref = estado.valor("preco_diesel_referencia", r)
        else:
            ref = preco
        lam = self.frete["preco"]["lambda"]
        antes = estado.valor("transporte_desvio", r, "diesel_preco", ano=ano - 1, padrao=0.0)
        return lam * antes + (1 - lam) * self.e_diesel * math.log(preco / ref)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        po, pd_ = self.par["otto"], self.par["diesel"]
        gama, inercia = self.par["flex"]["gama"], self.par["flex"]["lambda"]
        m = estado.valor("mistura_anidro", "BR")
        b = estado.valor("mistura_biodiesel", "BR")
        f = estado.valor("fracao_flex", "BR")
        fd_br = estado.valor("fracao_etanol_dedicado", "BR")
        ln_renda = math.log(estado.valor("pib_indice", "BR") / estado.valor("pib_referencia", "BR"))
        if self.frete:
            ref_diesel, dev_frete = 1.0, self._ln_frete(estado, ano)
        else:
            ref_diesel = estado.valor("referencia_transporte", "BR", "diesel")
        pop_br = estado.valor("populacao", "BR")
        pop25 = self.cal["populacao_ano_base"]
        # TDM-1: a frota Otto efetiva (FRT-2) leva a motorização; a intensidade de uso por
        # veículo responde à renda per capita e ao custo (TDM-4), em relação ao ano base.
        ind_frota = (
            estado.valor("frota_leve", "BR", "otto_efetiva")
            / self.cal["frota"]["otto_efetiva_ano_base"]
        )
        # FRT-5: consumo por km com o ganho de eficiência da rodada / com o de referência
        efic = estado.valor("consumo_especifico", "BR", "frota") / estado.valor(
            "consumo_especifico", "BR", "frota_referencia"
        )
        ln_renda_pc = math.log(estado.valor("pib_indice", "BR") * pop25["BR"] / pop_br)

        if self.regional:  # TDM-10: tendência amortecida da parcela de cada região
            x = self.regional
            n, fi = ano - self.cal["ano_base"], x["amortecimento"]
            soma = x["fracao"] * sum(fi**i for i in range(1, n + 1))
            pesos = {r: self.e_otto25[r] * math.exp(x["inclinacao"][r] * soma) for r in REGIOES}
        else:  # TDM-1: repartição pela população
            pesos = {
                r: self.e_otto25[r]
                * (estado.valor("populacao", r) / pop25[r])
                / (pop_br / pop25["BR"])
                for r in REGIOES
            }
        total_pesos = sum(pesos.values())
        diesel_regiao = self._diesel_por_regiao(ano)
        e_br25 = sum(self.e_otto25.values())

        linhas, tot = [], {"gasolina_c": 0.0, "etanol_hidratado": 0.0, "diesel_b": 0.0}
        e_hid_br = e_flex_br = 0.0
        for r in REGIOES:
            c = self.cal["regioes"][r]
            pg = estado.valor("preco_consumidor", r, "gasolina_c")
            pe = estado.valor("preco_consumidor", r, "etanol_hidratado")
            pdb = estado.valor("preco_consumidor", r, "diesel_b")
            fd = fd_br * c["intensidade_etanol_dedicado"]
            s_ant = estado.valor(
                "participacao_etanol_flex",
                r,
                ano=ano - 1,
                padrao=c["participacao_flex_ano_anterior"],
            )
            s = logit_flex(c["constante_logit"], gama, pg, pe, m, inercia, s_ant)  # TDM-2
            custo = custo_otto(s, f, pg, pe, m, fd)  # TDM-3
            dev_otto_ant = estado.valor("transporte_desvio", r, "otto", ano=ano - 1, padrao=0.0)
            dev_otto = (
                po["lambda"] * dev_otto_ant
                + po["renda"] * ln_renda_pc
                + po["custo"] * math.log(custo * efic / self.custo25[r])
            )  # TDM-4, por km: carro mais eficiente roda mais (efeito rebote)
            e_otto = e_br25 * ind_frota * efic * pesos[r] / total_pesos * math.exp(dev_otto)
            e_hid = (fd + f * s) * e_otto  # TDM-5
            vol = {
                "gasolina_c": (e_otto - e_hid) / tep_por_m3_gasolina_c(m),
                "etanol_hidratado": e_hid / TEP_M3["etanol_hidratado"],
            }
            dev_d_ant = estado.valor("transporte_desvio", r, "diesel", ano=ano - 1, padrao=0.0)
            dev_d = (
                pd_["lambda"] * dev_d_ant
                + pd_["pib"] * ln_renda
                + pd_["preco"] * math.log(pdb / c["preco_diesel_b"])
            )  # TDM-6
            if self.frete:
                dev_p = self._ln_preco_diesel(estado, ano, r, pdb)
                linhas.append(self.linha("transporte_desvio", r, dev_p, "diesel_preco"))
                dev_d = dev_frete + dev_p
            vol["diesel_b"] = c["volume_diesel_b"] * diesel_regiao[r] * ref_diesel * math.exp(dev_d)
            for setor, v in vol.items():
                linhas.append(self.linha("transporte_volume", r, v, setor))
                tot[setor] += v
            linhas += [
                self.linha("participacao_etanol_flex", r, s),
                self.linha("transporte_desvio", r, dev_otto, "otto"),
                self.linha("transporte_desvio", r, dev_d, "diesel"),
            ]
            linhas += self._consumo(r, vol, m, b)
            e_hid_br += f * s * e_otto
            e_flex_br += f * e_otto
        for setor, v in tot.items():
            linhas.append(self.linha("transporte_volume", "BR", v, setor))
        linhas.append(self.linha("participacao_etanol_flex", "BR", e_hid_br / e_flex_br))
        linhas += self._consumo("BR", tot, m, b)
        anidro = tot["gasolina_c"] * m
        outros = estado.valor("etanol_outros_usos", "BR")
        linhas += [  # TDM-7
            self.linha("etanol_demanda", "BR", tot["etanol_hidratado"], "etanol_hidratado"),
            self.linha("etanol_demanda", "BR", anidro, "etanol_anidro"),
            self.linha("etanol_demanda", "BR", outros, "outros"),
            self.linha("etanol_demanda", "BR", tot["etanol_hidratado"] + anidro + outros, "total"),
        ]
        return pd.DataFrame(linhas)

    def _consumo(self, regiao: str, vol: dict, m: float, b: float) -> list[dict]:
        """Consumo rodoviário na base do BEN (10³ tep), por fonte."""
        fb = self.cal["fatores_ben"]
        return [
            self.linha(
                "transporte_consumo",
                regiao,
                vol["gasolina_c"] * (1 - m) * TEP_M3["gasolina_a"] * fb["gasolina_a"],
                "gasolina_a",
            ),
            self.linha(
                "transporte_consumo",
                regiao,
                vol["gasolina_c"] * m * TEP_M3["etanol_anidro"] * fb["etanol"],
                "etanol_anidro",
            ),
            self.linha(
                "transporte_consumo",
                regiao,
                vol["etanol_hidratado"] * TEP_M3["etanol_hidratado"] * fb["etanol"],
                "etanol_hidratado",
            ),
            self.linha(
                "transporte_consumo",
                regiao,
                vol["diesel_b"] * (1 - b) * TEP_M3["diesel_a"] * fb["diesel_a"],
                "diesel_a",
            ),
            self.linha(
                "transporte_consumo",
                regiao,
                vol["diesel_b"] * b * TEP_M3["biodiesel"] * fb["biodiesel"],
                "biodiesel",
            ),
        ]


class MercadoEtanol(Modulo):
    """Fecha o mercado de etanol: o preço iguala a oferta à demanda (ETN-1)."""

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        demanda = estado.valor("etanol_demanda", "BR", "total")
        oferta_ref = self.cal["demanda_etanol_ano_base"] * estado.valor(
            "referencia_transporte", "BR", "etanol"
        )
        p = preco_etanol_mercado(
            self.cal["preco_etanol_ano_base"],
            demanda,
            oferta_ref,
            self.par["etanol"]["elasticidade_oferta"],
        )
        return pd.DataFrame(
            [
                self.linha("preco_etanol", "BR", p),
                self.linha("etanol_oferta_referencia", "BR", oferta_ref),
            ]
        )


class OfertaEtanol(Modulo):
    """Mercado de etanol na fase 5: a oferta segue o preço, e não uma trajetória (ETN-2 a ETN-4).

    P(t) = P_lp · (D(t) / S(t))^(1/ε)                       preço que fecha o mercado (ETN-2)
    S(t) = S(t−1) · (P(t−1) / P_lp)^φ                      oferta ao preço de longo prazo (ETN-3)
    cana(t) = min(parcela da cana em t−1, limite / produção(t)) · produção(t)          (ETN-4)
    """

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.et = yaml.safe_load((self.raiz / self.p["calibracao_etanol"]).read_text("utf-8"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        c, p_lp = self.et, self.et["preco_longo_prazo"]
        demanda = estado.valor("etanol_demanda", "BR", "total")
        if ano in c["oferta_referencia"]:  # ano base e o ano em curso, medidos
            oferta = c["oferta_referencia"][ano]
        else:
            antes = estado.valor("preco_etanol", "BR", ano=ano - 1) / p_lp
            oferta = estado.valor("etanol_oferta_referencia", "BR", ano=ano - 1)
            oferta *= antes ** c["ajuste_oferta"]
        p = preco_etanol_mercado(p_lp, demanda, oferta, self.par["etanol"]["elasticidade_oferta"])

        d25 = self.cal["demanda_etanol_ano_base"]
        producao = c["producao_ano_base"] + demanda - d25
        parcela = c["cana_ano_base"] / c["producao_ano_base"]
        if estado.tem("etanol_producao", "BR", "cana", ano=ano - 1):
            parcela = estado.valor("etanol_producao", "BR", "cana", ano=ano - 1) / estado.valor(
                "etanol_producao", "BR", "total", ano=ano - 1
            )
        cana = min(parcela, c["cana_limite"] / producao) * producao
        return pd.DataFrame(
            [
                self.linha("preco_etanol", "BR", p),
                self.linha("etanol_oferta_referencia", "BR", oferta),
                self.linha("etanol_producao", "BR", cana, "cana"),
                self.linha("etanol_producao", "BR", producao - cana, "milho"),
                self.linha("etanol_producao", "BR", producao, "total"),
                self.linha(
                    "etanol_cana_razao", "BR", (cana / c["cana_ano_base"]) / (demanda / d25)
                ),
            ]
        )


class BalancoDerivados(Modulo):
    """Importação e exportação de gasolina A e diesel A pela variação da demanda (BAL-1)."""

    FLUXOS = {"gasolina_a": "gasolina_a", "diesel_a": "oleo_diesel"}

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.iem = yaml.safe_load((self.raiz / self.p["calibracao_iem"]).read_text("utf-8"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        c = self.cal
        m, b = estado.valor("mistura_anidro", "BR"), estado.valor("mistura_biodiesel", "BR")
        gc = estado.valor("transporte_volume", "BR", "gasolina_c")
        db = estado.valor("transporte_volume", "BR", "diesel_b")
        gc25 = sum(c["regioes"][r]["volume_gasolina_c"] for r in REGIOES)
        db25 = sum(c["regioes"][r]["volume_diesel_b"] for r in REGIOES)
        demanda = {
            "gasolina_a": (gc * (1 - m), gc25 * (1 - c["mistura_anidro_ano_base"])),
            "diesel_a": (db * (1 - b), db25 * (1 - c["mistura_biodiesel_ano_base"])),
        }
        dias = 366 if calendar.isleap(ano) else 365
        linhas = []
        for produto, fluxo in self.FLUXOS.items():
            atual, base = demanda[produto]
            delta = (atual - base) * BBL_POR_M3 / dias  # mil bbl/d
            imp25 = self.iem["derivados"][f"{fluxo}_importacao"]["volume_ano_base"]
            exp25 = self.iem["derivados"][f"{fluxo}_exportacao"]["volume_ano_base"]
            liquido = imp25 + delta
            linhas += [
                self.linha("comercio_volume", "BR", max(liquido, 0.0), f"{fluxo}_importacao"),
                self.linha(
                    "comercio_volume", "BR", exp25 + max(-liquido, 0.0), f"{fluxo}_exportacao"
                ),
            ]
        return pd.DataFrame(linhas)
