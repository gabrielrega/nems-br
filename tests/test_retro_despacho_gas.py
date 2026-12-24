"""Fase 5, etapa 3: teste retroativo do despacho e do balanço de gás."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.emm import calibracao as ec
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
    calibração da projeção (BEN) cabe nela; o número do PDE (12 milhões m³/d) não cabia."""
    razao = (balanco.termico / (el.anual(ons[0]).gas / 1e3)).dropna()
    assert razao.loc[2015:].between(4.4, 5.0).all()
    lig = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
    lig = lig["ligacoes"]
    geracao = lig["geracao_gas_ano_base"] / 1e3
    assert lig["gas_termico_ano_base"] / geracao == pytest.approx(razao[2025], rel=0.01)
    assert lig["gas_termico_pde_ano_base"] / geracao < 3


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
    """Pendência conhecida, para não mudar sem aviso: ELE-3 impede o esvaziamento de 2012 a 2014."""
    m = _rodar("retro2010_eletricidade", tmp_path, renovaveis="geracao")
    arm = m["eletricidade_armazenamento", "BR", "total"]
    assert (arm.loc[2011:].diff().dropna() > -1).all()  # 2011 parte do nível observado em 2010
    assert el.armazenamento_final(ons[0])[2014] < 0.6 * arm[2014]


def test_parametros_do_despacho_so_usam_o_passado(ons):
    m = ons[0]
    futuro = m.index.get_level_values("ano") > 2018
    x = m.copy()
    x[futuro] *= 3
    for f in (
        lambda y: ec.aproveitamento(ec.agua_nao_usada(y), 2018),
        lambda y: ec.piso_minimo(y, "SE", 2018),
        lambda y: ec.afluencia_relativa(y, 2018),
    ):
        assert f(x) == f(m)
    with pytest.raises(ValueError, match="faltam anos"):
        ec.aproveitamento(ec.agua_nao_usada(m), 2008)


def test_projecao_usa_as_correcoes(ons):
    """A calibração da projeção tem os parâmetros que o histórico dá para 2025."""
    m = ons[0]
    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8")
    )
    usa, rel = ec.aproveitamento(ec.agua_nao_usada(m), 2025), ec.afluencia_relativa(m, 2025)
    for s, c in cal["subsistemas"].items():
        assert c["aproveitamento_ena"] == usa[s] < 0.9
        assert c["afluencia_relativa"] == rel[s]
        assert c["piso_termico"] == ec.piso_minimo(m, s, 2025)
        for g, piso in c["piso_termico"].items():
            assert all(a <= b + 1e-2 for a, b in zip(piso, c["geracao_termica"][g], strict=True))


def test_correcoes_reduzem_o_erro_por_origem_movel():
    """O resultado que justificou a mudança, com todas as partidas."""
    from avaliar_despacho import DESPACHAVEIS, VERSOES, avaliar, realizado, simulacoes

    nomes = ["anterior", "projeção"]
    sim, y = simulacoes({n: VERSOES[n] for n in nomes}), realizado()
    termicas = avaliar(sim, y.termica, DESPACHAVEIS).iloc[:, 0]
    hidro = avaliar(sim, y.hidro, ["hidro"]).iloc[:, 0]
    assert termicas["projeção"] < 0.7 * termicas["anterior"]
    assert hidro["projeção"] < 0.7 * hidro["anterior"]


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
