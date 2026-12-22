"""Fase 5, etapa 2: teste retroativo com preços endógenos."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.retro import comparacao as cmp
from nemsbr.retro import historico as h
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CONFIG = "config/rodadas/retro2010_precos.yaml"


def _base(nome):
    return pd.read_parquet(RAIZ / "dados/base" / nome)


def _motores(ab):
    return pd.read_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_nenhuma.parquet")


@pytest.fixture(scope="module", params=[2010, 2012])
def rodada(request, tmp_path_factory):
    ab = request.param
    r = Rodada(CONFIG, RAIZ, {"retro_ano_base": ab})
    r.anos = list(range(ab, 2026))
    pasta = r.executar(tmp_path_factory.mktemp(f"p{ab}"))
    f2 = yaml.safe_load(
        (RAIZ / f"dados/parametros/retro/calibracao_fase2_{ab}.yaml").read_text("utf-8")
    )
    estado = pd.read_parquet(pasta / "estado.parquet")
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    return ab, estado, conv, f2


def test_converge_e_reproduz_os_precos_do_ano_base(rodada):
    ab, estado, conv, f2 = rodada
    assert conv.convergiu.all()
    p = cmp.precos(estado, _motores(ab), f2["regioes"])
    b = p[p.ano == ab]
    assert set(b.serie) == set(cmp.PRECOS)
    assert np.allclose(b.modelo, b.observado, rtol=1e-3)
    # depois do ano base o preço é do modelo, não o realizado
    assert not np.allclose(p[p.ano > ab].modelo, p[p.ano > ab].observado, rtol=1e-2)


def test_precos_do_modelo_seguem_as_equacoes(rodada):
    """PRC-3 e ETN-1 recalculadas fora do modelo, em 2018."""
    ab, estado, _, f2 = rodada
    v = estado.set_index(["variavel", "regiao", "setor", "ano"])["valor"]
    par = v["iem_preco_derivado", "BR", "oleo_diesel_importacao", 2018]
    par *= v["cambio", "BR", "total", 2018] / 158.987
    fixo = f2["regioes"]["SE"]["fixo_diesel_b"]
    diesel = fixo + (1 - v["mistura_biodiesel", "BR", "total", 2018]) * par
    assert v["preco_consumidor", "SE", "diesel_b", 2018] == pytest.approx(diesel, rel=1e-6)
    s_ref = f2["demanda_etanol_ano_base"] * v["referencia_transporte", "BR", "etanol", 2018]
    demanda = v["etanol_demanda", "BR", "total", 2018]
    etanol = f2["preco_etanol_ano_base"] * (demanda / s_ref) ** (1 / 0.75)
    assert v["preco_etanol", "BR", "total", 2018] == pytest.approx(etanol, rel=2e-3)


def test_o_espelho_nao_entrega_precos_realizados_na_etapa_2():
    c = {m.modulo: m for m in Rodada(CONFIG, RAIZ).contratos}["motores_realizados"]
    assert not {"preco_consumidor", "preco_energia", "preco_etanol"} & set(c.grava)
    etapa1 = Rodada("config/rodadas/retro2010.yaml", RAIZ).contratos[0]
    assert not {"brent", "cambio", "iem_preco_derivado"} & set(etapa1.grava)


def test_indice_da_oferta_de_etanol():
    of = _base("precos/oferta_etanol.parquet").set_index("ano")
    s = h.indice_oferta_etanol(of, 2010)
    assert s[2010] == 1
    assert (of.etanol_milho.loc[:2016] == 0).all() and of.etanol_milho[2025] > 9000
    # a divisão realizada entre açúcar e etanol não entra: só a do ano base
    outra = of.copy()
    outra.loc[2018, "etanol_cana"] *= 1.5
    assert h.indice_oferta_etanol(outra, 2010)[2018] == s[2018]
    # mais exportação deixa menos etanol no mercado interno
    outra.loc[2018, "exportacao_liquida"] += 1000
    assert h.indice_oferta_etanol(outra, 2010)[2018] < s[2018]


def test_precos_dos_produtores_cobrem_o_periodo():
    p = _base("precos/produtor_anual.parquet").pivot(index="ano", columns="produto", values="preco")
    assert list(p.index) == list(range(2002, 2026))
    assert p[["gasolina_a", "oleo_diesel"]].notna().all().all()
    assert p.biodiesel.first_valid_index() == 2022


def test_razao_de_importacao_do_ano():
    com = _base("anp/comercio_exterior_anual.parquet")
    brent = _base("eia/brent_historico.parquet").set_index("ano")["valor"]
    iem = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
    for p in ("gasolina_a", "oleo_diesel", "glp"):
        k = h.razao_importacao(com, brent, p, 2025)
        assert k == pytest.approx(iem["derivados"][f"{p}_importacao"]["k"], abs=1e-5)
    with pytest.raises(ValueError, match="sem importação"):
        h.razao_importacao(com, brent, "gasolina_a", 1990)


def test_erros_de_preco_contra_o_passeio_aleatorio():
    p = pd.DataFrame(
        {"serie": "x", "rotulo": "X", "ano": [2010, 2011], "modelo": [1.0, 1.1],
         "observado": [1.0, 2.0]}
    )  # fmt: skip
    e = cmp.erros_precos(p, 2010).loc["x"]
    assert e.mape == pytest.approx(45) and e.mape_rw == pytest.approx(50)
