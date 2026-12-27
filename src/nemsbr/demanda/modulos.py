"""Demandas setoriais de energia (fase 4, etapa 2): análogos do RDM, CDM e IDM do NEMS.

Três módulos:

- `Atividade` (DEM-1, DEM-2, DEM-11, DEM-12): PIB do cenário, índices de atividade que movem as
  demandas e estoques dos edifícios (eletrodomésticos e área comercial).
- `DemandaSetorial` (DEM-3 a DEM-5): consumo por setor e grupo de fontes,

      D[s,g,t] = D[s,g,2025] · escala_s(t) · A_s(t)^ε[s,g] · exp(τ[s,g,t]) · Π_k R_k^η[s,g,k]

  com escala = domicílios no residencial (como o RDM, que parte do número de domicílios; GLP e
  lenha, que cozinham, seguem a população) e
  A_s o índice da atividade do setor; τ é a tendência autônoma calibrada no PDE 2035, o papel
  do TPC no IDM. No setor energético, A é a atividade da oferta que consome a energia
  (refino, E&P, etanol de cana), lida no barramento; o gás das plataformas segue o consumo
  próprio do E&P, e o resto do gás, o refino (DEM-17). Na indústria, A é a média dos índices de
  produção dos segmentos, pesada pelo consumo de cada um no grupo de fontes no ano base, e o
  consumo por segmento também sai (DEM-10). Na eletricidade residencial e na comercial entra
  ainda E_t^θ, com E o estoque de eletrodomésticos por domicílio ou a área construída.
  R_k é a razão entre o preço do energético k e o da rodada de referência, com defasagem
  distribuída (DEM-9, etapa 3).
- `Consolidacao` (DEM-6 a DEM-8): soma por fonte e liga as demandas à oferta: índice da
  carga do SIN (EMM-BR), índice da demanda de gás (NGMM-BR) e índice do GLP (LFMM-BR).

Equações em docs/rastreabilidade/demandas.md. Calibração em scripts/calibrar_demandas.py.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nemsbr.demanda import edificios
from nemsbr.demanda.segmentos import INDICES, atividade_do_grupo
from nucleo.modulo import Modulo, VisaoEstado

ATIVIDADES_SETORIAIS = ["agropecuaria", "servicos", "transformacao", "extrativa"]


def _carregar(modulo: Modulo) -> None:
    modulo.cal = yaml.safe_load((modulo.raiz / modulo.p["calibracao"]).read_text("utf-8"))
    modulo.ano_base = int(modulo.cal["ano_base"])


def _por_ano(serie: list[float], ano_base: int, ano: int) -> float:
    i = min(max(ano - ano_base, 0), len(serie) - 1)
    return float(serie[i])


class Atividade(Modulo):
    """PIB do cenário (DEM-1) e índices de atividade (DEM-2).

    Entrada `pib_delta`: diferença de crescimento do PIB em relação à referência, em pontos
    percentuais ao ano a partir de 2026 (padrão 0).
    """

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.delta = float(self.entradas.get("pib_delta", 0) or 0) / 100
        self.estoques = edificios.Projecao(self.cal["edificios"], self.ano_base)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        a = self.cal["atividade"]
        pib = estado.valor("pib_referencia", "BR") * (1 + self.delta) ** (ano - self.ano_base)
        pop = estado.valor("populacao", "BR") / a["populacao_ano_base"]
        hab = estado.valor("habitantes_por_domicilio", "BR")
        ind = {
            "pib": pib,
            "pib_per_capita": pib / pop,
            "domicilios": pop * a["habitantes_por_domicilio_ano_base"] / hab,
            "populacao": pop,
        }
        for s in ATIVIDADES_SETORIAIS + INDICES:
            ind[s] = pib * estado.valor("atividade_relativa", "BR", s)
        ind |= self.estoques.rodar(ano, ind["domicilios"], ind["pib_per_capita"], ind["servicos"])
        linhas = [self.linha("pib_indice", "BR", pib)]
        linhas += [self.linha("atividade_indice", "BR", v, s) for s, v in ind.items()]
        return pd.DataFrame(linhas)


class DemandaSetorial(Modulo):
    """Consumo por setor e grupo de fontes (DEM-3 a DEM-5). Parâmetro `setores`: lista."""

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.setores = list(self.p["setores"])
        faltam = [s for s in self.setores if s not in self.cal["setores"]]
        if faltam:
            raise ValueError(f"{self.nome}: setores sem calibração: {faltam}")

    @staticmethod
    def _recente(estado: VisaoEstado, variavel: str, setor: str, base: float) -> float:
        """Valor do ano em curso; na primeira passada do ano (o módulo da oferta ainda não
        rodou), o do ano anterior; antes do primeiro ano simulado, o do ano base."""
        for a in (estado.ano, estado.ano - 1):
            if estado.tem(variavel, "BR", setor, ano=a):
                return estado.valor(variavel, "BR", setor, ano=a)
        return base

    def _oferta(self, estado: VisaoEstado, nome: str) -> float:
        """Atividade da oferta (setor energético, DEM-5), índice 2025 = 1."""
        e = self.cal["energetico"]
        if nome == "refino":
            base = e["carga_refino_ano_base"]
            carga = sum(
                self._recente(estado, "refino_carga", r, e["carga_refino_por_refinaria"][r])
                for r in e["refinarias"]
            )
            return carga / base
        if nome == "ep":
            base = e["producao_petroleo_ano_base"]
            return self._recente(estado, "producao_petroleo", "total", base) / base
        if nome == "etanol_cana":  # demanda de etanol × etanol de cana por unidade de demanda
            base = e["etanol_ano_base"]
            demanda = self._recente(estado, "etanol_demanda", "total", base) / base
            return demanda * self._recente(estado, "etanol_cana_razao", "total", 1.0)
        if nome == "plataformas":  # DEM-17: gás usado no E&P
            if "gas_destino" in self.contrato.le:
                base = e["consumo_proprio_ano_base"]
                return self._recente(estado, "gas_destino", "consumo_proprio", base) / base
            return self._oferta(estado, "ep") ** e["elasticidade_plataformas"]
        if nome == "energetico_composto":
            return sum(p * self._oferta(estado, k) for k, p in e["pesos_composto"].items())
        return estado.valor("atividade_indice", "BR", nome)

    def _ln_razao_preco(self, estado: VisaoEstado, chave: str) -> float:
        """DEM-9: Σ_i w_i · ln(P(t−i) / P_ref(t−i)); anos sem preço ou sem referência contam 0."""
        if chave.startswith("eletricidade_"):  # tarifa por classe (EFP-BR)
            var, setor = "eletricidade_tarifa", chave.removeprefix("eletricidade_")
        else:
            var, setor = "preco_energia", chave
        if var not in self.contrato.le:
            return 0.0
        tot = 0.0
        for i, w in enumerate(self.cal["defasagem_preco"]):
            a = estado.ano - i
            if estado.tem(var, "BR", setor, ano=a) and estado.tem(
                f"{var}_referencia", "BR", setor, ano=a
            ):
                tot += w * math.log(
                    estado.valor(var, "BR", setor, ano=a)
                    / estado.valor(f"{var}_referencia", "BR", setor, ano=a)
                )
        return tot

    def _solar(self, estado: VisaoEstado, c: dict, ano: int) -> float:
        """DEM-16. Capacidade do RFM-BR, se ele estiver na rodada, ou do cadastro da ANEEL."""

        def mw(a: int) -> float:
            no_estado = "geracao_distribuida" in self.contrato.le and a > self.ano_base
            if no_estado and estado.tem("geracao_distribuida", "BR", "capacidade", ano=a):
                return estado.valor("geracao_distribuida", "BR", "capacidade", ano=a)
            if a in c["mw"]:
                return c["mw"][a]
            return mw(a - 1)  # na primeira passada do ano, o RFM-BR ainda não rodou

        return edificios.solar_propria(c, mw(ano - 1), mw(ano))

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        linhas = []
        cache: dict[str, float] = {}
        veiculos = "eletricidade_veiculos" in self.contrato.le
        gas_plataformas = 0.0
        for s in self.setores:
            cfg = self.cal["setores"][s]
            total = 0.0
            por_segmento: dict[str, float] = {}
            for g, c in cfg["grupos"].items():
                nome = c.get("escala", cfg.get("escala"))  # a do grupo, se houver, ou a do setor
                escala = estado.valor("atividade_indice", "BR", nome) if nome else 1.0
                if s == "setor_energetico":
                    a = self._oferta(estado, c["atividade"])
                else:
                    a = atividade_do_grupo(
                        c["atividade"], lambda k: estado.valor("atividade_indice", "BR", k)
                    )
                tau = _por_ano(c["tendencia"], self.ano_base, ano)
                preco = 0.0
                for k, eta in (c.get("precos") or {}).items():
                    if k not in cache:
                        cache[k] = self._ln_razao_preco(estado, k)
                    preco += eta * cache[k]
                solar = c.get("solar")
                medido = c["base"] - (self._solar(estado, solar, self.ano_base) if solar else 0.0)
                medido -= c.get("plataformas", 0.0)
                d = medido * escala * a ** c["elasticidade"] * math.exp(tau + preco)
                if c.get("estoque"):
                    e = estado.valor("atividade_indice", "BR", c["estoque"]["indice"])
                    d *= e ** c["estoque"]["elasticidade"]
                if c.get("calor"):
                    d *= edificios.efeito_do_calor(c["calor"], ano, self.ano_base)
                if solar:
                    d += self._solar(estado, solar, ano)
                if "plataformas" in c:
                    gas_plataformas = c["plataformas"] * self._oferta(estado, "plataformas")
                    d += gas_plataformas
                if veiculos and (s, g) == ("transportes_complemento", "eletricidade"):
                    # DEM-13: trens e metrôs com a atividade, sem a tendência; carros, da frota
                    carros25 = self.p["eletricidade_carros_ano_base"]
                    carros = self._recente(estado, "eletricidade_veiculos", "total", carros25)
                    d = (c["base"] - carros25) * a ** c["elasticidade"] + carros
                linhas.append(self.linha(f"demanda_{s}", "BR", d, g))
                total += d
                if isinstance(c["atividade"], dict):  # DEM-10: reparte pelo peso × produção
                    for k, w in c["atividade"].items():
                        parte = d * w * estado.valor("atividade_indice", "BR", k) / a
                        por_segmento[k] = por_segmento.get(k, 0.0) + parte
            linhas.append(self.linha(f"demanda_{s}", "BR", total, "total"))
            linhas += [
                self.linha(f"demanda_{s}_segmento", "BR", v, k) for k, v in por_segmento.items()
            ]
        if "gas_plataformas" in self.contrato.grava:
            linhas.append(self.linha("gas_plataformas", "BR", gas_plataformas))
        return pd.DataFrame(linhas)


class Consolidacao(Modulo):
    """Consumo por fonte (DEM-6) e ligações com a oferta (DEM-7 a DEM-8 e REF-10)."""

    def preparar(self, anos: list[int]) -> None:
        _carregar(self)
        self.derivados, self.ano_derivados = {}, 0
        if "calibracao_refino" in self.p:
            cal = yaml.safe_load((self.raiz / self.p["calibracao_refino"]).read_text("utf-8"))
            self.derivados, self.ano_derivados = cal["derivados"], cal["ano_base"]

    def _indice_termico(self, estado: VisaoEstado) -> float:
        """Geração a gás do EMM-BR / a de 2025. Na primeira passada do ano, o despacho ainda
        não rodou: usa o ano anterior. Sem o EMM no contrato, o índice do PDE."""
        lig = self.cal["ligacoes"]
        if "eletricidade_geracao" not in self.contrato.le:
            serie = lig["gas_indice_termico_pde"]
            return serie[min(estado.ano, max(serie))]
        for a in (estado.ano, estado.ano - 1):
            if estado.tem("eletricidade_geracao", "BR", "gas", ano=a):
                return (
                    estado.valor("eletricidade_geracao", "BR", "gas", ano=a)
                    / lig["geracao_gas_ano_base"]
                )
        return 1.0

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        por_fonte: dict[str, float] = {}
        for s, cfg in self.cal["setores"].items():
            for g in cfg["grupos"]:
                por_fonte[g] = por_fonte.get(g, 0.0) + estado.valor(f"demanda_{s}", "BR", g)
        linhas = [self.linha("demanda_final_fonte", "BR", v, g) for g, v in por_fonte.items()]
        linhas.append(self.linha("demanda_final_fonte", "BR", sum(por_fonte.values()), "total"))

        lig = self.cal["ligacoes"]
        # DEM-7: carga do SIN
        razao = lig["razao_carga_consumo"][min(ano, max(lig["razao_carga_consumo"]))]
        # HID-4: gás e eletricidade do hidrogênio, da passada anterior
        h2 = {"hidrogenio_gas": 0.0, "hidrogenio_eletricidade": 0.0}
        if "hidrogenio_gas" in self.contrato.le:
            h2 = {k: DemandaSetorial._recente(estado, k, "total", 0.0) for k in h2}
        eletricidade = por_fonte["eletricidade"] + h2["hidrogenio_eletricidade"]
        ic = eletricidade / lig["eletricidade_consumo_ano_base"] * razao
        linhas.append(self.linha("eletricidade_indice_carga", "BR", ic))
        # DEM-8: gás (não térmico deste módulo; térmico da geração a gás do EMM-BR) e GLP
        # o gás das plataformas não passa pelo mercado (DEM-17)
        plataformas = lig.get("gas_plataformas_ano_base", 0.0)
        do_mercado = por_fonte["gas_natural"] - estado.valor("gas_plataformas", "BR")
        nao_termico = (
            lig["gas_nao_termico_ano_base"]
            * do_mercado
            / (lig["gas_consumo_final_ano_base"] - plataformas)
        )
        gas = nao_termico + lig["gas_termico_ano_base"] * self._indice_termico(estado)
        gas += h2["hidrogenio_gas"]
        linhas.append(
            self.linha("gas_indice_demanda", "BR", gas / lig["gas_demanda_mercado_ano_base"])
        )
        linhas.append(
            self.linha(
                "derivados_indice_demanda",
                "BR",
                por_fonte["glp"] / lig["glp_consumo_ano_base"],
                "glp",
            )
        )
        # REF-10: derivados fora do transporte e das demandas setoriais (fase 5)
        for p, x in self.derivados.items():
            ind = 1.0
            if ano > self.ano_derivados:
                pib = estado.valor("pib_indice", "BR")
                ind = x["nivel"] * pib ** x["elasticidade_pib"]
            linhas.append(self.linha("derivados_indice_demanda", "BR", ind, p))
        return pd.DataFrame(linhas)
