"""Fase 5: renováveis (RFM-BR) e diesel dos caminhões pela atividade (TDM-8)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.emm.expansao import custo_degraus
from nemsbr.rfm.renovaveis import difundir, mercado
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
PAR = RAIZ / "dados/parametros"
REN = yaml.safe_load((PAR / "calibracao_renovaveis.yaml").read_text("utf-8"))
ECP = yaml.safe_load((PAR / "calibracao_expansao.yaml").read_text("utf-8"))
FRETE = yaml.safe_load((PAR / "calibracao_frete.yaml").read_text("utf-8"))
GD = pd.read_parquet(RAIZ / "dados/base/pde2035/geracao_distribuida.parquet").set_index("ano")
NOVA = "eletricidade_capacidade_nova"


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("rfm")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


def _rodar(raiz, saida, fim=2035, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
    r.anos = list(range(2025, fim + 1))
    pasta = r.executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref", fim=2050)


@pytest.fixture(scope="module")
def moderado(raiz):
    return _rodar(raiz, "mod", custo_renovaveis="moderado")


def test_mercado_e_difusao():
    c = REN["geracao_distribuida"]
    assert mercado(c, 2030, 2.0) > mercado(c, 2030, 4.0)
    assert difundir(50.0, 100.0, 0.05, 0.1) > 50.0
    assert difundir(50.0, 40.0, 0.05, 0.1) == 50.0  # o mercado encolhe e ninguém desinstala


def test_geracao_distribuida_segue_o_pde_e_cresce_depois(ref):
    n = ref["geracao_distribuida", "capacidade", :] / 1e3
    for ano in (2025, 2030, 2035):
        assert n[ano] == pytest.approx(GD.referencia[ano] / 1e3, rel=0.03)
    assert n[2050] > 1.2 * n[2035]
    solar = REN["solar"]
    esperado = (solar["centralizada_contratada"][2035] + 1e3 * n[2050]) / solar[
        "capacidade_ano_base"
    ]
    assert ref["eletricidade_indice_capacidade", "solar", 2050] == pytest.approx(esperado)


def test_custo_menor_acelera_a_geracao_distribuida(ref, moderado):
    v = ("geracao_distribuida", "capacidade", 2035)
    assert moderado[v] > 1.05 * ref[v]
    t = ("geracao_distribuida_retorno", "total", 2035)
    assert moderado[t] < ref[t] < REN["geracao_distribuida"]["retorno_ano_base"]
    assert (
        moderado["eletricidade_custo_expansao", "total", 2035]
        < ref["eletricidade_custo_expansao", "total", 2035]
    )


def test_degraus_do_recurso_em_custo_crescente():
    assert custo_degraus(150.0, [(100.0, 0.0), (100.0, 10.0), (None, 30.0)]) == 500.0
    assert custo_degraus(250.0, [(100.0, 0.0), (100.0, 10.0), (None, 30.0)]) == 2500.0
    for por_sub in REN["recurso"].values():
        for lista in por_sub.values():
            extras = [d["investimento_anual_extra"] + d["encargos_extra"] for d in lista]
            assert extras == sorted(extras) and extras[0] == 0
            assert lista[-1]["mw"] is None  # o último degrau é aberto: encarece, não proíbe


def test_anuidade_e_a_do_ano_de_cada_safra(ref):
    """Com o custo caindo, a anuidade média fica entre a do custo de 2050 e a dos degraus caros."""
    c = ECP["fontes"]["solar"]
    media = (
        1e3
        * ref["eletricidade_anuidade_nova", "solar", 2050]
        / ref["eletricidade_capacidade_nova", "solar", 2050]
    )
    queda = 1 - REN["custo"]["conservador"]["solar"][2050]
    assert c["anuidade"] - queda * c["investimento_anual"] < media < c["anuidade"]
    gas = ref["eletricidade_anuidade_nova", "gas", 2050] / ref[NOVA, "gas", 2050]
    assert 1e3 * gas == pytest.approx(ECP["fontes"]["gas"]["anuidade"], rel=1e-3)


def test_diesel_segue_a_atividade_e_a_ferrovia(raiz, ref):
    x = sum(w * ref["atividade_indice", s, 2035] for s, w in FRETE["pesos"].items())
    rodovia = FRETE["parcela_rodoviaria"]
    w = FRETE["parcela_caminhoes"]
    fator = 1 - w + w * rodovia[2035] / rodovia[2025]
    vol = ref["transporte_volume", "diesel_b", :]
    assert vol[2035] / vol[2025] == pytest.approx(x * fator, rel=1e-3)
    sem = _rodar(raiz, "ferrovia", fim=2030, ferrovia="constante", ganho_caminhoes=0)
    assert sem["transporte_volume", "diesel_b", 2030] > vol[2030]
    efic = _rodar(raiz, "caminhoes", fim=2030, ganho_caminhoes=2)
    assert efic["transporte_volume", "diesel_b", 2030] < 0.95 * vol[2030]
