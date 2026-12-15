"""EMM-BR: despacho hidrotérmico mensal do SIN por subsistema (fase 4, etapa 1).

Um problema linear por ano, 4 subsistemas × 12 meses (MWmédios; armazenamento em MWmês):

    min  Σ CVU_g·T_sgm + C_def·D_sm + c_R·R_sm + ε·(V_sm + Σ fluxos),  c_R > ε
    s.a. H + Σ_g T + Ren − R + importação − exportação + D = carga          (ELE-1, dual = CMO)
         E_sm = E_s,m−1 + ENA_sm − H_sm − V_sm,  0 ≤ E ≤ E_max              (ELE-2)
         E_s,12 ≥ E_s,0                                                      (ELE-3)
         H ≤ disp·cap_hidro;  T_g ≤ disp·cap_g;  Σ_g T ≥ térmica mínima      (ELE-4)
         fluxo entre cada subsistema e o SE ≤ limite                         (ELE-5)

Ren = geração mensal de 2025 de eólica e solar × índice de capacidade; R é o corte. A carga e
as capacidades seguem os índices do PDE 2035. A hidrologia é a MLT (padrão), a de 2025 ou um
fator sobre a MLT (entrada `hidrologia`). Equações e notas em docs/rastreabilidade/emm.md.
"""

from __future__ import annotations

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..otimizacao import resolver_highs

SUBSISTEMAS = {"SE": "SIN_SECO", "S": "SIN_S", "NE": "SIN_NE", "N": "SIN_N"}
TERMICAS = ["nuclear", "biomassa", "carvao", "gas", "oleo"]
MESES = range(1, 13)
EPS = 0.01
CUSTO_CORTE = 1.0  # cortar eólica ou solar custa mais que verter água: o vento não se guarda


def resolver_despacho(dados: dict) -> dict:
    """`dados[s]`: carga, ena, ren (listas de 12), cap_hidro, cap_termica {g: MW},
    termica_min (12), e_max, e0, e_fim_min, limite. `dados['_cvu']`, `['_deficit']`,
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
    m.T = pyo.Var(
        S,
        TERMICAS,
        M,
        within=pyo.NonNegativeReals,
        bounds=lambda m, s, g, t: (0, disp["termica"] * dados[s]["cap_termica"].get(g, 0)),
    )
    m.E = pyo.Var(S, M, within=pyo.NonNegativeReals, bounds=lambda m, s, t: (0, dados[s]["e_max"]))
    m.V = pyo.Var(S, M, within=pyo.NonNegativeReals)
    m.R = pyo.Var(
        S, M, within=pyo.NonNegativeReals, bounds=lambda m, s, t: (0, dados[s]["ren"][t - 1])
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
    m.fim = pyo.Constraint(S, rule=lambda m, s: m.E[s, 12] >= dados[s]["e_fim_min"])
    m.termica_min = pyo.Constraint(
        S,
        M,
        rule=lambda m, s, t: sum(m.T[s, g, t] for g in TERMICAS) >= dados[s]["termica_min"][t - 1],
    )
    m.custo = pyo.Objective(
        expr=(
            sum(cvu.get(g, 0.0) * m.T[s, g, t] for s in S for g in TERMICAS for t in M)
            + sum(
                cdef * m.D[s, t] + EPS * m.V[s, t] + CUSTO_CORTE * m.R[s, t] for s in S for t in M
            )
            + sum(EPS * (m.Fs[r, t] + m.Fe[r, t]) for r in fora for t in M)
        )
    )
    val, dual = resolver_highs(m)

    def v(x):
        return val.get(x.name, 0.0)

    out = {}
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
    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.hidrologia = str(self.entradas.get("hidrologia", "mlt"))

    def _ena(self, s: str) -> list[float]:
        c = self.cal["subsistemas"][s]
        if self.hidrologia == "2025":
            return c["ena"]
        fator = 1.0 if self.hidrologia == "mlt" else float(self.hidrologia)
        return [x * fator for x in c["mlt"]]

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        cal = self.cal
        base = ano == cal["ano_base"]
        ic = estado.valor("eletricidade_indice_carga", "BR")
        idx = {
            f: estado.valor("eletricidade_indice_capacidade", "BR", f)
            for f in ["hidro", "eolica", "solar"] + TERMICAS
        }
        dados = {
            "_cvu": cal["custo_variavel"],
            "_deficit": cal["custo_deficit"],
            "_disp": cal["disponibilidade"],
        }
        for s, reg in SUBSISTEMAS.items():
            c = cal["subsistemas"][s]
            cap = c["capacidade"]
            if base:
                e0 = c["armazenamento_inicial"]
            elif estado.tem("eletricidade_armazenamento", reg, ano=ano - 1):
                e0 = estado.valor("eletricidade_armazenamento", reg, ano=ano - 1)
            else:
                e0 = c["armazenamento_final"]
            # eólica e solar: geração de 2025 no subsistema × índice de capacidade da fonte. O
            # cadastro de capacidade do ONS não fecha com o balanço por subsistema na solar
            # (geração distribuída e usinas atribuídas a outro subsistema).
            eol = [c["geracao"]["eolica"][i] * idx["eolica"] for i in range(12)]
            sol = [c["geracao"]["solar"][i] * idx["solar"] for i in range(12)]
            ren = [a + b for a, b in zip(eol, sol, strict=True)]
            dados[s] = {
                "carga": [x * ic for x in c["carga"]],
                "ena": self._ena(s),
                "ren": ren,
                "eol": eol,
                "cap_hidro": cap.get("hidro", 0.0) * idx["hidro"],
                "cap_termica": {g: cap.get(g, 0.0) * idx[g] for g in TERMICAS},
                "termica_min": c["geracao"]["termica"],
                "e_max": c["armazenamento_max"],
                "e0": e0,
                "e_fim_min": c["armazenamento_final"] if base else e0,
                # a transmissão acompanha a carga (ELE-5)
                "limite": (c["limite_intercambio_com_se"] or 0.0) * ic,
            }
        r = resolver_despacho(dados)
        linhas, tot = [], {}
        cmo_num = cmo_den = 0.0
        for s, reg in SUBSISTEMAS.items():
            o, d = r[s], dados[s]
            ger = {"hidro": sum(o["hidro"]) / 12}
            for g in TERMICAS:
                ger[g] = sum(o["termica"][g]) / 12
            ger["termica"] = sum(ger[g] for g in TERMICAS)
            ren = sum(d["ren"]) / 12
            corte = sum(o["ren_corte"]) / 12
            eol = sum(d["eol"]) / 12
            ger["eolica"] = eol - corte * (eol / ren if ren else 0)
            ger["solar"] = ren - corte - ger["eolica"]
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
