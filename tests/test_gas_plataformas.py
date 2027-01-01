"""Gás das plataformas separado do das refinarias (DEM-17)."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.dados import gas_plataformas as gp
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml").read_text("utf-8"))


def _ler(nome):
    return pd.read_parquet(RAIZ / "dados/base" / nome)


@pytest.fixture(scope="module")
def estado(tmp_path_factory):
    r = Rodada("config/rodadas/fase5.yaml", RAIZ)
    r.anos = [2026, 2027, 2028]
    pasta = r.executar(tmp_path_factory.mktemp("plat"))
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor


def test_ben_e_anp_coincidem_ate_2024():
    c = gp.consumo_proprio(_ler("anp/ep_nacional_mensal.parquet"))
    for ano, x in gp.UMIDO_BEN.items():
        if ano < 2025:
            assert sum(x) == pytest.approx(c[ano], rel=0.005)
    assert c[2025] - sum(gp.UMIDO_BEN[2025]) > 1000  # o BEN 2026 não fecha com a ANP


def test_parte_das_plataformas_cabe_no_setor_energetico():
    ben, ep = _ler("ben/ben_consolidado.parquet"), _ler("anp/ep_nacional_mensal.parquet")
    g = CAL["setores"]["setor_energetico"]["grupos"]["gas_natural"]
    assert g["plataformas"] == pytest.approx(gp.pela_anp(ben, ep, 2025), abs=1e-3)
    assert 0 < g["plataformas"] < g["base"]


def test_ano_base_usa_a_anp_e_nao_mexe_no_resto():
    """O que o BEN 2026 não tem entra no setor energético e no consumo final, e só ali."""
    ben, ep = _ler("ben/ben_consolidado.parquet"), _ler("anp/ep_nacional_mensal.parquet")
    falta = gp.falta_no_ben(ben, ep, 2025)
    assert 1000 < falta < 1060  # mil tep
    assert gp.falta_no_ben(ben, ep, 2024) == 0
    g = CAL["setores"]["setor_energetico"]["grupos"]["gas_natural"]
    fase4 = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    g4 = fase4["setores"]["setor_energetico"]["grupos"]["gas_natural"]
    assert g["base"] == pytest.approx(g4["base"] + falta, abs=2e-3)
    # as refinarias ficam como no BEN
    refinarias = g4["base"] - gp.no_setor_energetico(ben, ep, 2025)
    assert g["base"] - g["plataformas"] == pytest.approx(refinarias, abs=2e-3)
    k = "gas_consumo_final_ano_base"
    assert CAL["ligacoes"][k] == pytest.approx(fase4["ligacoes"][k] + falta, abs=2e-3)
    novo = gp.completar_ben(ben, ep)
    assert (novo.valor != ben.valor).sum() == 1
    assert (novo.valor - ben.valor).sum() == pytest.approx(falta)


def test_gas_das_plataformas_segue_o_consumo_proprio(estado):
    g = CAL["setores"]["setor_energetico"]["grupos"]["gas_natural"]
    e = CAL["energetico"]
    for ano in (2026, 2027, 2028):
        proprio = estado["gas_destino", "consumo_proprio", ano] / e["consumo_proprio_ano_base"]
        carga = sum(estado["refino_carga", r, ano] for r in e["refinarias"])
        plat = estado["gas_plataformas", "total", ano]
        assert plat == pytest.approx(g["plataformas"] * proprio, rel=2e-3)
        resto = (g["base"] - g["plataformas"]) * carga / e["carga_refino_ano_base"]
        total = estado["demanda_setor_energetico", "gas_natural", ano]
        assert total == pytest.approx(plat + resto, rel=2e-3)


def test_gas_das_plataformas_fica_fora_do_mercado(estado):
    lig = CAL["ligacoes"]
    plat25 = lig["gas_plataformas_ano_base"]
    for ano in (2026, 2028):
        gas = estado["demanda_final_fonte", "gas_natural", ano]
        gas -= estado["gas_plataformas", "total", ano]
        nao_termico = lig["gas_nao_termico_ano_base"] * gas
        nao_termico /= lig["gas_consumo_final_ano_base"] - plat25
        termico = estado["eletricidade_geracao", "gas", ano] / lig["geracao_gas_ano_base"]
        demanda = nao_termico + lig["gas_termico_ano_base"] * termico
        demanda += estado["hidrogenio_gas", "total", ano]
        indice = demanda / lig["gas_demanda_mercado_ano_base"]
        assert estado["gas_indice_demanda", "total", ano] == pytest.approx(indice, rel=5e-3)
