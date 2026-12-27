"""Nafta que passa para a gasolina (REF-11) e divisão regional do ciclo Otto (TDM-10)."""

import math
from pathlib import Path

import pytest
import yaml

from nemsbr.lfmm.refino import trocar_nafta

RAIZ = Path(__file__).resolve().parents[1]
TROCA = {"s0": 0.25, "x0": 0.75, "inclinacao": -0.4, "minimo": 0.05, "maximo": 0.35}
REFS = {"a": {"limite": 100.0, "rend": {"nafta": 0.1, "gasolina_a": 0.3, "oleo_diesel": 0.4}}}


def _rend(demanda, falta=1e9):
    return trocar_nafta(REFS, demanda, falta, TROCA)["a"]["rend"]


def test_mais_demanda_passa_nafta_para_a_gasolina():
    base, mais, menos = _rend(30), _rend(40), _rend(26)
    assert base["nafta"] == pytest.approx(0.1)
    assert mais["nafta"] < 0.1 < menos["nafta"]
    for r in (base, mais, menos):
        assert r["nafta"] + r["gasolina_a"] == pytest.approx(0.4)
        assert r["oleo_diesel"] == 0.4


def test_limites():
    assert _rend(400)["nafta"] == pytest.approx(0.4 * 0.05)
    assert _rend(1)["nafta"] == pytest.approx(0.4 * 0.35)
    # não faz nafta além do consumo do país, nem corta a que já fazia
    assert _rend(1, falta=12.0)["nafta"] == pytest.approx(0.12)
    assert _rend(1, falta=2.0)["nafta"] == pytest.approx(0.1)


def test_parametros_por_ano_base():
    t = yaml.safe_load((RAIZ / "dados/parametros/calibracao_troca_refino.yaml").read_text("utf-8"))
    assert set(t) == {2010, 2012, 2015, 2025} and all(c["inclinacao"] < 0 for c in t.values())
    r = yaml.safe_load((RAIZ / "dados/parametros/calibracao_otto_regional.yaml").read_text("utf-8"))
    assert set(r["inclinacao"]) == {2010, 2012, 2015, 2025}
    soma = r["fracao"] * sum(r["amortecimento"] ** i for i in range(1, 26))
    assert all(0.7 < math.exp(v * soma) < 1.3 for v in r["inclinacao"][2025].values())


def test_diesel_regional_nao_muda_o_total():
    from nemsbr.tdm.modulos import REGIOES, Transporte

    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_diesel_regional.yaml").read_text("utf-8")
    )
    assert set(cal["indice"]) == {2010, 2012, 2015, 2025}
    m = Transporte.__new__(Transporte)
    m.cal = {"regioes": {r: {"volume_diesel_b": v} for v, r in enumerate(REGIOES, 1)}}
    m.diesel_regional = cal["indice"][2025]["prevista"]
    base, fim = m._diesel_por_regiao(2025), m._diesel_por_regiao(2050)
    assert all(v == pytest.approx(1.0, abs=1e-4) for v in base.values())
    vol = {r: m.cal["regioes"][r]["volume_diesel_b"] for r in REGIOES}
    assert sum(vol[r] * fim[r] for r in REGIOES) == pytest.approx(15)
    assert fim["CO"] > 1 > fim["SE"]
    m.diesel_regional = None
    assert set(m._diesel_por_regiao(2040).values()) == {1.0}
