import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nucleo.contratos import ErroContrato
from nucleo.rodada import Rodada


def test_gerador_e_deterministico_e_positivo():
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=3)
    a, b = brent.gerar(p), brent.gerar(p)
    pd.testing.assert_frame_equal(a, b)
    assert (a["valor"] > 0).all()
    assert a["ano"].tolist() == list(range(2025, 2051))
    assert a.loc[0, "valor"] == pytest.approx(70.0)


def test_sem_volatilidade_converge_ao_longo_prazo():
    p = brent.ParametrosBrent(
        nivel_inicial=100,
        nivel_longo_prazo=60,
        velocidade=0.5,
        volatilidade=0.0,
        inicio=2025,
        fim=2060,
    )
    s = brent.gerar(p)
    assert s["valor"].iloc[-1] == pytest.approx(60, rel=1e-3)
    assert s["valor"].is_monotonic_decreasing


def test_choque_muda_o_ano_indicado():
    base = brent.ParametrosBrent(volatilidade=0.0, inicio=2025, fim=2030)
    choque = brent.ParametrosBrent(volatilidade=0.0, inicio=2025, fim=2030, choques={2027: 0.5})
    a, b = brent.gerar(base), brent.gerar(choque)
    assert a["valor"].iloc[:2].tolist() == b["valor"].iloc[:2].tolist()
    assert b["valor"].iloc[2] == pytest.approx(a["valor"].iloc[2] * 1.5, rel=1e-2)


@pytest.mark.parametrize(
    "kw",
    [
        {"fim": 2020},
        {"nivel_inicial": -1},
        {"velocidade": 1.5},
        {"choques": {2026: -1.0}},
    ],
)
def test_parametros_invalidos(kw):
    with pytest.raises(ValueError):
        brent.gerar(brent.ParametrosBrent(**kw))


def test_salvar_e_carregar(tmp_path):
    p = brent.ParametrosBrent(inicio=2025, fim=2030)
    brent.salvar("teste", brent.gerar(p), p, tmp_path)
    serie, meta = brent.carregar("teste", tmp_path)
    assert meta["origem"] == "sintetico"
    assert brent.listar(tmp_path) == ["teste"]
    with pytest.raises(ValueError):
        brent.salvar("Nome Ruim!", serie, p, tmp_path)


def test_rodada_do_mvp_ponta_a_ponta(raiz_tmp):
    pasta = Rodada("config/rodadas/mvp_fase1.yaml", raiz_tmp).executar(raiz_tmp / "saida")
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    assert conv["convergiu"].all()
    estado = pd.read_parquet(pasta / "estado.parquet")
    assert set(estado["variavel"]) == {
        "brent",
        "comercio_volume",
        "iem_preco_pesado_acido",
        "iem_preco_petroleo",
        "iem_preco_derivado",
        "comercio_valor",
    }
    man = yaml.safe_load((pasta / "manifesto.yaml").read_text(encoding="utf-8"))
    assert man["entradas"]["cenario_brent"] == "referencia"
    assert "dados/entradas/brent/referencia.parquet" in man["hashes"]


def test_rodada_com_cenario_inexistente(raiz_tmp):
    r = Rodada("config/rodadas/mvp_fase1.yaml", raiz_tmp, {"cenario_brent": "nao_existe"})
    with pytest.raises(ErroContrato, match="não encontrada"):
        r.executar(raiz_tmp / "saida")


def test_espelho_recusa_horizonte_maior_que_a_fonte(raiz_tmp):
    cfg = raiz_tmp / "config" / "rodadas" / "mvp_fase1.yaml"
    dados = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    dados["anos"]["fim"] = 2060
    cfg.write_text(yaml.safe_dump(dados), encoding="utf-8")
    with pytest.raises(ErroContrato, match="não cobre"):
        Rodada("config/rodadas/mvp_fase1.yaml", raiz_tmp).executar(raiz_tmp / "saida")
