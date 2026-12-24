"""RFM-BR: geração distribuída, custo e recurso das renováveis (fase 5).

No NEMS, o Renewable Fuels Module entrega ao EMM a oferta de cada renovável: quanto recurso existe
em cada região, com degraus de custo, e o custo que cai com o aprendizado. A geração distribuída sai
dos módulos de demanda, por difusão conforme o retorno. O RFM-BR junta as três coisas:

- RFM-1, geração distribuída: difusão de Bass com mercado que responde ao retorno (4MD da EPE).
      N(t) = N(t−1) + (p + q·N(t−1)/M(t)) · (M(t) − N(t−1))
      M(t) = MP · E(t)/E(2025) · exp(−s·T(t))
      T(t) = T_2025 · custo(t)/custo(2025) · tarifa(2025)/tarifa(t−1) · fio(2025)/fio(t)
  MP é a potência que geraria o consumo E de quem tem onde instalar. T é o tempo de retorno, em
  anos. A tarifa é a residencial do modelo no ano anterior; fio é a parcela da conta que o sistema
  economiza com a cobrança gradual da rede (Lei 14.300/2022). `p` e `q` vêm do cadastro da ANEEL.
- RFM-2, degraus do recurso de eólica e solar: vão da calibração direto para a ECP.
- RFM-3, custo do investimento em relação ao da calibração da ECP, pelo cenário da entrada
  `custo_renovaveis`. É exógeno: o Brasil segue o preço mundial dos equipamentos. A parte importada
  acompanha o câmbio real da rodada: custo · [1 − m + m · e(t)/e(2025)].
- RFM-4, bagaço: a cana moída segue o etanol de cana e o açúcar do modelo. As usinas atuais mandam
  à rede energia na proporção dela, e a potência nova possível é o que falta para a tecnologia
  de alta pressão:
      cana(t) = cana(2025) · [w · etanol(t)/etanol(2025) + (1 − w) · açúcar(t)/açúcar(2025)]
      potencial(t) = (exportável − exportado hoje) · cana(t) / horas / fator − contratada(t)

O índice da capacidade solar do despacho soma as usinas contratadas à geração distribuída daqui,
esta pela média do ano, que é o que gera energia.
Equações e notas em docs/rastreabilidade/rfm.md.
"""

from __future__ import annotations

import math

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

GD = "geracao_distribuida"


def difundir(n: float, mercado: float, p: float, q: float) -> float:
    """RFM-1: capacidade no fim do ano. Quem já instalou não sai quando o mercado encolhe."""
    return n + (p + q * n / mercado) * max(mercado - n, 0.0)


def fator_fio_b(cobranca: dict, ano: int, peso: float) -> float:
    """Parcela da conta que o sistema economiza, com o fio B cobrado sobre a energia injetada."""
    cobrado = 0.0 if ano < min(cobranca) else cobranca[min(ano, max(cobranca))]
    return 1 - peso * cobrado


def mercado(potencial: float, consumo: float, retorno: float, sensibilidade: float) -> float:
    """MW que o retorno do ano atrai no longo prazo. `consumo`: índice, 2025 = 1."""
    return potencial * consumo * math.exp(-sensibilidade * retorno)


def potencial_bagaco(c: dict, cana: float, ano: int) -> float:
    """RFM-4: MW novos que `cana` (milhões de t) sustenta."""
    mwm = (c["exportavel_por_t"] - c["exportado_por_t"]) * cana / 8.76
    return max(0.0, mwm / c["fator_capacidade"] - _ano(c["contratada"], ano))


def _ano(serie: dict, ano: int) -> float:
    return float(serie[min(ano, max(serie))])


class Renovaveis(Modulo):
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        cenario = str(self.entradas.get("custo_renovaveis") or "conservador")
        if cenario not in self.cal["custo"]:
            raise ValueError(
                f"custo_renovaveis deve ser um de {list(self.cal['custo'])}: {cenario}"
            )
        self.custo = self.cal["custo"][cenario]
        pot = self.cal["geracao_distribuida"]["potencial"]
        nome = str(self.entradas.get("mercado_gd") or "referencia")
        if nome not in pot:
            raise ValueError(f"mercado_gd deve ser um de {list(pot)}: {nome}")
        self.pot = pot[nome]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        gd, sol = self.cal["geracao_distribuida"], self.cal["solar"]
        custo = {f: _ano(s, ano) for f, s in self.custo.items()}
        importada = self.cal["parcela_importada"]
        cambio = estado.valor("cambio", "BR") / self.cal["cambio_ano_base"]
        custo = {f: x * (1 + importada[f] * (cambio - 1)) for f, x in custo.items()}
        base, obs = gd["ano_base"], gd["observado"]
        razao = 1.0
        if estado.tem("eletricidade_tarifa", "BR", "residencial", ano=ano - 1):
            tarifa = estado.valor("eletricidade_tarifa", "BR", "residencial", ano=ano - 1)
            razao = gd["tarifa_ano_base"] / tarifa
        fio = [fator_fio_b(gd["fio_b"], a, gd["peso_fio_b"]) for a in (base, ano)]
        retorno = gd["retorno_ano_base"] * custo["solar"] * razao * fio[0] / fio[1]
        consumo = sum(
            estado.valor(f"demanda_{s}", "BR", "eletricidade") for s in gd["setores_consumo"]
        )
        m = mercado(
            self.pot["mw"], consumo / gd["consumo_ano_base"], retorno, gd["sensibilidade_retorno"]
        )
        ant = obs.get(ano - 1)
        if estado.tem(GD, "BR", "capacidade", ano=ano - 1):
            ant = estado.valor(GD, "BR", "capacidade", ano=ano - 1)
        # o cadastro da ANEEL até o último ano com dado; a difusão depois
        n = obs[ano] if ano in obs else difundir(ant, m, self.pot["p"], self.pot["q"])
        central = _ano(sol["centralizada_contratada"], ano)
        central25 = sol["centralizada_contratada"][base]
        base_solar = central25 + (obs[base - 1] + obs[base]) / 2
        linhas = [self.linha("renovaveis_custo", "BR", v, f) for f, v in custo.items()]
        linhas += [
            self.linha(GD, "BR", n, "capacidade"),
            self.linha(GD, "BR", n - obs[base], "acrescimo"),
            self.linha(GD, "BR", m, "mercado"),
            self.linha("geracao_distribuida_retorno", "BR", retorno),
            self.linha("solar_centralizada_contratada", "BR", central - central25),
            self.linha(
                "eletricidade_indice_capacidade",
                "BR",
                (central + (ant + n) / 2) / base_solar,
                "solar",
            ),
        ]
        b = self.cal["bagaco"]
        etanol = estado.valor("etanol_producao", "BR", "cana") / b["etanol_cana_ano_base"]
        acucar = estado.valor("atividade_indice", "BR", "ind_acucar")
        indice = b["parcela_etanol"] * etanol + (1 - b["parcela_etanol"]) * acucar
        cana = b["cana_ano_base"] * indice
        linhas += [
            self.linha("bagaco", "BR", cana, "bagaco_cana"),
            self.linha("bagaco", "BR", indice, "bagaco_indice"),
            self.linha("bagaco", "BR", potencial_bagaco(b, cana, ano), "bagaco_potencial"),
        ]
        return pd.DataFrame(linhas)
