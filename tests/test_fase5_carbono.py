"""Preço de carbono como cenário (CO2-1 a CO2-3): hipótese da rodada, zero na referência."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.precos.carbono import cobertos, pontos_do_cenario, trajetoria
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_carbono.yaml").read_text("utf-8"))
F = CAL["fatores"]
RODADAS = {
    "zero": {},
    "todos": {"cenario_carbono": "aie_nze"},
    "parcial": {"cenario_carbono": "aie_nze", "cobertura_carbono": "industria_e_eletricidade"},
}


@pytest.fixture(scope="module")
def rodadas(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("carbono")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    out = {}
    for nome, entradas in RODADAS.items():
        r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
        r.anos = [a for a in r.anos if a <= 2035]
        e = pd.read_parquet(r.executar(raiz / nome) / "estado.parquet")
        e = e[e.regiao == "BR"]
        out[nome] = e.set_index(["variavel", "setor", "ano"]).valor.sort_index()
    return out


def test_cenario_por_nome_ou_numero():
    assert pontos_do_cenario(CAL, None) == {2035: 0.0}
    assert pontos_do_cenario(CAL, 50) == pontos_do_cenario(CAL, "50,0") == {2035: 50.0}
    with pytest.raises(ValueError, match="deve ser"):
        pontos_do_cenario(CAL, "caro")
    with pytest.raises(ValueError, match="fora de"):
        pontos_do_cenario(CAL, -1)
    with pytest.raises(ValueError, match="cobertura_carbono"):
        cobertos(CAL, "ninguem")


def test_trajetoria_em_linha_reta():
    p = pontos_do_cenario(CAL, "sbce")
    assert trajetoria(CAL, p, 2026) == trajetoria(CAL, p, 2029) == 0
    assert trajetoria(CAL, p, 2040) == 30
    assert trajetoria(CAL, p, 2045) == pytest.approx(45)
    assert trajetoria(CAL, p, 2050) == trajetoria(CAL, p, 2060) == 60


def test_fatores_sao_os_das_emissoes():
    assert F["gj"]["gas"] == pytest.approx(0.0561, rel=1e-4)
    assert F["gj"]["glp"] == pytest.approx(0.0631, rel=1e-4)
    # litro de gasolina A e de diesel A: cerca de 2,2 e 2,6 kg de CO2 na queima
    assert 0.0021 < F["litro"]["gasolina_a"] < 0.0024
    assert 0.0024 < F["litro"]["diesel_a"] < 0.0028
    assert F["mwh"]["gas"] < F["mwh"]["carvao"]


def test_referencia_nao_tem_preco(rodadas):
    e = rodadas["zero"]
    assert (e["preco_carbono"] == 0).all() and (e["carbono_custo"] == 0).all()


def test_preco_chega_aos_combustiveis_pelo_que_emitem(rodadas):
    a, b = rodadas["zero"], rodadas["todos"]
    custo = b["carbono_custo", "industria", 2035]
    preco = CAL["cenarios"]["aie_nze"][2035]
    assert custo == pytest.approx(preco * b["cambio", "total", 2035])
    for c, f in (("glp", "glp"), ("oleo_combustivel", "oleo_combustivel")):
        k = ("preco_energia", c, 2035)
        assert b[k] - a[k] == pytest.approx(custo * F["gj"][f], rel=1e-6)
    # o gás também muda de carteira; o etanol, de preço
    k = ("preco_energia", "gas_industrial", 2035)
    assert b[k] - a[k] == pytest.approx(custo * F["gj"]["gas"], rel=0.05)
    k = ("preco_consumidor", "diesel_b", 2035)
    m = b["mistura_biodiesel", "total", 2035]
    assert b[k] - a[k] == pytest.approx((1 - m) * custo * F["litro"]["diesel_a"], rel=1e-6)


def test_carbono_reduz_emissoes_e_encarece_a_tarifa(rodadas):
    a, p, t = (rodadas[c] for c in ("zero", "parcial", "todos"))
    k = ("emissoes", "total", 2035)
    assert t[k] < p[k] < a[k]
    k = ("eletricidade_geracao", "gas", 2035)
    assert t[k] < a[k]
    k = ("eletricidade_tarifa", "residencial", 2035)
    assert p[k] > a[k] and t[k] > a[k]
    assert t["transporte_volume", "gasolina_c", 2035] < a["transporte_volume", "gasolina_c", 2035]
    # quem não está coberto não paga
    for k in (("preco_consumidor", "gasolina_c", 2035), ("preco_energia", "glp", 2035)):
        assert p[k] == pytest.approx(a[k], rel=2e-3)
