"""Fase 5: oferta de gás sem o PDE (GAS-2 com a Bolívia da YPFB, GAS-5 com os projetos novos)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas_fase5.yaml").read_text("utf-8"))
EXT = yaml.safe_load((RAIZ / "dados/base/oferta_gas_externa.yaml").read_text("utf-8"))


def _rodar(destino, inicio=2026, fim=2050, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", RAIZ, entradas)
    r.anos = list(range(inicio, fim + 1))
    pasta = r.executar(destino)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(tmp_path_factory):
    return _rodar(tmp_path_factory.mktemp("gas"))


def test_excedente_da_bolivia():
    from calibrar_gas_fase5 import excedente_bolivia

    s, consumo = excedente_bolivia(EXT["bolivia"])
    assert consumo == pytest.approx(14.23, abs=0.01)
    assert s[2025] == EXT["bolivia"]["exportacao"][2025]
    assert s[2030] == pytest.approx(EXT["bolivia"]["producao"][2030] - consumo)
    assert (s.diff().dropna() <= 1e-9).all()
    assert (s.loc[2032:] == 0).all()


def test_curva_dos_projetos():
    from calibrar_gas_fase5 import PATAMAR, QUEDA, USO, curva_projeto

    c = curva_projeto(10.0, 2028)
    assert c[2027] == 0 and c[2028] == pytest.approx(10 * USO * 0.25)
    assert c[2030] == c[2030 + PATAMAR] == pytest.approx(10 * USO)
    assert c[2031 + PATAMAR] == pytest.approx(10 * USO * (1 - QUEDA))


def test_ano_base_fecha_com_o_ben(tmp_path):
    e = _rodar(tmp_path, 2025, 2025)
    for origem, chave in (
        ("nacional", "oferta_nacional_mercado"),
        ("gasoduto", "importacao_gasoduto"),
        ("gnl", "importacao_gnl"),
    ):
        assert e["gas_oferta", origem, 2025] == pytest.approx(CAL[chave], abs=0.4)
    assert e["gas_upgn", "total", 2025] == pytest.approx(CAL["absorcao_upgn"], rel=1e-4)


def test_balanco_e_oferta_nacional(ref):
    q = ref["gas_oferta"].unstack("setor")
    assert np.allclose(q.nacional + q.gasoduto + q.gnl + q.deficit, ref["gas_demanda", "total"])
    assert q.deficit.max() == pytest.approx(0, abs=1e-6)
    projetos = ref["gas_projetos"].groupby("ano").sum()
    liquida = ref["producao_gas_liquida", "total"] - ref["gas_upgn", "total"]
    assert np.allclose(q.nacional + q.nao_aproveitado, liquida + projetos)
    assert (q.gasoduto <= ref["gas_limite_importacao", "gasoduto"] + 1e-6).all()
    # o GNL só entra com o gasoduto no limite
    usa = q.gnl > 1e-3
    assert np.allclose(q.gasoduto[usa], ref["gas_limite_importacao", "gasoduto"][usa], atol=1e-3)


def test_cenarios_de_oferta(ref, tmp_path):
    sem = _rodar(tmp_path / "sem", fim=2035, cenario_projetos_gas="nenhum")
    chave = ("gas_oferta", "gnl", 2035)
    # com os dois projetos sobra gás nacional; sem eles, falta e entra GNL
    assert ref[chave] < 1e-6 < sem[chave]
    preco = ("gas_preco", "suprimento", 2035)
    assert sem[preco] > ref[preco]
    bol = _rodar(
        tmp_path / "bol", fim=2035, cenario_projetos_gas="nenhum", cenario_bolivia="mantida"
    )
    assert bol[chave] < sem[chave]


def test_a_fase_5_nao_le_as_premissas_de_gas_do_pde():
    cfg = yaml.safe_load((RAIZ / "config/rodadas/fase5.yaml").read_text("utf-8"))
    for m in cfg["modulos"]:
        c = yaml.safe_load((RAIZ / m["contrato"]).read_text("utf-8"))
        p = {**(c.get("parametros") or {}), **(m.get("parametros") or {})}
        assert c.get("fonte") != "dados/espelhos/premissas_gas.parquet"
        assert "dados/parametros/calibracao_gas.yaml" not in p.values(), m["contrato"]


def test_2026_repete_o_que_o_ons_mediu(ref):
    sin = pd.read_parquet(RAIZ / "dados/base/ons/sin_ano_corrente.parquet")
    obs = sin.groupby(["variavel", "mes"]).valor.sum().groupby("variavel").mean()
    ger = ref["eletricidade_geracao"].xs(2026, level="ano")
    for f in ("carga", "hidro", "eolica", "solar"):
        assert ger[f] == pytest.approx(obs[f], rel=0.01), f
    assert ger["termica"] == pytest.approx(obs["termica"], rel=0.03)
    assert ref["eletricidade_armazenamento", "total", 2026] == pytest.approx(
        sin[(sin.variavel == "ear_final") & (sin.mes == 12)].valor.sum(), rel=0.02
    )


def test_razao_parada_e_a_regra_de_menor_erro():
    from avaliar_carga import ADOTADA, AMOSTRAS, erros, series

    for ini, fim in AMOSTRAS.values():
        assert erros(series(), ini, fim).medio.idxmin() == ADOTADA


def test_carvao_mundial_so_move_as_usinas_de_carvao_importado(tmp_path):
    def geracao(preco):
        r = Rodada("config/rodadas/fase5.yaml", RAIZ, {"carvao_mundial": preco})
        r.anos = [2026]
        e = pd.read_parquet(r.executar(tmp_path / str(preco)) / "estado.parquet")
        e = e[(e.variavel == "eletricidade_geracao") & (e.setor == "carvao")]
        return e.set_index("regiao").valor

    caro, barato = geracao(1), geracao(0.6)
    assert barato["SIN_NE"] > caro["SIN_NE"] + 100
    assert barato["SIN_S"] <= caro["SIN_S"] + 1e-6
