"""Fase 5: módulo macro (MAM-BR, MAC-1 a MAC-6) e demandas sem o alvo do PDE."""

import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.mam import crescimento as cr
from nemsbr.mam.demografia import ATIVA, GRUPOS, projetar
from nemsbr.mam.volta import ganho_de_renda
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_macro.yaml").read_text("utf-8"))
DEM = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml").read_text("utf-8"))
VOLTA = yaml.safe_load((RAIZ / "dados/parametros/calibracao_volta_pib.yaml").read_text("utf-8"))
ENERGIA = ["va_petroleo_gas", "va_refino", "va_eletricidade"]


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("mam")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


def _rodar(raiz, saida, inicio=2025, fim=2030, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
    r.anos = list(range(inicio, fim + 1))
    pasta = r.executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    return pd.read_parquet(pasta / "estado.parquet")


def _br(e):
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref", fim=2050)


@pytest.fixture(scope="module")
def alto(raiz):
    return _rodar(raiz, "alto", fim=2035, cenario_pib="alto")


def test_demografia_reproduz_a_revisao_de_2024():
    p = pd.read_parquet(RAIZ / "dados/base/macro/populacao_idade.parquet")
    t = p.pivot_table(index=["revisao", "ano"], columns="idade", values="pessoas")
    pop, fator = projetar(t.loc[(2024, 2026)].rename(2026), t.loc[2018], (2041, 220_425_299))
    assert pop.loc[2026].sum() == pytest.approx(214_211_951)
    assert pop.sum(axis=1).idxmax() == 2041
    assert 0.8 < fator < 1.0
    # 15 a 59 anos na revisão 2024, em milhões (Fipe, Temas de Economia Aplicada, set. 2024)
    for ano, x in {2034: 137.5, 2048: 125.2, 2054: 118.6}.items():
        assert pop.loc[ano, GRUPOS[3:12]].sum() / 1e6 == pytest.approx(x, rel=0.005)
    ativa = pop[ATIVA].sum(axis=1)
    assert CAL["idade_ativa_indice"][2050] / CAL["idade_ativa_indice"][2035] == pytest.approx(
        ativa[2050] / ativa[2035], rel=1e-4
    )


def test_funcoes_de_crescimento():
    assert cr.soma_amortecida(3, 1.0) == 3
    assert cr.soma_amortecida(2, 0.9) == pytest.approx(0.9 + 0.81)
    assert cr.soma_amortecida(500, 0.9) == pytest.approx(9.0)  # a razão se estabiliza
    y = pd.Series({a: 0.03 * (a - 2000) for a in range(2000, 2011)})
    w = pd.Series({a: 0.01 * (a - 2000) for a in range(2000, 2011)})
    assert cr.taxa_produtividade(y, w, 2000, 2010) == pytest.approx(0.02)


def test_funcao_de_producao_segue_o_trabalho_sem_ptf_nem_acumulacao():
    anos = range(1996, 2031)
    y = pd.Series(1.0, index=range(1996, 2021))
    inv = pd.Series(0.05 * 2.8, index=y.index)  # só repõe a depreciação
    ln_w = pd.Series(0.0, index=anos)
    assert np.allclose(cr.funcao_producao(y, inv, ln_w, 2020, 10), 0.0, atol=1e-9)


def test_pib_e_demografia_vezes_produtividade(ref):
    e = _br(ref)
    g = CAL["produtividade"]["tendencia"]
    for ano in (2025, 2035, 2050):
        esperado = CAL["idade_ativa_indice"][ano] * math.exp(g * (ano - 2025))
        assert e["pib_indice", "total", ano] == pytest.approx(esperado)
    assert CAL["produtividade"]["baixo"] < g


def test_setores_somam_o_pib_e_os_de_energia_vem_da_rodada(ref):
    e = _br(ref)
    p = e["participacao_pib"].unstack("ano")
    assert np.allclose(p.sum(), 1.0)
    assert np.allclose(p[2025], pd.Series(CAL["pesos"]).reindex(p.index), atol=2e-3)
    w = CAL["pesos"]
    for ano in (2030, 2050):
        pib = e["pib_indice", "total", ano]
        pet = e["producao_petroleo", "total", ano] / DEM["energetico"]["producao_petroleo_ano_base"]
        assert p.at["va_petroleo_gas", ano] * pib == pytest.approx(w["va_petroleo_gas"] * pet)
        carga = e["eletricidade_indice_carga", "total", ano]
        assert p.at["va_eletricidade", ano] * pib == pytest.approx(
            w["va_eletricidade"] * carga, rel=2e-3
        )


def test_sem_a_volta_petroleo_muda_a_composicao_e_nao_o_pib(raiz, ref):
    e = _rodar(raiz, "brent", fim=2035, cenario_brent="baixo", volta_ao_pib="desligada")
    a, b = _br(ref), _br(e)
    assert b["pib_indice", "total", 2035] == pytest.approx(a["pib_indice", "total", 2035])
    assert (
        b["participacao_pib", "va_petroleo_gas", 2035]
        < a["participacao_pib", "va_petroleo_gas", 2035]
    )
    assert b["atividade_indice", "servicos", 2035] > a["atividade_indice", "servicos", 2035]


def test_volta_nao_mexe_na_referencia(ref):
    """Se falhar, rode scripts/calibrar_precos_referencia.py --rodada fase5."""
    assert _br(ref)["pib_energia"].abs().max() < 2e-5


def test_petroleo_desloca_o_pib(raiz, ref):
    """MAC-7 e MAC-8: renda pelo preço, valor adicionado pela produção."""
    a = _br(ref)
    b = _br(_rodar(raiz, "volta_brent", fim=2035, cenario_brent="baixo"))
    a0, a1 = VOLTA["resposta"]
    s = b["pib_energia", "volta_ganho", :]
    assert s[2035] < 0
    preco = b["pib_energia", "volta_preco", :]
    assert preco[2035] == pytest.approx(math.expm1(a0 * s[2035] + a1 * s[2034]), rel=5e-3)
    w = CAL["pesos"]["va_petroleo_gas"]
    q = (b["producao_petroleo", "total", 2035] - a["producao_petroleo", "total", 2035]) / DEM[
        "energetico"
    ]["producao_petroleo_ano_base"]
    volume = b["pib_energia", "volta_volume", 2035]
    assert volume == pytest.approx(w * q, rel=5e-3)
    pib = a["pib_indice", "total", 2035] * (1 + preco[2035]) + volume
    assert b["pib_indice", "total", 2035] == pytest.approx(pib, rel=1e-5)
    # os setores continuam a somar o PIB, e o volume não tira nada dos outros
    assert sum(b["participacao_pib", s_, 2035] for s_ in CAL["pesos"]) == pytest.approx(1)
    r = _br(_rodar(raiz, "volta_recursos", fim=2035, cenario_recursos="alto"))
    assert r["pib_indice", "total", 2035] > a["pib_indice", "total", 2035]
    with pytest.raises(ValueError, match="volta_ao_pib"):
        _rodar(raiz, "erro_volta", volta_ao_pib="talvez")


def test_ganho_de_renda():
    v = {"petroleo_exportacao": 1000.0, "oleo_diesel_importacao": 400.0}
    p0 = {"petroleo_exportacao": 70.0, "oleo_diesel_importacao": 90.0}
    p1 = {f: x + 10 for f, x in p0.items()}
    # 600 mil bbl/d líquidos · 365 · US$ 10 = US$ 2,19 bilhões
    assert ganho_de_renda(v, p1, p0, 5.0, 12e6) == pytest.approx(5 * 2190 / 12e6)
    assert ganho_de_renda(v, p0, p0, 5.0, 12e6) == 0


def test_cenarios_de_pib(raiz, ref, alto):
    a, r = _br(alto), _br(ref)
    b = _br(_rodar(raiz, "baixo", cenario_pib="baixo"))
    assert a["pib_indice", "total", 2035] == pytest.approx(a["pib_referencia", "total", 2035])
    for v in ("pib_indice", "demanda_final_fonte"):
        assert b[v, "total", 2030] < r[v, "total", 2030] < a[v, "total", 2030]
    with pytest.raises(ValueError, match="cenario_pib"):
        _rodar(raiz, "erro", cenario_pib="medio")


def test_regioes_somam_a_populacao(ref):
    p = ref[ref.variavel == "populacao"].pivot(index="ano", columns="regiao", values="valor")
    assert np.allclose(p.drop(columns="BR").sum(axis=1), p.BR)


def test_demandas_da_fase_5_sem_tendencia_nem_atividade_do_pde(ref):
    for s in DEM["setores"].values():
        assert all(set(g["tendencia"]) == {0.0} for g in s["grupos"].values())
    assert set(DEM["ligacoes"]["razao_carga_consumo"].values()) == {1.0}  # DEM-7
    cfg = yaml.safe_load((RAIZ / "config/rodadas/fase5.yaml").read_text("utf-8"))
    gravadas = set()
    for m in cfg["modulos"]:
        c = yaml.safe_load((RAIZ / m["contrato"]).read_text("utf-8"))
        gravadas |= set(c["grava"])
        assert (c.get("parametros") or {}).get("calibracao") != (
            "dados/parametros/calibracao_demandas.yaml"
        ), m["contrato"]
    assert "atividade_relativa" not in gravadas


def test_precos_de_referencia_da_fase_5_estao_atualizados(ref):
    """Na referência, o preço é igual ao pivô. Se falhar, rode
    scripts/calibrar_precos_referencia.py --rodada fase5."""
    e = _br(ref)
    for v in ("preco_energia", "eletricidade_tarifa"):
        x, y = e[v], e[f"{v}_referencia"]
        assert np.allclose(x, y.reindex(x.index), rtol=5e-3)
