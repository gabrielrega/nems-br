"""O Brasil do NEMS-BR como região do WEPS e o total do mundo (BAL-W3 a BAL-W9).

Roda no fim da iteração. Leva as demandas, a geração, o carvão e as emissões do NEMS-BR às
definições do IEO2023 (trilhões de Btu pelo poder calorífico superior, agropecuária e refino na
indústria, setor público no comércio, biocombustíveis nos líquidos) e soma com as 15 regiões que o
WHAM da rodada grava. O Brasil da EIA não entra em nenhuma soma.

Onde o mesmo número já existe no WHAM (petróleo e gás), é dele que se parte, para o balanço e o
mercado de petróleo terem o mesmo Brasil.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo.modulo import Modulo, VisaoEstado

from . import REGIOES
from .mundo import GRANDEZAS, TWH, fatores_brasil
from .w3 import PRODUTOS
from .w3_dados import ANO0
from .wham_dados import TBTU_POR_BCFD

TBTU_POR_KTEP = 0.0396832
KTEP_POR_TWH = 85.985
MBD_POR_MIL_M3 = 6.289811 / 365 / 1000
# poder calorífico superior sobre o inferior: o BEN usa o inferior, e a EIA, o superior
PCS_SOLIDOS = 1.05  # carvão, biomassa e biocombustíveis
PCS_DERIVADOS = 1.065
# o do gás sai da conversão do WHAM (1 bilhão de pés³/d) sobre a do BEN (8.800 kcal/m³)
PCS_GAS = TBTU_POR_BCFD / (28.316847 * 365 * 0.88 * TBTU_POR_KTEP)
BCFD_POR_MM3D = 0.0353147
RENDIMENTO = 0.35  # usinas a carvão e a óleo
FATOR_CO2_ROTA = {"kerojet": 63.9, "resid": 80.1}  # kg de CO2 por milhão de Btu, da EIA
PRODUTOS_ROTA = {"kerojet": "querosene_de_aviacao", "resid": "oleo_combustivel"}
HORAS = 8.76e-3  # MW médio → TWh
PREDIOS = ("residencial", "comercial", "publico")
FABRICAS = ("agropecuario", "industrial", "setor_energetico", "nao_energetico")
LIQUIDOS = ("glp", "oleo_diesel", "derivados_petroleo", "nafta", "nao_energeticos_petroleo")
BIOMASSA = ("cana", "lenha")


class RegiaoBrasil(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.fatores = fatores_brasil(self.raiz)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        brasil = self.brasil(estado, ano)
        linhas = [self.linha(v, "BRZ", x, s) for (v, s), x in brasil.items()]
        for v, setores in GRANDEZAS.items():
            for s in setores:
                fora = sum(estado.valor(v, r, s) for r in REGIOES if r != "BRZ")
                linhas.append(self.linha(v, "MUNDO", fora + brasil[v, s], s))
        return pd.DataFrame(linhas)

    def brasil(self, estado: VisaoEstado, ano: int) -> dict[tuple[str, str], float]:
        cal, t = self.cal, ano - ANO0
        f = {k: float(x[t]) for k, x in self.fatores.items() if x.ndim}

        def dem(setores, grupos) -> float:  # 10³ tep
            return sum(
                estado.valor(f"demanda_{s}", "BR", g)
                for s in setores
                for g in grupos
                if estado.tem(f"demanda_{s}", "BR", g)
            )

        # --- eletricidade (BAL-W3): fecha com as perdas; o que falta ao SIN é geração própria ---
        e = cal["eletricidade"]
        final = estado.valor("demanda_final_fonte", "BR", "eletricidade") / KTEP_POR_TWH
        final += estado.valor("hidrogenio_eletricidade", "BR") / KTEP_POR_TWH
        importa, exporta = e["importacao_twh"], e["exportacao_twh"]
        total = final * (1 + e["perdas_por_consumo"]) - importa + exporta
        sin = {
            k: estado.valor("eletricidade_geracao", "BR", k) * HORAS
            for k in ("hidro", "eolica", "solar", "nuclear", "biomassa", "carvao", "gas", "oleo")
        }
        sin["hidro"] -= importa  # a parte paraguaia de Itaipu é geração da região vizinha
        propria = max(total - sum(sin.values()), 0.0)
        parte = {k: propria * w for k, w in cal["geracao_propria"].items()}
        ger = {
            "mundo_carvao": sin["carvao"] + parte["carvao"],
            "mundo_gas": sin["gas"] + parte["gas"],
            "mundo_oleo": sin["oleo"] + parte["oleo"],
            "mundo_nuclear": sin["nuclear"],
            "mundo_hidro": sin["hidro"],
            "mundo_eolica": sin["eolica"],
            "mundo_solar": sin["solar"],
            "mundo_outras": sin["biomassa"] + parte["outras"],
        }

        # --- líquidos (BAL-W4): os do WHAM, mais coque, gás de refinaria e biocombustíveis -------
        wham = {p: estado.valor("weps_wham_demanda", "BRZ", p) for p in PRODUTOS_LIQUIDOS}
        liquidos = sum(v * PRODUTOS[p][1] for p, v in wham.items())
        coque = estado.valor("derivados_demanda", "BR", "coque") * MBD_POR_MIL_M3
        liquidos += coque * PRODUTOS["petcoke_mktd"][1]
        carga = estado.valor("refino_carga", "BR", "total")
        gas_refinaria = cal["gas_refinaria_ktep_por_kbd"] * carga * TBTU_POR_KTEP * PCS_DERIVADOS
        bio = sum(
            estado.valor("transporte_consumo", "BR", c)
            for c in ("etanol_anidro", "etanol_hidratado", "biodiesel")
        )
        liquidos += gas_refinaria + bio * TBTU_POR_KTEP * PCS_SOLIDOS

        # --- gás e carvão -------------------------------------------------------------------------
        # o mercado do WHAM mais o que as plataformas queimam, que a EIA soma ao consumo
        campo = cal["gas_do_campo_por_consumo_proprio"]
        campo *= estado.valor("gas_destino", "BR", "consumo_proprio") * BCFD_POR_MM3D
        gas = (estado.valor("weps_wham_demanda", "BRZ", "natgas") + campo) * TBTU_POR_BCFD
        carvao_usinas = ger["mundo_carvao"] * TWH / RENDIMENTO
        carvao_final = dem(FABRICAS, ["carvao"]) * TBTU_POR_KTEP * PCS_SOLIDOS

        # --- biomassa e calor solar (BAL-W5): sem a lenha das casas, que a EIA não conta ----------
        bio_fabricas = dem(FABRICAS, [*BIOMASSA, "outros"]) * TBTU_POR_KTEP * PCS_SOLIDOS
        bio_predios = dem(("comercial", "publico"), ["outros"]) * TBTU_POR_KTEP * PCS_SOLIDOS
        solar_casas = dem(("residencial",), ["outros"]) * TBTU_POR_KTEP
        bio_usinas = ger["mundo_outras"] * f["bm"]

        usinas = {
            "mundo_nuclear": ger["mundo_nuclear"] * f["nu"],
            "mundo_hidro": ger["mundo_hidro"] * f["he"],
            "mundo_eolica": ger["mundo_eolica"] * f["wn"],
            "mundo_solar": ger["mundo_solar"] * f["sl"],
        }
        fontes = {
            "mundo_liquidos": liquidos,
            "mundo_gas": gas,
            "mundo_carvao": carvao_final + carvao_usinas,
            **usinas,
            "mundo_outras": bio_fabricas + bio_predios + bio_usinas,
        }
        fontes["mundo_solar"] += solar_casas

        # --- setores (BAL-W6): o que resta dos líquidos é transporte; o que resta do gás, usinas --
        def entregue(setores) -> dict[str, float]:
            return {
                "liquidos": dem(setores, LIQUIDOS) * TBTU_POR_KTEP * PCS_DERIVADOS,
                "gas": dem(setores, ["gas_natural"]) * TBTU_POR_KTEP * PCS_GAS,
                "eletricidade": dem(setores, ["eletricidade"]) * TBTU_POR_KTEP,
            }

        predios, fabricas = entregue(PREDIOS), entregue(FABRICAS)
        veiculos = entregue(("transportes_complemento",))
        oleo_usinas = ger["mundo_oleo"] * TWH / RENDIMENTO
        tr_liquidos = liquidos - predios["liquidos"] - fabricas["liquidos"] - oleo_usinas
        gas_usinas = gas - predios["gas"] - fabricas["gas"] - veiculos["gas"]
        setor = {
            "mundo_edificios": sum(predios.values()) + bio_predios + solar_casas,
            "mundo_industria": sum(fabricas.values()) + bio_fabricas + carvao_final,
            "mundo_transportes": tr_liquidos + veiculos["gas"] + veiculos["eletricidade"],
            "mundo_usinas": gas_usinas
            + oleo_usinas
            + carvao_usinas
            + bio_usinas
            + sum(usinas.values()),
            "mundo_nao_especificado": final * KTEP_POR_TWH * TBTU_POR_KTEP
            - sum(x["eletricidade"] for x in (predios, fabricas, veiculos)),
        }

        # --- carvão em toneladas (BAL-W7) ---------------------------------------------------------
        mt = fontes["mundo_carvao"] / f["carvao_mt"]
        imp = mt * cal["carvao_parcela_importada"]
        carvao = {
            "mundo_consumo": mt,
            "mundo_producao": mt - imp,
            "mundo_imp": imp,
            "mundo_exp": 0.0,
        }

        # --- CO2 (BAL-W8): o do EPM-BR, com o coque da siderurgia e as rotas internacionais -------
        coque_aco = estado.valor("emissoes", "BR", "coque_siderurgia")
        rota = 0.0
        for p, nome in PRODUTOS_ROTA.items():
            nacional = estado.valor("derivados_demanda", "BR", nome) * MBD_POR_MIL_M3
            rota += max(wham[p] - nacional, 0.0) * PRODUTOS[p][1] * FATOR_CO2_ROTA[p] / 1000
        co2 = {
            "mundo_gas": estado.valor("emissoes_fonte", "BR", "gas_natural"),
            "mundo_carvao": estado.valor("emissoes_fonte", "BR", "carvao") + coque_aco,
        }
        co2["mundo_petroleo"] = (
            estado.valor("emissoes_gas", "BR", "co2") + coque_aco - sum(co2.values()) + rota
        )

        out = {("weps_mundo_consumo", k): v for k, v in fontes.items()}
        out |= {("weps_mundo_setor", k): v for k, v in setor.items()}
        out |= {("weps_mundo_geracao", k): v for k, v in ger.items()}
        out |= {("weps_mundo_carvao", k): v for k, v in carvao.items()}
        out |= {("weps_mundo_emissoes", k): v for k, v in co2.items()}
        out["weps_mundo_eletricidade", "total"] = final
        # BAL-W9: o nível da EIA em 2025, em dólares por paridade, e o crescimento do NEMS-BR
        pib = float(self.fatores["pib_2025"]) * estado.valor("pib_indice", "BR")
        out["weps_mundo_pib", "total"] = pib
        out["weps_mundo_populacao", "total"] = estado.valor("populacao", "BR")
        return out


PRODUTOS_LIQUIDOS = [p for p in PRODUTOS if p not in ("natgas", "petcoke_mktd")]
