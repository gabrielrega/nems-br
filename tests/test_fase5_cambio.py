"""Câmbio real como cenário (CAM-1): hipótese da rodada, com efeito nos preços e no investimento."""

import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.mam.cambio import nivel_final, trajetoria
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_cambio.yaml").read_text("utf-8"))
REN = yaml.safe_load((RAIZ / "dados/parametros/calibracao_renovaveis.yaml").read_text("utf-8"))


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("cambio")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


@pytest.fixture(scope="module")
def rodadas(raiz):
    out = {}
    for c in ("referencia", "valorizado", "desvalorizado"):
        r = Rodada("config/rodadas/fase5.yaml", raiz, {"cenario_cambio": c})
        r.anos = [a for a in r.anos if a <= 2032]
        e = pd.read_parquet(r.executar(raiz / c) / "estado.parquet")
        e = e[e.regiao == "BR"]
        out[c] = e.set_index(["variavel", "setor", "ano"]).valor.sort_index()
    return out


def test_cenario_por_nome_ou_numero():
    base = CAL["cambio_ano_base"]
    assert nivel_final(CAL, None) == nivel_final(CAL, "referencia") == base
    assert nivel_final(CAL, "valorizado") < base < nivel_final(CAL, "desvalorizado")
    assert nivel_final(CAL, 4.8) == nivel_final(CAL, "4,8") == 4.8
    with pytest.raises(ValueError, match="deve ser"):
        nivel_final(CAL, "forte")
    with pytest.raises(ValueError, match="fora de"):
        nivel_final(CAL, 0.5)


def test_trajetoria_chega_em_linha_reta_no_log():
    base = CAL["cambio_ano_base"]
    assert trajetoria(CAL, 4.0, 2026) == base
    assert trajetoria(CAL, 4.0, 2028) == pytest.approx(math.sqrt(4.0 * base))
    assert trajetoria(CAL, 4.0, 2030) == trajetoria(CAL, 4.0, 2050) == pytest.approx(4.0)


def test_referencia_e_o_nivel_do_ano_base(rodadas):
    e = rodadas["referencia"]["cambio", "total", :]
    assert (e == CAL["cambio_ano_base"]).all()
    f2 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
    assert CAL["cambio_ano_base"] == pytest.approx(f2["cambio_ano_base"], abs=1e-6)


def test_cambio_move_precos_demanda_e_investimento(rodadas):
    ref, forte, fraco = (rodadas[c] for c in ("referencia", "valorizado", "desvalorizado"))
    for k in (
        ("paridade_importacao", "gasolina_a", 2032),
        ("preco_energia", "glp", 2032),
        ("renovaveis_custo", "solar", 2032),
        ("etanol_demanda", "total", 2032),  # o etanol ganha da gasolina quando ela encarece
    ):
        assert forte[k] < ref[k] < fraco[k], k
    for k in (
        ("transporte_volume", "gasolina_c", 2032),
        ("geracao_distribuida", "capacidade", 2032),
    ):
        assert forte[k] > ref[k] > fraco[k], k
    m = REN["parcela_importada"]["solar"]
    e = forte["cambio", "total", 2032] / CAL["cambio_ano_base"]
    k = ("renovaveis_custo", "solar", 2032)
    assert forte[k] / ref[k] == pytest.approx(1 + m * (e - 1), rel=1e-6)
    # em dólar, o preço quase não muda: o câmbio não mexe no mercado mundial
    k = ("iem_preco_derivado", "gasolina_a_importacao", 2032)
    assert forte[k] == pytest.approx(ref[k], rel=0.01)
