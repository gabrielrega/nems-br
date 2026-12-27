"""Modos de operação das refinarias: QAV pela demanda (REF-12) e unidades novas (REF-13)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.lfmm.refino import QAV, resolver_refino, trocar_qav
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
TROCA = {"x0": 0.05, "parcela_diesel": 0.6}
REFS = {
    "a": {"limite": 100.0, "rend": {QAV: 0.10, "oleo_diesel": 0.4, "nafta": 0.1}},
    "b": {"limite": 100.0, "rend": {QAV: 0.0, "oleo_diesel": 0.4, "nafta": 0.1}},
}


def _soma(refs, p):
    return sum(c["rend"][p] * c["limite"] for c in refs.values())


def test_qav_acompanha_a_demanda_e_conserva_o_volume():
    for demanda in (6.0, 10.0, 14.0):
        r = trocar_qav(REFS, demanda, TROCA)
        delta = demanda - 10.0
        assert _soma(r, QAV) == pytest.approx(10 + delta)
        assert _soma(r, "oleo_diesel") == pytest.approx(80 - 0.6 * delta)
        assert _soma(r, "nafta") == pytest.approx(20 - 0.4 * delta)
        assert r["b"]["rend"] == REFS["b"]["rend"]  # quem não faz QAV não muda


def test_qav_nao_fica_negativo_e_sem_nafta_sai_do_diesel():
    assert _soma(trocar_qav(REFS, 0.0, {**TROCA, "x0": 0.2}), QAV) == pytest.approx(0.0)
    sem = {"a": {"limite": 100.0, "rend": {QAV: 0.05, "oleo_diesel": 0.4, "nafta": 0.0}}}
    r = trocar_qav(sem, 7.0, TROCA)["a"]["rend"]
    assert r["nafta"] == 0 and r["oleo_diesel"] == pytest.approx(0.38)


def _resolver(modos, p_oleo=50.0):
    refs = {
        "a": {
            "limite": 100.0,
            "phi": 1.0,
            "rend": {"oleo_diesel": 0.5, "oleo_combustivel": 0.3},
            "modos": modos,
        }
    }
    p = ["oleo_diesel", "oleo_combustivel"]
    preco = {"oleo_diesel": 100.0, "oleo_combustivel": p_oleo}
    demanda = {"oleo_diesel": 90.0, "oleo_combustivel": 0.0}
    return resolver_refino(refs, p, demanda, {}, {}, preco, preco, 10.0, 10.0, 1.0, 1e6)


def test_unidade_nova_so_roda_quando_compensa():
    modo = [("oleo_combustivel", "oleo_diesel", None, 20.0)]
    r = _resolver(modo)
    assert r["producao"]["oleo_diesel"] == pytest.approx(70)
    assert r["producao"]["oleo_combustivel"] == pytest.approx(10)
    assert r["importacao"]["oleo_diesel"] == pytest.approx(20)
    assert _resolver(modo, p_oleo=150.0)["producao"]["oleo_diesel"] == pytest.approx(50)


def test_nao_converte_mais_do_que_produz():
    modos = [("oleo_combustivel", "oleo_diesel", None, 25.0)] * 2
    r = _resolver(modos)
    assert r["producao"]["oleo_combustivel"] == pytest.approx(0, abs=1e-9)
    assert r["producao"]["oleo_diesel"] == pytest.approx(80)


def test_plano_acrescenta_diesel_e_qav_desde_2030(tmp_path):
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)

    def rodar(unidades):
        r = Rodada("config/rodadas/fase5.yaml", tmp_path, {"unidades_refino": unidades})
        r.anos = list(range(2026, 2032))
        e = pd.read_parquet(r.executar(tmp_path / unidades, trilha=False) / "estado.parquet")
        return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor

    com, sem = rodar("plano"), rodar("nenhuma")
    v = "refino_producao"
    for p in ("oleo_diesel", QAV, "oleo_combustivel"):
        assert com[v, p, 2029] == pytest.approx(sem[v, p, 2029], rel=1e-4)
    assert com[v, "oleo_diesel", 2030] > sem[v, "oleo_diesel", 2030] + 1000
    assert com[v, QAV, 2030] > sem[v, QAV, 2030] + 900
    assert com[v, "oleo_combustivel", 2030] < sem[v, "oleo_combustivel", 2030] - 2000
    assert com["comercio_volume", "oleo_diesel_importacao", 2030] < (
        sem["comercio_volume", "oleo_diesel_importacao", 2030] - 15
    )
    with pytest.raises(ValueError, match="unidades_refino"):
        rodar("todas")


def test_parametros_do_qav():
    c = yaml.safe_load((RAIZ / "dados/parametros/calibracao_qav_refino.yaml").read_text("utf-8"))
    assert set(c) == {2010, 2012, 2015, 2025}
    for x in c.values():
        assert 0.5 < x["parcela_diesel"] < 0.9
