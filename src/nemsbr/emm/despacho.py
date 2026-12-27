"""EMM-BR: despacho hidrotérmico mensal do SIN por subsistema (fase 4, etapa 1).

Um problema linear por ano, 4 subsistemas × 12 meses (MWmédios; armazenamento em MWmês):

    min  Σ CVU_g·T_sgm + C_def·D_sm + c_R·R_sm + ε·(V_sm + Σ fluxos),  c_R > ε
    s.a. H + Σ_g T + Ren + Bio − R + importação − exportação + D = carga    (ELE-1, dual = CMO)
         E_sm = E_s,m−1 + ENA_sm − H_sm − V_sm,  0 ≤ E ≤ E_max              (ELE-2)
         E_s,12 + F_s ≥ E_s,0,  F_s a 2·C_def                                 (ELE-3)
         H ≤ disp·cap_hidro;  piso_g ≤ T_g ≤ disp·cap_g                      (ELE-4)
         fluxo entre cada subsistema e o SE ≤ limite                         (ELE-5)
         CVU_g = CVU_g,2025 · (1 − w + w · índice do combustível)            (ELE-7)
         Σ_i W_si ≤ E_s,12,  W_si ≤ faixa i;  − Σ v_i·W_si no custo          (ELE-10)
         T_s,gás = Σ_k G_sk + gás novo,  G_sk ≤ parcela k, ao custo k        (ELE-11)

g ∈ {nuclear, carvão, gás, óleo}. Ren = geração mensal de 2025 de eólica e solar × índice de
capacidade; R é o corte (R ≤ Ren). Bio = geração mensal de 2025 da biomassa × índice de
capacidade (cogeração, não despachável). ENA é a afluência bruta vezes a parcela que as usinas
usam (ELE-8). A água que fica no fim do ano tem valor, que cai com o nível do reservatório
(ELE-10), e substitui a ELE-3; esta vale no ano base e quando o armazenamento é o observado. O gás
de cada subsistema tem até quatro custos (ELE-11). O piso de cada grupo térmico é o que rodou fora
da ordem de mérito, em média, nos três últimos anos; no gás, mais 70% da capacidade acrescentada,
até 8.000 MW (térmicas inflexíveis da Lei 14.182/2021); a nuclear opera na base, na
disponibilidade. A carga vem das demandas (fase 4, etapa 2), as capacidades do PDE 2035 e o custo do
combustível dos preços do gás e do óleo (etapa 3). A hidrologia (entrada `hidrologia`) é a `recente`
(padrão: a MLT vezes a razão média entre a afluência e a MLT desde 2013, ELE-9; no ano em curso, o
que o ONS já mediu), a `mlt`, a de `2025` ou um fator sobre a MLT. No teste retroativo ela pode ser
a `realizada` em cada ano, e a entrada `armazenamento: realizado` põe os reservatórios no nível
observado no começo e no fim do ano. Equações e notas em
docs/rastreabilidade/emm.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..otimizacao import resolver_highs
from ..precos.carbono import fatores

SUBSISTEMAS = {"SE": "SIN_SECO", "S": "SIN_S", "NE": "SIN_NE", "N": "SIN_N"}
TERMICAS = ["nuclear", "carvao", "gas", "oleo"]  # despacháveis; a biomassa é fixa
CARVAO_IMPORTADO = {"NE": "SIN_NE", "N": "SIN_N"}  # Pecém I e II e Itaqui; no Sul, é nacional
PESO_COMBUSTIVEL = 0.9  # parcela do combustível no custo variável (ELE-7)
# Térmicas a gás novas inflexíveis da Lei 14.182/2021: até 8.000 MW, com 70% de
# inflexibilidade (ELE-4). Entram na proporção da capacidade a gás acrescentada pelo PDE.
INFLEXIBILIDADE_GAS_NOVA = 0.7
CAPACIDADE_INFLEXIVEL_MAX = 8000.0
MESES = range(1, 13)
EPS = 0.01
HORAS_MES = 8760.0 / 12
VARIAVEIS_NOVAS = ("eolica", "solar", "hidro")  # entram com perfil mensal e podem ser cortadas
GAS_NOVO = ("gas", "gas_retrofit")
CUSTO_CORTE = 1.0  # cortar eólica ou solar custa mais que verter água: o vento não se guarda


def carbono_por_mwh(estado: VisaoEstado, fatores_co2: dict | None) -> dict[str, float]:
    """CO2-3: preço de carbono no custo variável de cada térmica, R$/MWh (vazio sem o módulo)."""
    if not fatores_co2:
        return {}
    custo = estado.valor("carbono_custo", "BR", "eletricidade")
    return {g: custo * f for g, f in fatores_co2["mwh"].items()}


def resolver_despacho(dados: dict, expansao: dict | None = None) -> dict:
    """Despacho de um ano e, com `expansao`, também a capacidade nova (ver `expansao.py`).
    `expansao`: `candidatas` {(s, fonte): custo em R$/MW.ano, minimo em MW, perfil mensal ou None,
    credito (lista de 12)}, `limite` {fonte: MW no SIN}, `requisito` (MW firmes, lista de 12),
    `penalidade` (R$/MW.ano) e, opcional, `degraus` {(s, fonte): [(MW ou None, custo extra em
    R$/MW.ano)]}, em custo crescente.

    `faixas_credito` {fonte: [(MW ou None, [crédito em cada mês])]}, em crédito decrescente, troca o
    crédito único da fonte.

    `dados[s]`: carga, ena, ren, bio (listas de 12), cap_hidro, cap_termica {g: MW},
    piso {g: lista de 12}, e_max, e0, e_fim_min, limite e, se houver, `cvu` {g: custo próprio do
    subsistema}. `dados['_cvu']`, `['_deficit']`,
    `['_disp']`. Devolve geração, armazenamento e CMO por subsistema e mês."""
    import pyomo.environ as pyo

    S = list(SUBSISTEMAS)
    M = list(MESES)
    cvu, cdef, disp = dados["_cvu"], dados["_deficit"], dados["_disp"]
    m = pyo.ConcreteModel()
    m.H = pyo.Var(
        S,
        M,
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, t: (0, disp["hidro"] * dados[s]["cap_hidro"]),
    )
    novas = expansao["candidatas"] if expansao else {}
    m.N = pyo.Var(
        list(novas),
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, f: (novas[s, f]["minimo"], None),
    )

    def nova_gas(m, s):
        return sum(m.N[s, f] for f in GAS_NOVO if (s, f) in novas)

    def nova_energia(m, s, t, fontes):
        return sum(m.N[s, f] * novas[s, f]["perfil"][t - 1] for f in fontes if (s, f) in novas)

    m.T = pyo.Var(
        S,
        TERMICAS,
        M,
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, g, t: (
            min(dados[s]["piso"][g][t - 1], disp["termica"] * dados[s]["cap_termica"][g]),
            None if novas and g == "gas" else disp["termica"] * dados[s]["cap_termica"][g],
        ),
    )
    m.E = pyo.Var(S, M, within=pyo.NonNegativeReals, bounds=lambda m, s, t: (0, dados[s]["e_max"]))
    m.V = pyo.Var(S, M, within=pyo.NonNegativeReals)
    m.R = pyo.Var(
        S,
        M,
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, t: (0, None if novas else dados[s]["ren"][t - 1]),
    )
    m.D = pyo.Var(S, M, within=pyo.NonNegativeReals)
    fora = [s for s in S if s != "SE"]
    m.Fs = pyo.Var(
        fora,
        M,
        within=pyo.NonNegativeReals,  # do subsistema para o SE
        bounds=lambda m, s, t: (0, dados[s]["limite"]),
    )
    m.Fe = pyo.Var(
        fora,
        M,
        within=pyo.NonNegativeReals,  # do SE para o subsistema
        bounds=lambda m, s, t: (0, dados[s]["limite"]),
    )

    def liquido(m, s, t):  # importação líquida
        if s == "SE":
            return sum(m.Fs[r, t] - m.Fe[r, t] for r in fora)
        return m.Fe[s, t] - m.Fs[s, t]

    m.balanco = pyo.Constraint(
        S,
        M,
        rule=lambda m, s, t: (
            m.H[s, t]
            + sum(m.T[s, g, t] for g in TERMICAS)
            + dados[s]["ren"][t - 1]
            + dados[s]["bio"][t - 1]
            + nova_energia(m, s, t, (*VARIAVEIS_NOVAS, "biomassa"))
            - m.R[s, t]
            + liquido(m, s, t)
            + m.D[s, t]
            == dados[s]["carga"][t - 1]
        ),
    )
    m.reservatorio = pyo.Constraint(
        S,
        M,
        rule=lambda m, s, t: (
            m.E[s, t]
            == (dados[s]["e0"] if t == 1 else m.E[s, t - 1])
            + dados[s]["ena"][t - 1]
            - m.H[s, t]
            - m.V[s, t]
        ),
    )
    # a falta no fim do ano custa mais que o déficit: só aparece quando a meta é impossível
    m.F = pyo.Var(S, within=pyo.NonNegativeReals)
    valor_agua = dados.get("_valor_agua") or []
    m.W = pyo.Var(  # ELE-10: a água que fica, em faixas de valor decrescente
        S,
        range(len(valor_agua)),
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, i: (0, valor_agua[i][0] * dados[s]["e_max"]),
    )
    if valor_agua:
        m.fim = pyo.Constraint(
            S, rule=lambda m, s: sum(m.W[s, i] for i in range(len(valor_agua))) <= m.E[s, 12]
        )
    else:
        m.fim = pyo.Constraint(S, rule=lambda m, s: m.E[s, 12] + m.F[s] >= dados[s]["e_fim_min"])
    # ELE-11: o gás em degraus de custo; `cvu["gas"]` fica com a capacidade nova
    passos = {(s, i): d for s in S for i, d in enumerate(dados[s].get("degraus_gas") or [])}
    m.G = pyo.Var(
        list(passos),
        M,
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, i, t: (0, disp["termica"] * passos[s, i][0]),
    )
    com_passos = sorted({s for s, _ in passos})
    m.gas_restante = pyo.Constraint(
        com_passos,
        M,
        rule=lambda m, s, t: sum(m.G[k, t] for k in passos if k[0] == s) <= m.T[s, "gas", t],
    )

    def sem_passo(m, s):  # MW a gás fora dos degraus: a capacidade nova
        mw = dados[s]["cap_termica"]["gas"] - sum(passos[k][0] for k in passos if k[0] == s)
        return max(mw, 0.0) + (nova_gas(m, s) if novas else 0.0)

    m.gas_fora = pyo.Constraint(
        com_passos,
        M,
        rule=lambda m, s, t: (
            m.T[s, "gas", t] - sum(m.G[k, t] for k in passos if k[0] == s)
            <= disp["termica"] * sem_passo(m, s) + 1e-6
        ),
    )
    m.P = pyo.Var(within=pyo.NonNegativeReals)  # potência que falta para o requisito
    degraus = {
        (*k, i): d
        for k, lista in (expansao.get("degraus") or {} if expansao else {}).items()
        for i, d in enumerate(lista)
    }
    m.Q = pyo.Var(  # RFM-2: a capacidade nova enche primeiro os degraus mais baratos do recurso
        list(degraus),
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, f, i: (0, degraus[s, f, i][0]),
    )
    com_degraus = sorted({k[:2] for k in degraus})
    m.recurso = pyo.Constraint(
        com_degraus,
        rule=lambda m, s, f: m.N[s, f] == sum(m.Q[k] for k in degraus if k[:2] == (s, f)),
    )
    # a bateria vale menos quanto mais baterias há: cada faixa tem o seu crédito em cada mês
    faixas = (expansao.get("faixas_credito") or {}) if expansao else {}
    m.B = pyo.Var(
        [(f, i) for f, lista in faixas.items() for i in range(len(lista))],
        within=pyo.NonNegativeReals,
        bounds=lambda m, f, i: (0, faixas[f][i][0]),
    )
    m.faixas = pyo.Constraint(
        list(faixas),
        rule=lambda m, f: (
            sum(m.N[k] for k in novas if k[1] == f) == sum(m.B[f, i] for i in range(len(faixas[f])))
        ),
    )

    def potencia(m, t):
        firme = sum(novas[k]["credito"][t - 1] * m.N[k] for k in novas if k[1] not in faixas)
        return firme + sum(
            c[t - 1] * m.B[f, i] for f, lista in faixas.items() for i, (_, c) in enumerate(lista)
        )

    if expansao:
        m.gas_novo = pyo.Constraint(
            S,
            M,
            rule=lambda m, s, t: (
                m.T[s, "gas", t]
                <= disp["termica"] * (dados[s]["cap_termica"]["gas"] + nova_gas(m, s))
            ),
        )
        m.corte = pyo.Constraint(
            S,
            M,
            rule=lambda m, s, t: (
                m.R[s, t] <= dados[s]["ren"][t - 1] + nova_energia(m, s, t, VARIAVEIS_NOVAS)
            ),
        )
        fontes = list(expansao["limite"])
        m.limite = pyo.Constraint(
            fontes,
            rule=lambda m, f: sum(m.N[k] for k in novas if k[1] == f) <= expansao["limite"][f],
        )
        m.potencia = pyo.Constraint(
            M,
            rule=lambda m, t: potencia(m, t) + m.P >= expansao["requisito"][t - 1],
        )
    m.custo = pyo.Objective(
        expr=(
            sum(
                dados[s].get("cvu", {}).get(g, cvu.get(g, 0.0)) * m.T[s, g, t]
                for s in S
                for g in TERMICAS
                for t in M
            )
            + sum((passos[k][1] - cvu.get("gas", 0.0)) * m.G[k, t] for k in passos for t in M)
            - sum(valor_agua[i][1] * m.W[s, i] for s in S for i in range(len(valor_agua)))
            + sum(2 * cdef * m.F[s] for s in S)
            + sum(
                cdef * m.D[s, t] + EPS * m.V[s, t] + CUSTO_CORTE * m.R[s, t] for s in S for t in M
            )
            + sum(EPS * (m.Fs[r, t] + m.Fe[r, t]) for r in fora for t in M)
            # a energia está em MWmédio por mês: R$/MW.ano dividido pelas horas do mês
            + sum(novas[k]["custo"] / HORAS_MES * m.N[k] for k in novas)
            + sum(degraus[k][1] / HORAS_MES * m.Q[k] for k in degraus)
            + (expansao["penalidade"] / HORAS_MES * m.P if expansao else 0.0)
        )
    )
    val, dual = resolver_highs(m)

    def v(x):
        return val.get(x.name, 0.0)

    out = {}
    if expansao:
        out["_novas"] = {k: v(m.N[k]) for k in novas}
        out["_falta_potencia"] = v(m.P)
        out["_preco_potencia"] = sum(dual.get(m.potencia[t].name, 0.0) for t in M) * HORAS_MES
    for s in S:
        out[s] = {
            "hidro": [v(m.H[s, t]) for t in M],
            "termica": {g: [v(m.T[s, g, t]) for t in M] for g in TERMICAS},
            "ren_corte": [v(m.R[s, t]) for t in M],
            "deficit": [v(m.D[s, t]) for t in M],
            "vertimento": [v(m.V[s, t]) for t in M],
            "armazenamento": [v(m.E[s, t]) for t in M],
            "importacao": [0.0 for _ in M],
            "cmo": [dual.get(m.balanco[s, t].name, 0.0) for t in M],
        }
        for i, t in enumerate(M):
            if s == "SE":
                out[s]["importacao"][i] = sum(v(m.Fs[r, t]) - v(m.Fe[r, t]) for r in fora)
            else:
                out[s]["importacao"][i] = v(m.Fe[s, t]) - v(m.Fs[s, t])
    return out


class Despacho(Modulo):
    fatores_co2: dict | None = None  # só nas rodadas com preço de carbono

    def preparar(self, anos: list[int]) -> None:
        self.configurar(yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8")))
        self.fatores_co2 = fatores(self)
        if "calibracao_expansao" in self.p:
            self.cal_novas = yaml.safe_load(
                (self.raiz / self.p["calibracao_expansao"]).read_text("utf-8")
            )

    def configurar(self, calibracao: dict) -> None:
        self.cal = calibracao
        self.hidrologia = str(self.entradas.get("hidrologia", "recente"))
        self.armazenamento = str(self.entradas.get("armazenamento", "modelo"))
        if self.armazenamento not in ("modelo", "realizado"):
            raise ValueError(f"entrada armazenamento inválida: {self.armazenamento}")
        # a lei é de 2021: o teste retroativo zera o limite
        self.inflexivel_max = float(
            self.cal.get("capacidade_inflexivel_max", CAPACIDADE_INFLEXIVEL_MAX)
        )

    def _piso(self, s: str, idx: dict, base: bool, inflexivel: float | None = None) -> dict:
        """ELE-4: piso de cada grupo térmico = `piso_termico` da calibração (sem ele, e no ano
        base, a geração observada no mês); no gás, mais 70% da capacidade a gás
        acrescentada desde 2025, até 8.000 MW no SIN (térmicas inflexíveis da Lei 14.182/2021),
        repartida pelos subsistemas na proporção do acréscimo."""
        subs = self.cal["subsistemas"]
        c = subs[s]
        piso = {
            g: list(
                (c["geracao_termica"] if base else c.get("piso_termico", c["geracao_termica"])).get(
                    g
                )
                or []
            )
            for g in TERMICAS
        }
        delta = {
            k: max(0.0, v["capacidade"].get("gas", 0.0) * (idx["gas"] - 1)) for k, v in subs.items()
        }
        total = sum(delta.values())
        escala = min(1.0, self.inflexivel_max / total) if total > 0 else 0.0
        extra = INFLEXIBILIDADE_GAS_NOVA * delta[s] * escala
        if inflexivel is not None:  # com a ECP: só as térmicas da lei, repartidas pela potência
            gas = {k: v["capacidade"].get("gas", 0.0) for k, v in subs.items()}
            extra = INFLEXIBILIDADE_GAS_NOVA * inflexivel * gas[s] / sum(gas.values())
        piso["gas"] = [x + extra for x in piso["gas"]]
        # nuclear: geração na base, na disponibilidade (inclui Angra 3 quando o PDE a põe)
        nuc = self.cal["disponibilidade"]["termica"] * c["capacidade"].get("nuclear", 0.0)
        piso["nuclear"] = [nuc * idx["nuclear"]] * 12
        return piso

    def _tem_combustivel(self, estado: VisaoEstado, g: str) -> bool:
        """O índice do combustível só existe quando os preços do gás estão na rodada."""
        if "eletricidade_indice_combustivel" not in self.contrato.le:
            return False
        return estado.tem("eletricidade_indice_combustivel", "BR", g)

    def _observado(self, ano: int) -> bool:
        """O ONS já mediu `ano` (carga, água, vento, sol), e a rodada usa a afluência padrão."""
        medidos = self.cal["subsistemas"]["SE"].get("observado", {}).get("ena", {})
        return self.hidrologia == "recente" and ano in medidos

    def _ena(self, s: str, ano: int) -> list[float]:
        """Afluência do mês vezes a parcela que as usinas conseguem usar (ELE-8,
        `aproveitamento_ena`). O ano base fica com toda a água, para reproduzir o observado."""
        c = self.cal["subsistemas"][s]
        if self._observado(ano):
            return c["observado"]["ena"][ano]
        fator = 1.0 if ano == self.cal["ano_base"] else c.get("aproveitamento_ena", 1.0)
        if self.hidrologia == "realizada":
            serie = c["ena_realizada"][ano]
        elif self.hidrologia == "2025":
            serie = c["ena"]
        else:
            serie = c["mlt"]
            if self.hidrologia == "recente":
                fator *= c["afluencia_relativa"]
            elif self.hidrologia != "mlt":
                fator *= float(self.hidrologia)
        return [x * fator for x in serie]

    def _novas(self, estado: VisaoEstado, s: str, reg: str) -> dict[str, float]:
        """Capacidade nova da ECP no subsistema, MW (vazio nas rodadas sem a ECP)."""
        if "eletricidade_capacidade_nova" not in self.contrato.le:
            return {}
        return {
            f: estado.valor("eletricidade_capacidade_nova", reg, f)
            for f in self.cal_novas["perfil"][s]
        }

    def montar(self, estado: VisaoEstado, ano: int, com_novas: bool = True) -> dict:
        """Os dados do problema do ano, com a capacidade nova já decidida se `com_novas`."""
        cal = self.cal
        base = ano == cal["ano_base"]
        ic = estado.valor("eletricidade_indice_carga", "BR")
        idx = {
            f: estado.valor("eletricidade_indice_capacidade", "BR", f)
            for f in ["hidro", "eolica", "solar", "biomassa"] + TERMICAS
        }
        inflexivel = None
        if "eletricidade_gas_inflexivel" in self.contrato.le:
            inflexivel = estado.valor("eletricidade_gas_inflexivel", "BR")
        cvu = {}
        for g in TERMICAS:
            ind = 1.0
            if g in ("gas", "oleo") and self._tem_combustivel(estado, g):
                ind = estado.valor("eletricidade_indice_combustivel", "BR", g)
            cvu[g] = cal["custo_variavel"][g] * (1 - PESO_COMBUSTIVEL + PESO_COMBUSTIVEL * ind)
        # ELE-12: nas usinas a carvão importado, o combustível segue o preço mundial
        cvu_importado = cvu["carvao"]
        if self._tem_combustivel(estado, "carvao"):
            ind = estado.valor("eletricidade_indice_combustivel", "BR", "carvao")
            cvu_importado *= 1 - PESO_COMBUSTIVEL + PESO_COMBUSTIVEL * ind
        ind_gas = cvu["gas"] / cal["custo_variavel"]["gas"]
        co2 = carbono_por_mwh(estado, self.fatores_co2)
        cvu = {g: v + co2.get(g, 0.0) for g, v in cvu.items()}
        plurianual = not base and self.armazenamento == "modelo" and not self._observado(ano)
        dados = {
            "_valor_agua": cal.get("valor_agua") if plurianual else None,
            "_cvu": cvu,
            "_deficit": cal["custo_deficit"],
            "_disp": cal["disponibilidade"],
        }
        for s, reg in SUBSISTEMAS.items():
            c = cal["subsistemas"][s]
            cap = c["capacidade"]
            if base:
                e0 = c["armazenamento_inicial"]
            elif ano - 1 > cal["ano_base"] and estado.tem(
                "eletricidade_armazenamento", reg, ano=ano - 1
            ):
                e0 = estado.valor("eletricidade_armazenamento", reg, ano=ano - 1)
            else:
                e0 = c["armazenamento_final"]  # depois do ano base, o nível observado nele
            e_fim = c["armazenamento_final"] if base else e0
            e_max = c["armazenamento_max"]
            if self._observado(ano):
                e_fim = c["observado"]["armazenamento"][ano]
            if self.armazenamento == "realizado":
                e0, e_fim, e_max = c["armazenamento_realizado"][ano]
            # eólica e solar: geração de 2025 no subsistema × índice de capacidade da fonte. O
            # cadastro de capacidade do ONS não fecha com o balanço por subsistema na solar
            # (geração distribuída e usinas atribuídas a outro subsistema).
            eol = [c["geracao"]["eolica"][i] * idx["eolica"] for i in range(12)]
            sol = [c["geracao"]["solar"][i] * idx["solar"] for i in range(12)]
            if self._observado(ano):
                eol, sol = (list(c["observado"][f][ano]) for f in ("eolica", "solar"))
            pch = [0.0] * 12
            bio = [x * idx["biomassa"] for x in c["geracao_termica"]["biomassa"]]
            cap_termica = {g: cap.get(g, 0.0) * idx[g] for g in TERMICAS}
            piso = self._piso(s, idx, base, inflexivel)
            carga = [x * ic for x in c["carga"]]
            if self._observado(ano):
                carga = list(c["observado"]["carga"][ano])
                bio = list(c["observado"]["biomassa"][ano])
                nuclear = sum(c["observado"]["nuclear"][ano]) / 12
                piso["nuclear"] = [nuclear] * 12
                cap_termica["nuclear"] = nuclear / cal["disponibilidade"]["termica"]
            if "bagaco" in self.contrato.le and not self._observado(ano) and not base:
                # RFM-4: a parte da cana acompanha a moagem
                k = self.cal_novas["parcela_bagaco"]
                indice = estado.valor("bagaco", "BR", "bagaco_indice")
                bio = [x * (1 - k + k * indice) for x in bio]
            novas = self._novas(estado, s, reg) if com_novas else {}
            for f, mw in novas.items():
                if f in GAS_NOVO:
                    cap_termica["gas"] += mw
                perfil = self.cal_novas["perfil"][s][f]
                if f == "biomassa":
                    mw *= self._combustivel_bagaco(estado, mw)
                serie = {"eolica": eol, "solar": sol, "hidro": pch, "biomassa": bio}.get(f)
                if serie is not None:
                    for i in range(12):
                        serie[i] += mw * perfil[i]
            ren = [sum(x) for x in zip(eol, sol, pch, strict=True)]
            dados[s] = {
                "carga": carga,
                "ena": self._ena(s, ano),
                "ren": ren,
                "bio": bio,
                "eol": eol,
                "pch": pch,
                "cap_hidro": cap.get("hidro", 0.0) * idx["hidro"],
                "cap_termica": cap_termica,
                "piso": piso,
                "cvu": {"carvao": cvu_importado + co2.get("carvao", 0.0)}
                if s in CARVAO_IMPORTADO
                else {},
                "degraus_gas": [
                    (
                        cap.get("gas", 0.0) * idx["gas"] * parcela,
                        custo * ind_gas + co2.get("gas", 0.0),
                    )
                    for parcela, custo in c.get("degraus_gas") or []
                ],
                "e_max": e_max,
                "e0": e0,
                "e_fim_min": e_fim,
                # a transmissão acompanha a carga (ELE-5)
                "limite": (c["limite_intercambio_com_se"] or 0.0) * ic,
            }
        return dados

    def _combustivel_bagaco(self, estado: VisaoEstado, mw: float) -> float:
        """RFM-4: parte da potência nova a bagaço que ainda tem cana para queimar."""
        if mw <= 0 or "bagaco" not in self.contrato.le:
            return 1.0
        return min(1.0, estado.valor("bagaco", "BR", "bagaco_potencial") / mw)

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        dados = self.montar(estado, ano)
        r = resolver_despacho(dados)
        linhas, tot = [], {}
        cmo_num = cmo_den = 0.0
        for s, reg in SUBSISTEMAS.items():
            o, d = r[s], dados[s]
            ger = {"hidro": sum(o["hidro"]) / 12}
            for g in TERMICAS:
                ger[g] = sum(o["termica"][g]) / 12
            ger["biomassa"] = sum(d["bio"]) / 12
            ger["termica"] = sum(ger[g] for g in TERMICAS) + ger["biomassa"]
            ren = sum(d["ren"]) / 12
            corte = sum(o["ren_corte"]) / 12
            fica = 1 - corte / ren if ren else 0.0  # o corte se reparte pela geração
            pch = sum(d["pch"]) / 12 * fica
            ger["hidro"] += pch
            ger["eolica"] = sum(d["eol"]) / 12 * fica
            ger["solar"] = ren * fica - ger["eolica"] - pch
            ger["deficit"] = sum(o["deficit"]) / 12
            ger["vertimento"] = sum(o["vertimento"]) / 12 + corte
            ger["carga"] = sum(d["carga"]) / 12
            ger["intercambio"] = -sum(o["importacao"]) / 12
            for f, x in ger.items():
                linhas.append(self.linha("eletricidade_geracao", reg, x, f))
                tot[f] = tot.get(f, 0.0) + x
            cmo = sum(c * q for c, q in zip(o["cmo"], d["carga"], strict=True)) / sum(d["carga"])
            linhas += [
                self.linha("eletricidade_cmo", reg, cmo),
                self.linha("eletricidade_armazenamento", reg, o["armazenamento"][-1]),
            ]
            cmo_num += cmo * ger["carga"]
            cmo_den += ger["carga"]
            tot["_arm"] = tot.get("_arm", 0.0) + o["armazenamento"][-1]
        for f, x in tot.items():
            if f != "_arm":
                linhas.append(self.linha("eletricidade_geracao", "BR", x, f))
        linhas += [
            self.linha("eletricidade_cmo", "BR", cmo_num / cmo_den),
            self.linha("eletricidade_armazenamento", "BR", tot["_arm"]),
        ]
        return pd.DataFrame(linhas)
