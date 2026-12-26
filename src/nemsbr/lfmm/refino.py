"""LFMM-BR: refino e abastecimento de derivados, um problema linear por ano (Pyomo + HiGHS).

Variáveis (mil m³/ano): carga de cada refinaria `z_k` e, dentro dela, petróleo nacional `n_k`
e importado `i_k`; importação `M_p` e exportação `X_p` de cada derivado.

    min  Σ_k [P_nac·n_k + P_imp·i_k + P_imp·(1 − φ_k)·z_k] + Σ_p [Pm_p·M_p − Px_p·X_p]
    s.a. z_k ≤ cap_k · u_k                                    (REF-1 capacidade)
         n_k + i_k = φ_k · z_k                                (REF-2 petróleo na carga)
         Σ n_k ≤ s_max · Σ (n_k + i_k)                        (REF-3 petróleo nacional)
         Σ n_k ≤ produção nacional de petróleo                 (REF-4)
         Σ_k y_kp z_k + O_p + M_p − X_p = D_p                 (REF-5 balanço, dual = valor)
         X_p ≥ X_p,ano base                                   (REF-6 exportação cruzada)
         w_kj ≤ limite da unidade; Σ_j w_kj ≤ y_kp z_k         (REF-13 unidades de conversão)

φ_k é a fração de petróleo na carga (o resto são outras cargas, valoradas ao preço do
petróleo importado), y_kp os rendimentos do ano base, w_kj o volume que uma unidade nova passa de um
derivado para outro (soma-se ao balanço REF-5), O_p a produção fixa de outros
produtores. Px_p entra no objetivo limitado a Pm_p, para que o problema não compre para
revender. Equações e notas em docs/rastreabilidade/lfmm.md.
"""

from __future__ import annotations

import calendar

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..otimizacao import resolver_highs as _resolver_highs
from ..tdm.constantes import BBL_POR_M3

UNIDADES = ("plano", "nenhuma")
CUSTO_TROCA = 0.01  # US$/m³: sem ganho, a refinaria fica no perfil do ano base
QAV = "querosene_de_aviacao"
PRODUTO_DEMANDA_TRANSPORTE = {"gasolina_a": "gasolina_c", "oleo_diesel": "diesel_b"}


def resolver_refino(
    refinarias: dict,
    produtos: list[str],
    demanda: dict[str, float],
    outros: dict[str, float],
    export_min: dict[str, float],
    preco_imp: dict[str, float],
    preco_exp: dict[str, float],
    p_nac: float,
    p_imp: float,
    s_max: float,
    petroleo_disponivel: float,
) -> dict:
    """Monta e resolve o problema de um ano. Quantidades em mil m³/ano; preços em US$/m³.

    `refinarias`: {id: {"limite": cap·u em mil m³/ano, "phi": φ, "rend": {produto: y}}}.
    Com "modos": [(de, para, por_carga, volume)], até `por_carga` m³ por m³ de carga e até `volume`
    mil m³/ano (None: sem limite) podem passar de um derivado para outro (REF-13).
    Com "sempre_opera": True, a carga fica no limite (só o teste retroativo usa).
    Devolve cargas, petróleo, comércio, produção e valores marginais (US$/m³).
    """
    import pyomo.environ as pyo

    m = pyo.ConcreteModel()
    K, P = list(refinarias), list(produtos)
    m.z = pyo.Var(K, within=pyo.NonNegativeReals)
    m.n = pyo.Var(K, within=pyo.NonNegativeReals)
    m.i = pyo.Var(K, within=pyo.NonNegativeReals)
    m.M = pyo.Var(P, within=pyo.NonNegativeReals)
    m.X = pyo.Var(P, within=pyo.NonNegativeReals)
    for p in P:
        m.X[p].setlb(export_min.get(p, 0.0))
    m.capacidade = pyo.Constraint(K, rule=lambda m, k: m.z[k] <= refinarias[k]["limite"])
    for k in K:  # refinaria com balanço incompleto na ANP: a margem não decide se ela opera
        if refinarias[k].get("sempre_opera"):
            m.z[k].setlb(refinarias[k]["limite"])
    m.petroleo = pyo.Constraint(
        K, rule=lambda m, k: m.n[k] + m.i[k] == refinarias[k]["phi"] * m.z[k]
    )
    m.nacional = pyo.Constraint(
        expr=sum(m.n[k] for k in K) <= s_max * sum(m.n[k] + m.i[k] for k in K)
    )
    m.disponivel = pyo.Constraint(expr=sum(m.n[k] for k in K) <= petroleo_disponivel)
    modos = {(k, j): t for k in K for j, t in enumerate(refinarias[k].get("modos") or [])}
    m.w = pyo.Var(
        list(modos), within=pyo.NonNegativeReals, bounds=lambda m, k, j: (0, modos[k, j][3])
    )
    m.modo = pyo.Constraint(
        [t for t in modos if modos[t][2] is not None],
        rule=lambda m, k, j: m.w[k, j] <= modos[k, j][2] * m.z[k],
    )
    origem = sorted({(k, t[0]) for (k, _), t in modos.items()})
    m.origem = pyo.Constraint(  # não se converte mais do que a refinaria produz
        origem,
        rule=lambda m, k, p: (
            sum(m.w[t] for t in modos if t[0] == k and modos[t][0] == p)
            <= refinarias[k]["rend"].get(p, 0.0) * m.z[k]
        ),
    )

    def trocado(p, w):
        return sum(w(k) * ((t[1] == p) - (t[0] == p)) for k, t in modos.items() if p in t[:2])

    m.balanco = pyo.Constraint(
        P,
        rule=lambda m, p: (
            sum(refinarias[k]["rend"].get(p, 0.0) * m.z[k] for k in K)
            + trocado(p, lambda k: m.w[k])
            + outros.get(p, 0.0)
            + m.M[p]
            - m.X[p]
            == demanda[p]
        ),
    )
    px = {p: min(preco_exp[p], preco_imp[p] * 0.999) for p in P}
    m.custo = pyo.Objective(
        expr=(
            sum(
                p_nac * m.n[k] + p_imp * m.i[k] + p_imp * (1 - refinarias[k]["phi"]) * m.z[k]
                for k in K
            )
            + sum(preco_imp[p] * m.M[p] - px[p] * m.X[p] for p in P)
            + sum(CUSTO_TROCA * m.w[k] for k in modos)
        ),
        sense=pyo.minimize,
    )

    valores, duais = _resolver_highs(m)
    v = valores.__getitem__
    return {
        "carga": {k: v(m.z[k].name) for k in K},
        "nacional": sum(v(m.n[k].name) for k in K),
        "importado": sum(v(m.i[k].name) for k in K),
        "outras_cargas": sum((1 - refinarias[k]["phi"]) * v(m.z[k].name) for k in K),
        "importacao": {p: v(m.M[p].name) for p in P},
        "exportacao": {p: v(m.X[p].name) for p in P},
        "producao": {
            p: sum(refinarias[k]["rend"].get(p, 0.0) * v(m.z[k].name) for k in K)
            + trocado(p, lambda k: v(m.w[k].name))
            for p in refinarias[K[0]]["rend"]
        },
        "valor_marginal": {p: duais[m.balanco[p].name] for p in P},
    }


def trocar_nafta(refs: dict, demanda: float, falta_nafta: float, troca: dict) -> dict:
    """REF-11: rendimentos com a parcela da nafta na soma de nafta e gasolina A ajustada à demanda
    de gasolina. `refs`: {id: {"limite", "rend"}}; `troca`: s0, x0, inclinacao, minimo, maximo.
    `falta_nafta`: demanda de nafta menos a produção fora das refinarias. As refinarias não passam
    gasolina para a nafta além do que o país consome."""

    def soma(c: dict) -> float:
        return c["rend"].get("nafta", 0.0) + c["rend"].get("gasolina_a", 0.0)

    total = sum(soma(c) * c["limite"] for c in refs.values())
    x = demanda / total
    s0 = troca["s0"]
    s = s0 + troca["inclinacao"] * (x - troca["x0"])
    s = min(max(s, min(troca["minimo"], s0)), max(troca["maximo"], s0))
    s = min(s, max(s0, falta_nafta / total))
    novas = {}
    for k, c in refs.items():
        nafta, gasolina = c["rend"].get("nafta", 0.0), c["rend"].get("gasolina_a", 0.0)
        passa = nafta * (1 - s / s0) if s <= s0 else -gasolina * (s - s0) / (1 - s0)
        rend = {**c["rend"], "nafta": nafta - passa, "gasolina_a": gasolina + passa}
        novas[k] = {**c, "rend": rend}
    return novas


def trocar_qav(refs: dict, demanda: float, troca: dict) -> dict:
    """REF-12: a produção de QAV por m³ de carga muda junto com a demanda de QAV por m³ de carga. O
    volume sai do diesel (`parcela_diesel`) e da nafta. `troca`: x0 (demanda sobre a carga no ano
    base) e parcela_diesel. O QAV das unidades novas (REF-13) é a
    mais. Volumes em mil m³/ano."""
    carga = sum(c["limite"] for c in refs.values())
    qav = sum(c["rend"].get(QAV, 0.0) * c["limite"] for c in refs.values())
    if not carga or not qav:
        return refs
    s0 = qav / carga
    fator = max(s0 + demanda / carga - troca["x0"], 0.0) / s0 - 1
    novas = {}
    for k, c in refs.items():
        y = c["rend"]
        ganho = y.get(QAV, 0.0) * fator
        # sem nafta que baste, o resto vem do diesel
        nafta = min(ganho * (1 - troca["parcela_diesel"]), y.get("nafta", 0.0))
        diesel = min(ganho - nafta, y.get("oleo_diesel", 0.0))
        rend = {
            **y,
            QAV: y.get(QAV, 0.0) + diesel + nafta,
            "oleo_diesel": y.get("oleo_diesel", 0.0) - diesel,
            "nafta": y.get("nafta", 0.0) - nafta,
        }
        novas[k] = {**c, "rend": rend}
    return novas


class Refino(Modulo):
    """Refino e abastecimento de derivados (REF-1 a REF-13)."""

    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.cal2 = yaml.safe_load((self.raiz / self.p["calibracao_fase2"]).read_text("utf-8"))
        self.iem = yaml.safe_load((self.raiz / self.p["calibracao_iem"]).read_text("utf-8"))
        self.produtos = list(self.cal["exportacao_cruzada_minima"])
        gas = self.p.get("calibracao_gas")
        self.cal_gas = yaml.safe_load((self.raiz / gas).read_text("utf-8")) if gas else None
        self.troca = None
        if "calibracao_troca" in self.p:
            por_base = yaml.safe_load((self.raiz / self.p["calibracao_troca"]).read_text("utf-8"))
            self.troca = {**por_base[self.cal["ano_base"]], **self._base_troca()}
        self.troca_qav = None
        if "calibracao_qav" in self.p:
            por_base = yaml.safe_load((self.raiz / self.p["calibracao_qav"]).read_text("utf-8"))
            carga = sum(c["carga"] for c in self.cal["refinarias"].values()) * self._m3_por_bbl_d()
            x0 = self.cal["consumo_aparente"][QAV] / carga
            self.troca_qav = {**por_base[self.cal["ano_base"]], "x0": x0}
        self.conversao = []
        cenario = str(self.entradas.get("unidades_refino") or "plano")
        if cenario not in UNIDADES:
            raise ValueError(f"unidades_refino deve ser um de {UNIDADES}: {cenario}")
        if "conversao" in self.p and cenario == "plano":
            texto = (self.raiz / self.p["conversao"]).read_text("utf-8")
            self.conversao = yaml.safe_load(texto)["conversao"]

    def _m3_por_bbl_d(self) -> float:
        """mil m³ por ano em cada mil b/d, no ano base."""
        return (366 if calendar.isleap(self.cal["ano_base"]) else 365) / BBL_POR_M3

    def _base_troca(self) -> dict[str, float]:
        dias = 366 if calendar.isleap(self.cal["ano_base"]) else 365
        nafta = gasolina = 0.0
        for c in self.cal["refinarias"].values():
            z = c["carga"] * dias / BBL_POR_M3
            nafta += z * c["rendimentos"].get("nafta", 0.0)
            gasolina += z * c["rendimentos"].get("gasolina_a", 0.0)
        soma = nafta + gasolina
        return {"s0": nafta / soma, "x0": self.cal["consumo_aparente"]["gasolina_a"] / soma}

    def _outros(self, estado: VisaoEstado) -> dict[str, float]:
        """Produção fixa fora das refinarias; o GLP das plantas de gás (REF-9) acompanha o gás
        absorvido nas UPGNs, quando o balanço de gás roda."""
        outros = dict(self.cal["producao_outros"])
        if self.cal_gas and estado.tem("gas_upgn", "BR"):
            glp25 = self.cal["glp_plantas_gas_natural_ben"]
            fator = estado.valor("gas_upgn", "BR") / self.cal_gas["absorcao_upgn"]
            outros["glp"] += glp25 * (fator - 1)
        return outros

    def _demanda(self, estado: VisaoEstado) -> dict[str, float]:
        """REF-7: gasolina A e diesel A vêm do transporte; os demais, do índice do PDE."""
        m = estado.valor("mistura_anidro", "BR")
        b = estado.valor("mistura_biodiesel", "BR")
        res = self.cal["residuo_demanda"]
        d = {
            "gasolina_a": estado.valor("transporte_volume", "BR", "gasolina_c") * (1 - m)
            + res["gasolina_a"],
            "oleo_diesel": estado.valor("transporte_volume", "BR", "diesel_b") * (1 - b)
            + res["oleo_diesel"],
        }
        for p in self.produtos:
            if p not in d:
                d[p] = self.cal["consumo_aparente"][p] * estado.valor(
                    "derivados_indice_demanda", "BR", p
                )
        return d

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        dias = 366 if calendar.isleap(ano) else 365
        bbl_d = BBL_POR_M3 / dias  # mil m³/ano -> mil b/d
        refs = {}
        for k, c in self.cal["refinarias"].items():
            limite = (
                estado.valor("refino_capacidade", "BR", k)
                * estado.valor("refino_utilizacao_max", "BR", k)
                / bbl_d
            )
            refs[k] = {
                "limite": limite,
                "phi": c["fracao_petroleo_na_carga"],
                "rend": c["rendimentos"],
                "sempre_opera": c.get("sempre_opera", False),
            }
        preco = {}
        for p in self.produtos:
            for op in ("importacao", "exportacao"):
                preco[(p, op)] = estado.valor("iem_preco_derivado", "BR", f"{p}_{op}") * BBL_POR_M3
        demanda, outros = self._demanda(estado), self._outros(estado)
        for u in self.conversao:
            k = u["refinaria"]
            if ano >= u["ano"] and k in refs:
                uso = estado.valor("refino_utilizacao_max", "BR", k)
                volume = u["mil_bbl_dia"] * uso / bbl_d
                refs[k].setdefault("modos", []).append((u["de"], u["para"], None, volume))
        if self.troca_qav:
            refs = trocar_qav(refs, demanda[QAV], self.troca_qav)
        if self.troca:
            falta = demanda["nafta"] - outros["nafta"]
            refs = trocar_nafta(refs, demanda["gasolina_a"], falta, self.troca)
        producao_petroleo = estado.valor("producao_petroleo", "BR")
        r = resolver_refino(
            refs,
            self.produtos,
            demanda,
            outros,
            {p: v / bbl_d for p, v in self.cal["exportacao_cruzada_minima"].items()},
            {p: preco[(p, "importacao")] for p in self.produtos},
            {p: preco[(p, "exportacao")] for p in self.produtos},
            estado.valor("iem_preco_petroleo", "BR", "petroleo_exportacao") * BBL_POR_M3,
            estado.valor("iem_preco_petroleo", "BR", "petroleo_importacao") * BBL_POR_M3,
            estado.valor("petroleo_nacional_max", "BR"),
            producao_petroleo / bbl_d,
        )
        linhas = [self.linha("refino_carga", "BR", v * bbl_d, k) for k, v in r["carga"].items()]
        linhas += [
            self.linha("refino_carga", "BR", r["nacional"] * bbl_d, "petroleo_nacional"),
            self.linha("refino_carga", "BR", r["importado"] * bbl_d, "petroleo_importado"),
            self.linha("refino_carga", "BR", r["outras_cargas"] * bbl_d, "outras_cargas"),
            self.linha("refino_carga", "BR", sum(r["carga"].values()) * bbl_d, "total"),
        ]
        tep = self.cal["tep_m3"]
        total = total_ben = 0.0
        form = self.cal["producao_formuladoras"]
        for p, v in r["producao"].items():
            v_total = v + outros.get(p, 0.0)
            # na base do BEN, a produção das refinarias inclui as formuladoras
            v_ben = (v + form.get(p, 0.0)) * tep[p]
            linhas.append(self.linha("refino_producao", "BR", v_total, p))
            linhas.append(self.linha("refino_producao_ben", "BR", v_ben, p))
            total += v_total
            total_ben += v_ben
        linhas += [
            self.linha("refino_producao", "BR", total, "total"),
            self.linha("refino_producao_ben", "BR", total_ben, "total"),
        ]
        for p in self.produtos:
            linhas += [
                self.linha("derivados_demanda", "BR", demanda[p], p),
                self.linha("comercio_volume", "BR", r["importacao"][p] * bbl_d, f"{p}_importacao"),
                self.linha("comercio_volume", "BR", r["exportacao"][p] * bbl_d, f"{p}_exportacao"),
                self.linha("refino_valor_marginal", "BR", r["valor_marginal"][p] / BBL_POR_M3, p),
            ]
        # REF-8: comércio de petróleo, com os resíduos do ano base (estoques, perdas, LGN)
        nac_bd, imp_bd = r["nacional"] * bbl_d, r["importado"] * bbl_d
        linhas += [
            self.linha(
                "comercio_volume",
                "BR",
                max(producao_petroleo - nac_bd - self.cal["residuo_exportacao_petroleo"], 0.0),
                "petroleo_exportacao",
            ),
            self.linha(
                "comercio_volume",
                "BR",
                imp_bd + self.cal["residuo_importacao_petroleo"],
                "petroleo_importacao",
            ),
        ]
        return pd.DataFrame(linhas)
