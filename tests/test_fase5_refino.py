"""Fase 5: refino sem o PDE."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino_fase5.yaml").read_text("utf-8"))


def _rodar(saida, fim, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", RAIZ, entradas)
    r.anos = list(range(2025, fim + 1))
    pasta = r.executar(saida)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(tmp_path_factory):
    return _rodar(tmp_path_factory.mktemp("refino") / "ref", 2033)


def test_fase_5_nao_le_o_pde_no_refino():
    cfg = yaml.safe_load((RAIZ / "config/rodadas/fase5.yaml").read_text("utf-8"))
    fontes = [
        yaml.safe_load((RAIZ / m["contrato"]).read_text("utf-8")).get("fonte")
        for m in cfg["modulos"]
    ]
    assert "dados/espelhos/premissas_refino.parquet" not in fontes
    assert "dados/espelhos/premissas_refino_fase5.parquet" in fontes


def test_carga_repete_a_anp_em_2025_e_2026(ref):
    p = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    cal = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
    p = p[p.refinaria.isin(cal["refinarias"])]
    for ano, dias in ((2025, 365), (2026, 304)):
        x = p[(p.ano == ano) & (p.mes <= (12 if ano == 2025 else 10))]
        obs = x.m3.sum() * 6.28981 / 1e3 / dias
        assert ref["refino_carga", "total", ano] == pytest.approx(obs, rel=0.005), ano


def test_capacidade_so_cresce_com_autorizacao_ou_plano(ref):
    c = ref["refino_capacidade"].groupby("ano").sum()
    assert (c.diff().dropna() >= 0).all()
    assert ref["refino_capacidade", "rnest", 2030] == 260
    # o plano: 360 mil b/d até 2031, menos 40 em avaliação; a Rnest de 2025 já tinha 12 a mais
    assert 280 < c[2032] - c[2025] < 330
    assert c[2033] == c[2032]


def test_derivados_seguem_o_pib(ref, tmp_path):
    alto = _rodar(tmp_path / "alto", 2030, cenario_pib="alto")
    for p, x in CAL["derivados"].items():
        a, b = (e["derivados_demanda", p, 2030] for e in (alto, ref))
        if x["elasticidade_pib"]:
            assert a > 1.01 * b, p
        else:
            assert a == pytest.approx(b), p
        assert ref["derivados_indice_demanda", p, 2025] == 1
