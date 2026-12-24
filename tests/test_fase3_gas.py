"""Fase 3, etapa 3: balanço de gás natural (NGMM-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nemsbr.ngmm.gas import resolver_gas
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_gas.yaml").read_text("utf-8"))
CAL_IEM = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]
CUSTOS = CAL["custo_relativo"]


def test_gas_segue_a_ordem_nacional_gasoduto_gnl():
    q = resolver_gas(50.0, 10.0, 30.0, 70.0, CUSTOS)
    assert (q["nacional"], q["gasoduto"], q["gnl"], q["deficit"]) == pytest.approx(
        (50.0, 10.0, 10.0, 0.0)
    )


def test_gas_aponta_deficit_quando_faltam_fontes():
    q = resolver_gas(50.0, 10.0, 5.0, 70.0, CUSTOS)
    assert q["deficit"] == pytest.approx(5.0)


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
    r = tmp_path_factory.mktemp("gas")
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
    hist = ref.copy()
    hist.loc[hist.ano == ANO, "valor"] = CAL_IEM["brent_ano_base"]
    brent.salvar("historico", hist, p, r)
    return r


def test_portao_gas_ano_base(raiz):
    e = _rodar(raiz, (ANO, ANO), "historico", "base")
    importacao = _v(e, "gas_oferta", "gasoduto") + _v(e, "gas_oferta", "gnl")
    assert importacao == pytest.approx(CAL["importacao"], rel=0.01)
    assert _v(e, "gas_oferta", "nacional") == pytest.approx(
        CAL["oferta_nacional_mercado"], rel=0.01
    )
    assert _v(e, "gas_oferta", "deficit") == pytest.approx(0.0, abs=1e-6)
    # GLP total = refinarias + outros produtores (com as plantas de gás no nível do BEN)
    cal_ref = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    glp_upgn = cal_ref["glp_plantas_gas_natural_ben"]
    assert _v(e, "gas_upgn") == pytest.approx(CAL["absorcao_upgn"], rel=1e-4)
    assert glp_upgn > 0


def test_mais_gas_nacional_reduz_o_gnl(raiz):
    ref = _rodar(raiz, (2026, 2035), "referencia", "r")
    alto = _rodar(raiz, (2026, 2035), "alto", "a")
    assert _v(alto, "producao_gas_liquida", ano=2035) > _v(ref, "producao_gas_liquida", ano=2035)
    assert _v(alto, "gas_oferta", "gnl", 2035) < _v(ref, "gas_oferta", "gnl", 2035)
    # o balanço de cada derivado fecha, com o GLP das plantas de gás acompanhando as UPGNs
    m3 = 365 / 6.289811  # mil b/d -> mil m³/ano
    for p in ("glp", "gasolina_a", "oleo_diesel"):
        comercio = _v(ref, "comercio_volume", f"{p}_importacao", 2035) - _v(
            ref, "comercio_volume", f"{p}_exportacao", 2035
        )
        oferta = _v(ref, "refino_producao", p, 2035) + comercio * m3
        assert oferta == pytest.approx(_v(ref, "derivados_demanda", p, 2035), rel=1e-6), p
