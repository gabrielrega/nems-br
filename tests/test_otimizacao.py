"""Tradução dos modelos Pyomo para o HiGHS: números trocados, partida a quente e casos de borda."""

import pyomo.environ as pyo
import pytest

from nemsbr.otimizacao import Problema, resolver_highs


def _modelo(demanda: float = 10.0, custo_b: float = 3.0, teto_a: float = 6.0):
    m = pyo.ConcreteModel()
    m.p = pyo.Param(
        ["demanda", "custo_b", "teto_a"],
        initialize={"demanda": demanda, "custo_b": custo_b, "teto_a": teto_a},
        mutable=True,
    )
    m.x = pyo.Var(["a", "b", "c"], within=pyo.NonNegativeReals)
    m.solta = pyo.Var(within=pyo.NonNegativeReals)  # não aparece no problema
    m.balanco = pyo.Constraint(expr=sum(m.x[k] for k in m.x) == m.p["demanda"])
    m.teto = pyo.Constraint(expr=m.x["a"] <= m.p["teto_a"])
    # o parâmetro como coeficiente
    m.parcela = pyo.Constraint(expr=m.x["c"] * m.p["demanda"] <= 2 * m.x["b"])
    m.custo = pyo.Objective(expr=m.x["a"] + (m.p["custo_b"] + 1) * m.x["b"] + 9 * m.x["c"] + 5)
    return m


def test_valores_e_duais():
    x, dual = resolver_highs(_modelo())
    assert x == pytest.approx({"x[a]": 6, "x[b]": 4, "x[c]": 0})
    assert dual["balanco"] == pytest.approx(4)  # mais uma unidade de demanda vem de b
    assert dual["teto"] == pytest.approx(-3)


@pytest.mark.parametrize("quente", [False, True])
def test_trocar_numeros_equivale_a_montar_de_novo(quente):
    m = _modelo()
    p = Problema(m, quente)
    p.resolver()
    novos = {"demanda": 20.0, "custo_b": 0.5, "teto_a": 7.0}
    for k, v in novos.items():
        m.p[k].set_value(v)
    p.atualizar()
    for a, b in zip(p.resolver(), resolver_highs(_modelo(**novos)), strict=True):
        assert a == pytest.approx(b)


def test_posicoes_apontam_para_zero_quando_a_variavel_nao_aparece():
    m = _modelo()
    p = Problema(m)
    x, _ = p.otimo()
    assert x[p.posicoes([m.x["b"], m.solta])].tolist() == pytest.approx([4, 0])


def test_sem_solucao_ou_nao_linear():
    m = _modelo()
    m.impossivel = pyo.Constraint(expr=m.x["a"] >= 100)
    with pytest.raises(RuntimeError, match="sem solução ótima"):
        resolver_highs(m)
    m = _modelo()
    m.produto = pyo.Constraint(expr=m.x["a"] * m.x["b"] <= 1)
    with pytest.raises(ValueError, match="não é linear"):
        resolver_highs(m)
