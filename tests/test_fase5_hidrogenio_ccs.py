"""Hidrogênio (HMM-BR) e captura de CO2 (CCATS-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.ccats.captura import custo_total
from nemsbr.hmm.hidrogenio import custos, degrau, parcelas
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/hidrogenio_ccs.yaml").read_text("utf-8"))
RODADAS = {
    "zero": {},
    "caro": {"cenario_carbono": "aie_nze"},
    "parada": {"cenario_amonia": "parada", "projeto_fs": "nao"},
}


@pytest.fixture(scope="module")
def rodadas(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("h2")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    out = {}
    for nome, entradas in RODADAS.items():
        r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
        r.anos = [a for a in r.anos if a <= 2037]
        e = pd.read_parquet(r.executar(raiz / nome, trilha=False) / "estado.parquet")
        out[nome] = e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()
    return out


def test_custos_e_escolha():
    livre = custos(CAL, 2025, 10.0, 0.10, 0.0, 30.0)
    assert min(livre, key=livre.get) == "smr"
    caro = custos(CAL, 2035, 10.0, 0.10, 200.0, 30.0)
    assert min(caro, key=caro.get) == "smr_ccs"
    barata = custos(CAL, 2035, 30.0, 0.01, 0.0, 30.0)
    assert min(barata, key=barata.get) == "eletrolise"
    p = parcelas(livre, 0.1)
    assert sum(p.values()) == pytest.approx(1) and p["smr"] > 0.99
    assert degrau({2026: 75.0, 2030: 167.0}, 2025) == 0
    assert degrau({2026: 75.0, 2030: 167.0}, 2031) == 167


def test_etanol_e_a_captura_mais_barata():
    c = custo_total(CAL)
    assert c["etanol"] < c["hidrogenio"] < c["siderurgia"]
    assert c["etanol"] == pytest.approx(71, abs=1)


def test_sem_preco_so_o_projeto_em_obra(rodadas):
    e = rodadas["zero"]
    assert e["co2_capturado", "total", 2026] == 0
    assert e["co2_capturado", "total", 2035] == pytest.approx(0.423, abs=0.02)
    assert rodadas["parada"]["co2_capturado", "total"].max() < 0.02


def test_producao_atende_a_demanda(rodadas):
    for e in rodadas.values():
        producao = e["hidrogenio_producao"].groupby("ano").sum()
        assert (producao - e["hidrogenio_demanda", "total"]).abs().max() < 1e-6


def test_amonia_soma_gas(rodadas):
    """75 mil t de hidrogênio pedem perto de 1 milhão de m³/d."""
    d = rodadas["zero"]["gas_demanda", "total", 2026]
    assert d - rodadas["parada"]["gas_demanda", "total", 2026] == pytest.approx(0.99, abs=0.1)


def test_preco_de_carbono_traz_captura(rodadas):
    e = rodadas["caro"]
    assert e["co2_capturado", "total", 2037] > 10
    fecha = e["emissoes", "total_com_coque"] - e["co2_capturado", "total"]
    assert (fecha - e["emissoes_liquidas", "total_com_coque"]).abs().max() < 1e-6
    assert e["captura_fracao"].max() <= CAL["captura"]["fracao_maxima"]


def test_entradas_invalidas():
    for k in ("cenario_amonia", "projeto_fs"):
        r = Rodada("config/rodadas/fase5.yaml", RAIZ, {k: "talvez"})
        r.anos = [2026]
        with pytest.raises(ValueError, match=k):
            r.executar(trilha=False)
