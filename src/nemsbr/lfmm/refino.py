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

φ_k é a fração de petróleo na carga (o resto são outras cargas, valoradas ao preço do
petróleo importado), y_kp os rendimentos do ano base, O_p a produção fixa de outros
produtores. Px_p entra no objetivo limitado a Pm_p, para que o problema não compre para
revender. Equações e notas em docs/rastreabilidade/lfmm.md.
"""

from __future__ import annotations

import calendar

import pandas as pd
import yaml

from nucleo import Modulo, VisaoEstado

from ..tdm.constantes import BBL_POR_M3

PRODUTO_DEMANDA_TRANSPORTE = {"gasolina_a": "gasolina_c", "oleo_diesel": "diesel_b"}


def _simbolo_linha(nome: str) -> str:
    import re

    achado = re.fullmatch(r"[cr]_[lue]_(.*)_", nome)
    return achado.group(1) if achado else nome


def _resolver_highs(m) -> tuple[dict[str, float], dict[str, float]]:
    """Resolve um modelo Pyomo com o HiGHS (highspy) via arquivo MPS.

    A interface direta do Pyomo com o HiGHS captura a saída do solver com threads, que não
    existem no navegador (Pyodide). Escrever o MPS e chamar o highspy funciona nos dois
    ambientes e dá o mesmo resultado. Devolve valores das variáveis e duais das restrições,
    pelos nomes do Pyomo (sinal do dual: variação do objetivo por unidade a mais no lado
    direito, como no Pyomo).
    """
    import os
    import tempfile

    import highspy

    with tempfile.TemporaryDirectory() as pasta:
        arq = os.path.join(pasta, "refino.mps")
        _, id_mapa = m.write(arq, io_options={"symbolic_solver_labels": True})
        mapa = m.solutions.symbol_map[id_mapa]
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.readModel(arq)
        h.run()
        if h.getModelStatus() != highspy.HighsModelStatus.kOptimal:
            raise RuntimeError(
                f"refino: problema linear sem solução ótima "
                f"({h.modelStatusToString(h.getModelStatus())})"
            )
        sol, lp = h.getSolution(), h.getLp()
        valores = dict(zip(lp.col_names_, sol.col_value, strict=True))
        duais = dict(zip(lp.row_names_, sol.row_dual, strict=True))
    nomes = {simbolo: comp.name for simbolo, comp in mapa.bySymbol.items()}
    valores = {nomes.get(k, k): x for k, x in valores.items()}
    # no MPS, as linhas ganham prefixo e sufixo pelo tipo (ex.: c_e_balanco(glp)_)
    duais = {nomes.get(_simbolo_linha(k), k): x for k, x in duais.items()}
    return valores, duais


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
    m.petroleo = pyo.Constraint(
        K, rule=lambda m, k: m.n[k] + m.i[k] == refinarias[k]["phi"] * m.z[k]
    )
    m.nacional = pyo.Constraint(
        expr=sum(m.n[k] for k in K) <= s_max * sum(m.n[k] + m.i[k] for k in K)
    )
    m.disponivel = pyo.Constraint(expr=sum(m.n[k] for k in K) <= petroleo_disponivel)
    m.balanco = pyo.Constraint(
        P,
        rule=lambda m, p: (
            sum(refinarias[k]["rend"].get(p, 0.0) * m.z[k] for k in K)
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
            for p in refinarias[K[0]]["rend"]
        },
        "valor_marginal": {p: duais[m.balanco[p].name] for p in P},
    }


class Refino(Modulo):
    """Refino e abastecimento de derivados (REF-1 a REF-8)."""

    def preparar(self, anos: list[int]) -> None:
        self.cal = yaml.safe_load((self.raiz / self.p["calibracao"]).read_text("utf-8"))
        self.cal2 = yaml.safe_load((self.raiz / self.p["calibracao_fase2"]).read_text("utf-8"))
        self.iem = yaml.safe_load((self.raiz / self.p["calibracao_iem"]).read_text("utf-8"))
        self.produtos = list(self.cal["exportacao_cruzada_minima"])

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
            }
        preco = {}
        for p in self.produtos:
            for op in ("importacao", "exportacao"):
                preco[(p, op)] = estado.valor("iem_preco_derivado", "BR", f"{p}_{op}") * BBL_POR_M3
        demanda = self._demanda(estado)
        producao_petroleo = estado.valor("producao_petroleo", "BR")
        r = resolver_refino(
            refs,
            self.produtos,
            demanda,
            self.cal["producao_outros"],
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
            v_total = v + self.cal["producao_outros"].get(p, 0.0)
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
