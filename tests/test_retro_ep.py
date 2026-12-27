"""Fase 5, etapa 3: teste retroativo do E&P com as edições passadas do PDE."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from nemsbr.hsm import calibracao as ce
from nemsbr.hsm import edicoes as ed
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

EDICOES = {2010: 2019, 2012: 2021, 2015: 2024}


@pytest.fixture(scope="module")
def producao():
    return pd.read_parquet(RAIZ / "dados/base/pde_edicoes/producao.parquet")


@pytest.fixture(scope="module")
def anp():
    return pd.read_parquet(RAIZ / "dados/base/anp/ep_nacional_mensal.parquet")


def _rodar(config, ab, destino):
    r = Rodada(f"config/rodadas/{config}.yaml", RAIZ, {"retro_ano_base": ab})
    r.anos = list(range(ab, 2026))
    pasta = r.executar(destino)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e.set_index(["variavel", "regiao", "setor", "ano"])["valor"].sort_index()


@pytest.fixture(scope="module", params=[2010, 2012, 2015])
def isolado(request, tmp_path_factory):
    ab = request.param
    return ab, _rodar("retro_ep", ab, tmp_path_factory.mktemp(f"ep{ab}"))


TABELA = """Tabela 9 – Previsão
RECURSO:
2010(*)
2011
2012
milhões de barris diários
União
-
-
0,1
RT
2,0
2,1
2,2
TOTAL
2,0
2,1
2,3
Fonte: EPE
RT
9,9
9,9
9,9
"""


def test_leitura_das_tabelas():
    t = ed.ler_tabela(TABELA, "Tabela 9", 2010, 2012)
    assert t.nao_descoberto_uniao.tolist() == [0.0, 0.0, 0.1]
    assert t.reserva.tolist() == [2.0, 2.1, 2.2]  # para no total: não lê a tabela seguinte
    assert t.total.tolist() == [2.0, 2.1, 2.3]
    ed.conferir(t, 0.001)
    with pytest.raises(ValueError, match="não somam"):
        ed.conferir(t.assign(total=t.total + 0.1), 0.001)
    with pytest.raises(ValueError, match="não tem a tabela"):
        ed.ler_tabela(TABELA, "Tabela 8", 2010, 2012)
    with pytest.raises(ValueError, match="cabeçalho"):
        ed.ler_tabela(TABELA, "Tabela 9", 2011, 2013)
    so_total = "Tabela 7\nAno\n2010\n2011\n57,630\n71,125\nFonte: EPE\n"
    assert ed.ler_tabela(so_total, "Tabela 7", 2010, 2011).total.tolist() == [57.63, 71.125]


def test_leitura_dos_graficos():
    """A página repete a curva da edição anterior: os extremos dizem qual é a certa."""
    texto = "PDE 9\n3,0\n3,3\n4,9\n3,4\n3,5\n4,9\n0\n1\n"
    t = ed.ler_rotulos(texto, "PDE 9", 2022, 2024, (3.0, 4.9))
    assert t.total.tolist() == [3.0, 3.3, 4.9]
    with pytest.raises(ValueError, match="0 sequências"):
        ed.ler_rotulos(texto, "PDE 9", 2022, 2024, (3.1, 4.9))


def test_base_das_edicoes(producao):
    """Valores publicados e cobertura: 13 edições, dez ou onze anos cada."""
    t = producao[producao.classe == "total"].set_index(["produto", "edicao", "ano"]).valor
    for chave, v in {
        ("petroleo", 2019, 2019): 5.113,
        ("petroleo", 2021, 2012): 2.252,
        ("petroleo", 2024, 2024): 5.109,
        ("petroleo", 2029, 2025): 4.297,
        ("petroleo", 2032, 2022): 3.0,
        ("gas_liquido", 2019, 2010): 57.63,
        ("gas_liquido", 2030, 2030): 140.3,
        ("gas_bruto", 2021, 2021): 235.844,
    }.items():
        assert t[chave] == pytest.approx(v, abs=1e-3)
    n = t.groupby(["produto", "edicao"]).size()
    assert n.between(10, 11).all() and len(n["petroleo"]) == len(n["gas_liquido"]) == 13
    assert not producao.duplicated(["edicao", "produto", "classe", "ano"]).any()


def test_extrapolacao():
    s = pd.DataFrame(
        {"reserva": np.linspace(10, 5, 6), "contingente": np.linspace(0, 5, 6)},
        index=range(2014, 2020),
    )
    x = ce.estender(s, 2014, 2019, 2030)
    assert x.loc[2014:2019].equals(s)
    assert x.reserva[2024] == pytest.approx(2.5)  # mais cinco anos à mesma taxa
    assert x.contingente[2022] == pytest.approx(8) and x.contingente[2030] == pytest.approx(10)


def test_gas_por_classe_soma_o_liquido(producao):
    g = ce.edicao(producao, 2021)["gas"]
    assert g.loc[2021].sum() == pytest.approx(164.337)
    assert g.reserva[2021] / g.loc[2021].sum() == pytest.approx(107.541 / 235.844, rel=1e-3)


def test_portao_ano_base_igual_a_anp(isolado, anp):
    ab, e = isolado
    obs = ce.realizado(anp, [ab]).loc[ab]
    assert e["producao_petroleo", "BR", "total", ab] == pytest.approx(obs.petroleo, rel=1e-5)
    assert e["producao_gas_liquida", "BR", "total", ab] == pytest.approx(obs.gas, rel=1e-5)


def test_so_as_classes_novas_respondem_ao_brent(isolado):
    """O Brent de 2015 a 2021 ficou abaixo do que o PDE supunha: de 2020 em diante a produção
    das classes sem projeto fica abaixo da referência, e a reserva não muda."""
    ab, e = isolado
    ref, mod = e["ep_referencia_petroleo", "BR"], e["producao_petroleo_classe", "BR"]
    for ano in range(2020, 2026):
        assert (
            e["ep_preco_esperado", "MUNDO", "total", ano]
            < (e["ep_preco_esperado", "MUNDO", "referencia", ano])
        )
        assert mod["contingente", ano] < ref["contingente", ano]
        assert mod["reserva", ano] == pytest.approx(ref["reserva", ano])
    # a expectativa olha para trás: até três anos depois do ano base, só há história
    assert mod["total", ab + 3] == pytest.approx(ref[:, ab + 3].sum())


def test_o_pde_da_epoca_erra_mais_que_o_passeio_aleatorio(isolado, anp):
    """O resultado principal do teste, para não mudar sem aviso."""
    ab, e = isolado
    fim = EDICOES[ab]
    obs = ce.realizado(anp, list(range(ab, fim + 1))).petroleo
    x = obs.loc[ab + 1 :]
    erro = (e["producao_petroleo", "BR", "total"][x.index] - x).abs().sum() / x.sum()
    rw = (obs[ab] - x).abs().sum() / x.sum()
    assert erro == pytest.approx({2010: 0.537, 2012: 0.393, 2015: 0.293}[ab], abs=0.005)
    assert rw == pytest.approx({2010: 0.138, 2012: 0.199, 2015: 0.161}[ab], abs=0.005)


def test_desconto_so_usa_o_passado():
    from avaliar_ep import dados, desconto, previsoes

    y, g = dados()
    y, g = y["petroleo"], g["petroleo"]
    antes = {b: desconto(y, g, b) for b in (2012, 2016, 2021)}
    for b, v in antes.items():
        z = y.copy()
        z.loc[b + 1 :] += 1.0
        assert desconto(z, g, b) == v
    assert desconto(y, g, 2010) == 1.0  # sem edição anterior
    for p in previsoes(y, g).values():
        assert sorted(p) == [*range(2010, 2018), 2020, 2021, 2022, 2024]


def test_rodada_integrada(tmp_path):
    """Com o E&P do modelo, a produção a mais sai como exportação de petróleo."""
    e = _rodar("retro_oferta_ep", 2010, tmp_path / "ep")
    r = _rodar("retro_oferta", 2010, tmp_path / "ref")
    dif = {
        v: e[v, "BR", s, 2019] - r[v, "BR", s, 2019]
        for v, s in (("producao_petroleo", "total"), ("comercio_volume", "petroleo_exportacao"))
    }
    assert dif["producao_petroleo"] > 1500
    assert dif["comercio_volume"] == pytest.approx(dif["producao_petroleo"], rel=0.02)
