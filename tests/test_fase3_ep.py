"""Fase 3, etapa 2: E&P (HSM-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nemsbr.hsm.ep import preco_esperado, resposta_preco
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_ep.yaml").read_text("utf-8"))
CAL_IEM = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]


def test_preco_esperado_e_a_media_da_janela():
    precos = {a: float(a - 2000) for a in range(2010, 2031)}
    assert preco_esperado(precos, 2030, (7, 3)) == pytest.approx((23 + 24 + 25 + 26 + 27) / 5)


def test_resposta_preco_tem_a_elasticidade_do_iem():
    assert resposta_preco(100.0, 80.0, 80.0, 0.25) == pytest.approx(100.0)
    assert resposta_preco(100.0, 120.0, 80.0, 0.25) == pytest.approx(100.0 * 1.5**0.25)


def _rodar(raiz, anos, cenario, saida):
    cfg = raiz / "config/rodadas/fase3.yaml"
    d = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    d["anos"] = {"inicio": anos[0], "fim": anos[1]}
    d["entradas"]["cenario_brent"] = cenario
    cfg.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/fase3.yaml", raiz).executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    return pd.read_parquet(pasta / "estado.parquet")


def _v(e, variavel, setor="total", ano=ANO):
    x = e[(e.variavel == variavel) & (e.regiao == "BR") & (e.setor == setor) & (e.ano == ano)]
    return float(x["valor"].iloc[0])


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    r = tmp_path_factory.mktemp("ep")
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, r / pasta)
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=7)
    ref = brent.gerar(p)
    brent.salvar("referencia", ref, p, r)
    brent.salvar("alto", ref.assign(valor=ref["valor"] * 1.5), p, r)
    pde = pd.read_parquet(RAIZ / "dados/espelhos/premissas_ep.parquet")
    pde = pde[pde.variavel == "brent_referencia"].assign(variavel="brent")
    pde.loc[pde.ano == ANO, "valor"] = CAL_IEM["brent_ano_base"]
    brent.salvar("pde", pde, p, r)
    return r


def test_portao_ep_ano_base_igual_a_anp(raiz):
    e = _rodar(raiz, (ANO, ANO), "pde", "base")
    assert _v(e, "producao_petroleo") == pytest.approx(CAL["producao_petroleo_ano_base"], rel=1e-6)
    assert _v(e, "producao_gas_liquida") == pytest.approx(CAL["gas_disponivel_ano_base"], rel=1e-6)


def test_com_o_brent_do_pde_a_producao_e_a_do_pde(raiz):
    e = _rodar(raiz, (2026, 2035), "pde", "pde")
    ref = pd.read_parquet(RAIZ / "dados/espelhos/premissas_ep.parquet")
    ref = ref[ref.variavel == "ep_referencia_petroleo"].groupby("ano")["valor"].sum()
    for ano in range(2026, 2036):
        assert _v(e, "producao_petroleo", ano=ano) == pytest.approx(ref[ano], rel=1e-3)


def test_resposta_ao_brent_so_depois_da_defasagem(raiz):
    ref = _rodar(raiz, (2026, 2035), "referencia", "r")
    alto = _rodar(raiz, (2026, 2035), "alto", "a")
    for ano in range(2026, 2029):  # janela ainda só com anos até 2025
        assert _v(alto, "producao_petroleo", ano=ano) == pytest.approx(
            _v(ref, "producao_petroleo", ano=ano)
        )
    assert _v(alto, "producao_petroleo", ano=2035) > _v(ref, "producao_petroleo", ano=2035)
    assert _v(alto, "producao_petroleo_classe", "reserva", 2035) == pytest.approx(
        _v(ref, "producao_petroleo_classe", "reserva", 2035)
    )
