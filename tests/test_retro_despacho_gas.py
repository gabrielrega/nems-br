"""Fase 5, etapa 3: teste retroativo do despacho e do balanço de gás."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.retro import eletricidade as el
from nemsbr.retro import gas as rg
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))


def _base(nome):
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _rodar(config, destino, ab=2010, **entradas):
    r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, {"retro_ano_base": ab, **entradas})
    r.anos = list(range(ab, 2026))
    pasta = r.executar(destino)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e.set_index(["variavel", "regiao", "setor", "ano"])["valor"].sort_index()


@pytest.fixture(scope="module")
def ons():
    return el.ler(RAIZ)


@pytest.fixture(scope="module")
def balanco():
    return rg.balanco(
        _base("ben/ben_consolidado.parquet"),
        _base("anp/ep_nacional_mensal.parquet"),
        _base("anp/gas_importacao_anual.parquet"),
        list(range(2010, 2026)),
    )


def test_base_do_ons_reproduz_a_calibracao_da_projecao(ons):
    """A mesma função, aplicada a 2025, dá os números de scripts/calibrar_eletricidade.py. O ONS
    revisou a afluência e o armazenamento de 2025 entre as duas coletas; nelas a folga é maior."""
    m, cap, _ = ons
    novo = el.subsistemas(m, cap, 2025, [2025])
    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    for s, c in cal["subsistemas"].items():
        assert novo[s]["carga"] == pytest.approx(c["carga"], rel=1e-3), s
        assert sum(novo[s]["mlt"]) == pytest.approx(sum(c["mlt"]), rel=0.02), s
        assert sum(novo[s]["ena"]) == pytest.approx(sum(c["ena"]), rel=0.12), s
        for g in ("gas", "carvao", "nuclear", "biomassa"):
            assert novo[s]["geracao_termica"][g] == pytest.approx(
                c["geracao_termica"][g], rel=1e-3, abs=0.01
            )
        assert novo[s]["armazenamento_final"] == pytest.approx(c["armazenamento_final"], rel=0.05)
        assert novo[s]["capacidade"]["gas"] == pytest.approx(c["capacidade"]["gas"], rel=1e-3)


def test_balanco_de_gas_fecha_com_os_usos(balanco):
    """Duas contas independentes da demanda: a oferta e a soma dos usos do BEN."""
    assert (balanco.demanda - balanco.demanda_usos).abs().max() < 1.5
    assert (balanco.gasoduto + balanco.gnl - balanco.importacao).abs().max() < 1e-9


def test_consumo_de_gas_por_mwh_e_estavel(ons, balanco):
    """DEM-8 supõe consumo térmico proporcional à geração a gás: a razão BEN/ONS fica estável, e a
    calibração da projeção (12 milhões m³/d do PDE para 4,3 GW médios) não cabe nela."""
    razao = (balanco.termico / (el.anual(ons[0]).gas / 1e3)).dropna()
    assert razao.loc[2015:].between(4.4, 5.0).all()
    lig = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    lig = lig["ligacoes"]
    assert lig["gas_termico_ano_base"] / lig["geracao_gas_ano_base"] * 1e3 < 3


@pytest.mark.parametrize("ab", [2010, 2012])
def test_portao_ano_base(ab, ons, balanco, tmp_path):
    e = _rodar("retro2010_eletricidade", tmp_path / "e", ab)["eletricidade_geracao", "BR"]
    y = el.anual(ons[0]).loc[ab]
    for f in ("hidro", "gas", "carvao", "oleo"):
        assert e[f, ab] == pytest.approx(y[f], rel=0.03), f
    assert e["deficit", ab] == pytest.approx(0, abs=1)
    g = _rodar("retro2010_gas", tmp_path / "g", ab)["gas_oferta", "BR"]
    for o in ("nacional", "gasoduto", "gnl"):
        assert g[o, ab] == pytest.approx(balanco.loc[ab, o], rel=1e-3), o


def test_reservatorios_do_modelo_nunca_baixam(ons, tmp_path):
    """O resultado principal, para não mudar sem aviso: ELE-3 impede o esvaziamento de 2012 a 2014,
    e com o nível observado o modelo gera água demais e deixa o gás no piso."""
    m = _rodar("retro2010_eletricidade", tmp_path / "m", renovaveis="geracao")
    arm = m["eletricidade_armazenamento", "BR", "total"]
    assert (arm.diff().dropna() > -1).all()
    assert el.armazenamento_final(ons[0])[2014] < 0.4 * arm[2014]
    o = _rodar(
        "retro2010_eletricidade", tmp_path / "o", renovaveis="geracao", armazenamento="realizado"
    )["eletricidade_geracao", "BR"]
    y = el.anual(ons[0])
    assert o["hidro"][2017] > 1.1 * y.hidro[2017]
    assert o["gas"][2017] < 0.5 * y.gas[2017]


def test_desconto_da_agua_so_usa_o_passado(ons):
    from avaliar_despacho import aproveitamento

    perda = el.agua_nao_usada(ons[0])
    x = perda.copy()
    x.loc[2019:] = 0.9
    assert aproveitamento(x, 2018) == aproveitamento(perda, 2018)
    assert perda.sum(axis=1).notna().all() and (perda.loc[2013:].mean() > 0.1).all()


def test_correcoes_reduzem_o_erro_das_termicas():
    """Partindo de 2016 e de 2019, só com o que se sabia na partida."""
    from avaliar_despacho import DESPACHAVEIS, VERSOES, realizado, simulacoes

    nomes = ["equação da projeção", "água não usada e piso mínimo"]
    sim = simulacoes({n: VERSOES[n] for n in nomes}, [2016, 2019])
    y = realizado().termica
    for b in (2016, 2019):
        e = [(sim[n][b][DESPACHAVEIS].sum(axis=1) - y).loc[b + 1 :].abs().mean() for n in nomes]
        assert e[1] < e[0]


def test_rodada_completa_liga_despacho_e_gas(tmp_path):
    e = _rodar("retro2010_completa", tmp_path)
    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/retro/calibracao_demandas_2010_ligada.yaml").read_text("utf-8")
    )["ligacoes"]
    for a in (2014, 2020):
        termico = (
            cal["gas_termico_ano_base"]
            * e["eletricidade_geracao", "BR", "gas", a]
            / cal["geracao_gas_ano_base"]
        )
        outros = (
            cal["gas_nao_termico_ano_base"]
            * e["demanda_final_fonte", "BR", "gas_natural", a]
            / cal["gas_consumo_final_ano_base"]
        )
        assert e["gas_demanda", "BR", "total", a] == pytest.approx(termico + outros, rel=0.01)
