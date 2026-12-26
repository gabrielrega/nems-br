"""Fase 5: petróleo e gás pelas reservas da ANP (EP-5 a EP-14)."""

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.hsm.reservas import DIAS, adicoes, pelas_reservas, tendencia_e_reservas
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_reservas.yaml").read_text("utf-8"))


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("reservas")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    cfg = raiz / "config/rodadas/fase5.yaml"
    d = yaml.safe_load(cfg.read_text("utf-8"))
    d["modulos"] = [{"contrato": "contratos/brent.yaml"}, {"contrato": "contratos/fase5/ep.yaml"}]
    d["relaxacao"] = {}
    cfg.write_text(yaml.safe_dump(d, allow_unicode=True), "utf-8")
    return raiz


def _rodar(raiz, saida, inicio=2025, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
    r.anos = list(range(inicio, 2051))
    pasta = r.executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e.set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref")


def test_funcoes_das_reservas():
    r = pd.Series({2000: 100.0, 2001: 110.0})
    assert adicoes(r, pd.Series({2000: 5.0, 2001: 6.0}))[2001] == pytest.approx(16.0)
    assert np.allclose(pelas_reservas(100.0, 0.05, 5.0, 10), 5.0)  # entrada igual à produção
    sem = pelas_reservas(100.0, 0.05, 0.0, 500)
    assert sem.sum() == pytest.approx(100.0)  # não se produz mais do que há
    z = tendencia_e_reservas(5.0, 0.0, 100.0, 5.0, 8, 3)
    assert np.allclose(z, 5.0)


def test_portao_anos_observados_iguais_a_anp(ref):
    for ano, x in CAL["producao_observada"].items():
        assert ref["producao_petroleo", "total", ano] == pytest.approx(x)
        assert ref["producao_gas_liquida", "total", ano] == pytest.approx(CAL["gas_observado"][ano])


def test_trecho_das_empresas_e_depois_fracao_fixa_das_reservas(ref):
    q, r = ref["producao_petroleo", "total"], ref["reservas_petroleo", "total"]
    for ano, g in CAL["previsao_empresas"].items():
        assert q[ano] / q[ano - 1] == pytest.approx(g)
    f = max(CAL["previsao_empresas"])
    teta = q[f] / r[f - 1]
    for ano in range(f + 1, 2051):
        assert q[ano] / r[ano - 1] == pytest.approx(teta)


def test_balanco_das_reservas(ref):
    q, r = ref["producao_petroleo", "total"], ref["reservas_petroleo", "total"]
    pe = ref["ep_preco_esperado", "total"]
    for ano in range(2026, 2051):
        d = CAL["adicoes_ano"]["tendencia"]
        d *= (pe[ano] / CAL["preco_medio_historico"]) ** CAL["elasticidade_preco"]
        assert r[ano] == pytest.approx(r[ano - 1] + d - q[ano] * DIAS)
    # o que sai das reservas de 2025 não passa do que havia nelas
    velho = ref["producao_petroleo_classe", "reserva"].loc[2026:].sum() * DIAS
    assert velho + ref["reservas_petroleo", "atual", 2050] == pytest.approx(
        CAL["reservas_3p_ano_base"]
    )


def test_classes_somam(ref):
    for v in ("producao_petroleo_classe", "producao_gas_liquida", "reservas_petroleo"):
        t = ref[v].unstack("setor")
        assert np.allclose(
            t.reserva + t.adicoes if "reserva" in t else t.atual + t.adicoes, t.total
        )
        assert (t >= 0).all().all()


def test_destino_do_gas_fecha_e_segue_as_empresas(ref):
    g = ref["gas_destino"].unstack("setor")
    partes = ["reinjetado", "consumo_proprio", "queima", "disponivel"]
    assert np.allclose(g[partes].sum(axis=1), g.bruta)
    assert (g > 0).all().all()
    assert np.allclose(g.disponivel, ref["producao_gas_liquida", "total"])
    for ano, x in CAL["gas_destino_observado"].items():
        assert g.loc[ano].to_dict() == pytest.approx(x, rel=1e-5)
    livre = g.bruta - g.reinjetado
    for nome, s in (("bruta", g.bruta), ("sem_injecao", livre)):
        for ano, x in CAL["previsao_gas"][nome].items():
            assert s[ano] / s[ano - 1] == pytest.approx(x)
        # depois da previsão, as razões com o petróleo ficam paradas
        razao = (s / ref["producao_petroleo", "total"]).loc[2029:]
        assert np.allclose(razao, razao[2029])


def test_reinjecao_parada_deixa_mais_gas(raiz, ref):
    p = _rodar(raiz, "parada", cenario_reinjecao="parada")
    g, r = p["gas_destino"].unstack("setor"), ref["gas_destino"].unstack("setor")
    assert np.allclose((g.reinjetado / g.bruta).loc[2026:], g.reinjetado[2026] / g.bruta[2026])
    assert np.allclose(g.bruta, r.bruta) and np.allclose(g.consumo_proprio, r.consumo_proprio)
    assert (g.disponivel.loc[2027:] > r.disponivel.loc[2027:]).all()
    assert np.allclose(p["producao_petroleo", "total"], ref["producao_petroleo", "total"])
    with pytest.raises(ValueError, match="cenario_reinjecao"):
        _rodar(raiz, "erro2", cenario_reinjecao="zero")


def test_cenarios_de_recursos_e_de_brent(raiz, ref):
    alto = _rodar(raiz, "alto", cenario_recursos="alto")
    baixo = _rodar(raiz, "baixo", cenario_recursos="baixo")
    v = ("producao_petroleo", "total")
    assert alto[(*v, 2029)] == baixo[(*v, 2029)] == ref[(*v, 2029)]
    for ano in (2030, 2035, 2050):
        assert baixo[(*v, ano)] < ref[(*v, ano)] < alto[(*v, ano)]
    barato = _rodar(raiz, "barato", cenario_brent="baixo")
    assert barato[(*v, 2050)] < ref[(*v, 2050)]
    with pytest.raises(ValueError, match="cenario_recursos"):
        _rodar(raiz, "erro", cenario_recursos="medio")


def test_comecar_em_2026_da_o_mesmo_resultado(raiz, ref):
    e = _rodar(raiz, "2026", inicio=2026)
    assert np.allclose(e, ref.reindex(e.index))


def test_a_fase_5_nao_le_a_producao_do_pde():
    cfg = yaml.safe_load((RAIZ / "config/rodadas/fase5.yaml").read_text("utf-8"))
    gravadas = set()
    for m in cfg["modulos"]:
        gravadas |= set(yaml.safe_load((RAIZ / m["contrato"]).read_text("utf-8"))["grava"])
    assert not gravadas & {"ep_referencia_petroleo", "ep_referencia_gas", "brent_referencia"}
    assert "producao_petroleo" in gravadas
