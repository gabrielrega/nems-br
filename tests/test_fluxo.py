"""Mapa das passagens entre módulos e integrador em passos."""

from pathlib import Path

import pandas as pd
import pytest
from test_nucleo import Afim, _integrador, _registro_xy

from nucleo import Barramento, ConfigConvergencia, Contrato, Fluxo, Integrador
from nucleo.fluxo import variacao_por_iteracao

RAIZ = Path(__file__).resolve().parents[1]


def _c(nome, le, grava, tipo="nativo"):
    return Contrato(nome, tipo, "", "", tuple(le), tuple(grava))


def test_passagem_adiante_e_retorno():
    # a grava x; b lê x (adiante) e grava y; a lê y (retorno, vem da iteração anterior)
    f = Fluxo.de_contratos([_c("a", ["y"], ["x"]), _c("b", ["x"], ["y"])])
    tipos = {(p.de, p.para, p.variavel): p.tipo for p in f.passagens}
    assert tipos == {("a", "b", "x"): "adiante", ("b", "a", "y"): "retorno"}
    assert f.lacos == [["a", "b"]]
    m = f.matriz()
    assert m.loc["a", "b"] == 1 and m.loc["b", "a"] == 1


def test_fornecedor_e_o_ultimo_a_gravar_antes_do_leitor():
    contratos = [
        _c("espelho", [], ["x"], tipo="espelho"),
        _c("modelo", [], ["x"]),
        _c("leitor", ["x"], []),
    ]
    (p,) = Fluxo.de_contratos(contratos).passagens
    assert (p.de, p.tipo, p.sobrescreve) == ("modelo", "adiante", ("espelho",))
    assert Fluxo.de_contratos(contratos).lacos == []


def test_leitura_sem_fornecedor_e_exogena():
    f = Fluxo.de_contratos([_c("a", ["z"], ["x"])])
    assert f.passagens == [] and f.exogenas == {"a": ["z"]}


def test_fase4_tem_um_laco_e_espelhos_fora_dele():
    f = Fluxo.de_config("config/rodadas/fase4.yaml", RAIZ)
    assert not f.exogenas
    assert len(f.lacos) == 1
    laco = set(f.lacos[0])
    assert {"refino", "transporte", "eletricidade", "tarifa", "consolidacao"} <= laco
    assert not any(f.tipos[m] == "espelho" for m in laco)
    # a tarifa sai depois das demandas: chega a elas por retorno
    assert any(
        p.de == "tarifa" and p.para == "residencial" and p.tipo == "retorno" for p in f.passagens
    )
    lig = f.ligacoes()
    assert lig["n"].sum() == len(f.passagens)


def test_passos_reproduz_rodar_e_emite_eventos():
    bar1, it1 = _integrador(0.5, 1.0)
    st1 = it1.rodar([2025, 2026])
    bar2, it2 = _integrador(0.5, 1.0)
    eventos = list(it2.passos([2025, 2026]))
    st2 = [e.status for e in eventos if e.tipo == "ano"]
    assert st1 == st2
    pd.testing.assert_frame_equal(bar1.estado(), bar2.estado())
    mods = [e for e in eventos if e.tipo == "modulo" and e.ano == 2025]
    assert [e.modulo for e in mods[:2]] == ["mx", "my"]
    assert len(mods) == 2 * st1[0].iteracoes
    assert mods[0].indice == 0 and mods[0].total == 2


def test_variacao_por_iteracao_segue_a_do_integrador():
    reg = _registro_xy()
    bar = Barramento(reg)
    mods = [
        Afim(Contrato("mx", "nativo", "", "", ("y",), ("x",), {"a": 0.5, "b": 1.0}), raiz="."),
        Afim(Contrato("my", "nativo", "", "", ("x",), ("y",), {"a": 0.5, "b": 1.0}), raiz="."),
    ]
    st = Integrador(bar, mods, ConfigConvergencia(tolerancia=1e-6)).rodar([2025])[0]
    tab = variacao_por_iteracao(bar.historico(), 2025, reg)
    assert list(tab.index) == ["mx", "my"]
    assert tab[1].isna().all()
    ultima = tab[st.iteracoes].max()
    assert ultima == pytest.approx(st.variacao_max, rel=1e-6)
    assert (tab[2] > tab[st.iteracoes]).all()  # a mudança diminui ao longo do laço
