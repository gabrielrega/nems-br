"""EPM-BR: emissões de gases de efeito estufa da produção e do uso de energia (fase 5).

Como o Emissions Policy Module do NEMS, multiplica o consumo de cada combustível por um fator de
emissão. Roda no fim da iteração e não devolve nada aos outros módulos.

    E_sf(t) = Σ_g coef_sfg · X_sf(t)                                             (EMI-1 a EMI-6)

X é a variável do modelo que move a emissão: o consumo do setor, a geração térmica do despacho, a
carga das refinarias ou a produção de petróleo. O coef já traz o fator do IPCC, o GWP e a composição
do BEN no ano base. O CO2 da biomassa não conta. O coque da siderurgia, que o inventário trata como
processo industrial, sai em linha própria, fora do total. Equações em docs/rastreabilidade/epm.md.
"""

from __future__ import annotations

from collections import defaultdict

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

HORAS = 8760
FORA_DO_TOTAL = "coque_siderurgia"


class Emissoes(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        cal = self.cal
        setor, fonte, gas = defaultdict(float), defaultdict(float), defaultdict(float)
        b25 = cal["mistura_biodiesel_ano_base"]
        mistura = (1 - estado.valor("mistura_biodiesel", "BR")) / (1 - b25)

        def somar(s: str, f: str, emissao: dict[str, float]) -> None:
            setor[s] += sum(emissao.values())
            if s == FORA_DO_TOTAL:
                return
            fonte[f] += sum(emissao.values())
            if f != "fugitivas":
                for g, v in emissao.items():
                    gas[g] += v

        com_gas, co2_h2 = 1.0, 0.0
        if "hidrogenio_producao" in self.contrato.le:  # HID-5: a eletrólise não queima gás
            rotas = ("existente", "smr", "smr_ccs", "eletrolise")
            h2 = {r: estado.valor("hidrogenio_producao", "BR", r) for r in rotas}
            com_gas = 1 - h2["eletrolise"] / sum(h2.values())
        for i in cal["itens"]:
            x = estado.valor(i["variavel"], "BR", i["chave"])
            if i["variavel"] == "refino_carga":  # EMI-5
                x *= com_gas
                co2_h2 += i["coef"]["co2"] * x
            if i.get("mistura"):  # diesel puro de um grupo que inclui o biodiesel
                x *= mistura
            x **= i.get("expoente", 1.0)
            somar(i["setor"], i["fonte"], {g: c * x for g, c in i["coef"].items()})
        iso = cal["isolados"]
        indice = iso["indice"][min(ano, max(iso["indice"]))]
        emissao = {g: v * indice for g, v in iso["emissao"].items()}
        somar("eletrico_isolados", "oleo_diesel", emissao)

        coque = setor[FORA_DO_TOTAL]
        setor["total"] = sum(v for s, v in setor.items() if s != FORA_DO_TOTAL)
        setor["total_com_coque"] = setor["total"] + coque
        fonte["total"] = sum(fonte.values())
        geracao = sum(
            estado.valor("eletricidade_geracao", "BR", g)
            for g in ("hidro", "termica", "eolica", "solar")
        )
        populacao = estado.valor("populacao", "BR")
        linhas = [self.linha("emissoes", "BR", v, s) for s, v in setor.items()]
        linhas += [self.linha("emissoes_fonte", "BR", v, f) for f, v in fonte.items()]
        linhas += [self.linha("emissoes_gas", "BR", v, g) for g, v in gas.items()]
        linhas += [
            self.linha("emissoes_habitante", "BR", setor["total"] / populacao),
            # milhões de t / (MWmed × 8760 h) = 10^9 kg / MWh
            self.linha(
                "emissoes_eletricidade", "BR", setor["eletrico_sin"] * 1e9 / (geracao * HORAS)
            ),
            self.linha(
                "emissoes_pib",
                "BR",
                setor["total"] / cal["total_ano_base"] / estado.valor("pib_indice", "BR"),
            ),
        ]
        if "emissoes_hidrogenio" in self.contrato.grava:
            linhas.append(self.linha("emissoes_hidrogenio", "BR", co2_h2))
        return pd.DataFrame(linhas)
