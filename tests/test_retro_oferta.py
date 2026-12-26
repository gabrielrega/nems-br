"""Fase 5, etapa 3: teste retroativo da oferta (refino)."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.lfmm.refino import resolver_refino
from nemsbr.retro import oferta as of
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
REFINARIAS = of.refinarias_modelo(RAIZ)


@pytest.fixture(scope="module")
def dados():
    return of.ler_dados(RAIZ)


@pytest.fixture(scope="module")
def capacidade():
    return pd.read_parquet(RAIZ / "dados/base/anp/refino_capacidade_anual.parquet")


def _rodar(config, ab, utilizacao, destino):
    r = Rodada(
        f"config/rodadas/{config}.yaml", RAIZ, {"retro_ano_base": ab, "utilizacao": utilizacao}
    )
    r.anos = list(range(ab, 2026))
    pasta = r.executar(destino)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    return pd.read_parquet(pasta / "estado.parquet")


@pytest.fixture(scope="module", params=[2010, 2012])
def isolado(request, tmp_path_factory, dados):
    ab = request.param
    obs = of.realizado(dados, REFINARIAS, list(range(ab, 2026)))
    t = {
        u: of.comparar(_rodar("retro2010_refino", ab, u, tmp_path_factory.mktemp(f"{u}{ab}")), obs)
        for u in ("fixa", "realizada")
    }
    return ab, t


def test_capacidade_da_anp(capacidade):
    """Totais publicados no Anuário (mil b/d) e uma linha por refinaria e ano."""
    t = capacidade.groupby("ano").capacidade.sum()
    assert list(t.index) == list(range(2005, 2026))
    for ano, v in {2010: 2092.6, 2014: 2352.2, 2025: 2423.5}.items():
        assert t[ano] == pytest.approx(v, abs=0.1)
    assert not capacidade.duplicated(["ano", "refinaria"]).any()


def test_capacidade_efetiva_da_rnest(capacidade, dados):
    """Licença ambiental e, no ano de entrada, só os meses com carga."""
    c = of.capacidade_efetiva(capacidade, dados, list(range(2010, 2026)))
    assert c.rnest[2013] == 0 and c.rnest[2015] == 70 and c.rnest[2025] == pytest.approx(100.008)
    p = dados.processamento
    p = p[(p.refinaria == "rnest") & (p.ano == 2014)].groupby("mes").m3.sum()
    assert c.rnest[2014] == pytest.approx(70 * (p > 0).sum() / 12)
    assert c.replan[2025] == pytest.approx(434, abs=0.1)
    assert not c.isna().any().any()


def test_consumo_de_bordo_conserva_o_comercio(dados):
    bruto = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    for col in ("volume_m3", "valor_usd", "mil_bbl_dia"):
        a = bruto.groupby(["ano", "operacao"])[col].sum()
        b = dados.comercio.groupby(["ano", "operacao"])[col].sum()
        assert np.allclose(a, b)
    assert not set(of.CONSUMO_DE_BORDO) & set(dados.comercio.produto_id)


@pytest.mark.parametrize("sempre, carga", [(False, 0.0), (True, 100.0)])
def test_refinaria_com_balanco_incompleto_opera(sempre, carga):
    """Rendimentos que somam 0,4 dão margem negativa: só a marca mantém a refinaria aberta."""
    r = resolver_refino(
        {"r": {"limite": 100.0, "phi": 1.0, "rend": {"diesel": 0.4}, "sempre_opera": sempre}},
        ["diesel"],
        {"diesel": 60.0},
        {},
        {},
        {"diesel": 100.0},
        {"diesel": 90.0},
        p_nac=60.0,
        p_imp=65.0,
        s_max=1.0,
        petroleo_disponivel=1e6,
    )
    assert r["carga"]["r"] == pytest.approx(carga, abs=1e-6)


def test_refino_reproduz_o_ano_base(isolado):
    ab, t = isolado
    for df in t.values():
        b = df[df.ano == ab]
        assert len(b) > 60
        assert (b.modelo - b.observado).abs().max() < 0.05  # mil b/d ou mil m³


def test_utilizacao_observada_reproduz_a_carga(isolado):
    """Com a utilização observada, a carga de cada refinaria é a da ANP em todos os anos; com a do
    ano base, não."""
    ab, t = isolado
    for u, igual in (("realizada", True), ("fixa", False)):
        c = t[u][(t[u].variavel == "refino_carga") & t[u].setor.isin(REFINARIAS)]
        assert np.allclose(c.modelo, c.observado, atol=0.05) == igual


def test_producao_segue_os_rendimentos_do_ano_base(isolado):
    """REF-5 recalculada fora do modelo, em 2020: o óleo combustível segue os rendimentos, e o que
    passa entre QAV, diesel, nafta e gasolina (REF-11 e REF-12) não muda a soma dos quatro."""
    ab, t = isolado
    cal = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_refino_{ab}.yaml").read_text("utf-8")
    )
    v = t["fixa"].set_index(["variavel", "setor", "ano"]).modelo

    def pelos_rendimentos(p):
        return cal["producao_outros"][p] + sum(
            c["rendimentos"][p] * v["refino_carga", r, 2020] * 366 / 6.289811
            for r, c in cal["refinarias"].items()
        )

    producao = v["refino_producao"].xs(2020, level="ano")
    assert producao["oleo_combustivel"] == pytest.approx(
        pelos_rendimentos("oleo_combustivel"), rel=1e-5
    )
    trocam = ["querosene_de_aviacao", "oleo_diesel", "nafta", "gasolina_a"]
    assert producao[trocam].sum() == pytest.approx(sum(map(pelos_rendimentos, trocam)), rel=1e-5)


def test_rodada_integrada(tmp_path):
    """A carga do modelo chega ao setor energético e a demanda do transporte chega ao refino."""
    e = _rodar("retro2010_oferta", 2010, "fixa", tmp_path)
    v = e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"]
    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/retro/calibracao_refino_2010.yaml").read_text("utf-8")
    )
    gasolina = v["transporte_volume", "gasolina_c", 2018] * (1 - v["mistura_anidro", "total", 2018])
    assert v["derivados_demanda", "gasolina_a", 2018] == pytest.approx(
        gasolina + cal["residuo_demanda"]["gasolina_a"], rel=1e-4
    )
    # nesta rodada só o LFMM-BR grava a carga: em 2018 ela é a do modelo, bem acima da realizada
    assert v["refino_carga", "total", 2018] > 1900
