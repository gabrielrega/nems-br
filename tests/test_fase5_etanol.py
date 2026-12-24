"""Fase 5: oferta de etanol sem o PDE."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_etanol.yaml").read_text("utf-8"))


def _rodar(saida, fim, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", RAIZ, entradas)
    r.anos = list(range(2025, fim + 1))
    pasta = r.executar(saida)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(tmp_path_factory):
    return _rodar(tmp_path_factory.mktemp("etanol") / "ref", 2050)


def test_fase_5_nao_le_a_oferta_de_etanol_do_pde():
    cfg = yaml.safe_load((RAIZ / "config/rodadas/fase5.yaml").read_text("utf-8"))
    contratos = [yaml.safe_load((RAIZ / m["contrato"]).read_text("utf-8")) for m in cfg["modulos"]]
    lidas = {v for c in contratos for v in (c.get("le") or []) + (c.get("grava") or [])}
    assert "referencia_transporte" not in lidas
    assert "dados/espelhos/premissas_demandas.parquet" not in {c.get("fonte") for c in contratos}


def test_preco_volta_para_o_de_longo_prazo(ref):
    p = ref["preco_etanol", "total"]
    base = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_transporte_fase5.yaml").read_text("utf-8")
    )
    assert p[2025] == pytest.approx(base["preco_etanol_ano_base"], rel=2e-3)
    assert p[2026] == pytest.approx(4.14, rel=0.05)  # ANP, em R$ de 2025
    # a faixa do preço real de 2001 a 2025, fora 2021 e 2022
    assert p.loc[2027:2040].between(3.6, 4.5).all()


def test_cana_no_limite_e_milho_cobre_o_resto(ref):
    q = ref["etanol_producao"].unstack("setor")
    assert (q.cana + q.milho).to_numpy() == pytest.approx(q.total.to_numpy())
    assert q.cana[2025] == pytest.approx(CAL["cana_ano_base"], rel=1e-3)
    assert (q.cana <= CAL["cana_limite"] + 1).all()
    assert (q.cana / q.total).diff().dropna().max() < 1e-6


def test_petroleo_caro_encarece_e_amplia_o_etanol(ref, tmp_path):
    alto = _rodar(tmp_path / "alto", 2032, cenario_brent="alto")
    assert alto["preco_etanol", "total", 2030] > ref["preco_etanol", "total", 2030]
    # a oferta cresce mais, porque o preço ficou acima do de longo prazo
    oferta = ("etanol_oferta_referencia", "total", 2032)
    assert alto[oferta] > 1.02 * ref[oferta]
