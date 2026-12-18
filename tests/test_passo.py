"""Execução passo a passo: o detalhe do integrador e as paradas da interface."""

import pandas as pd
import pytest
from test_nucleo import _integrador

from interface.passo import (
    Execucao,
    classificar,
    narrativa,
    tabela_barramento,
    tabela_entrou,
    tabela_iteracao,
    tabela_saiu,
)
from nucleo.fluxo import Fluxo
from nucleo.rodada import Rodada

CONFIG = "config/rodadas/fase2.yaml"


def _eventos_modulo(integ, anos=(2030,)):
    return [ev for ev in integ.passos(list(anos)) if ev.tipo == "modulo"]


def test_detalhe_mostra_origem_relaxacao_e_valor_anterior():
    _, integ = _integrador(a=-0.9, b=1.0, relax={"x": 0.5}, max_it=5, tol=1e-12)
    integ.detalhar = True
    evs = _eventos_modulo(integ)
    mx1, my1, mx2, my2 = evs[:4]
    # iteração 1: mx lê y antes de qualquer gravação (usa o padrão); my lê o x de mx (adiante)
    (lei,) = mx1.detalhe.leituras
    assert lei[:4] == ("y", "BR", "total", 2030) and lei[4] is None
    assert classificar(lei, 2030, 1, "mx") == "sem"
    (lei,) = my1.detalhe.leituras
    assert lei[5:] == (1, "mx") and classificar(lei, 2030, 1, "my") == "adiante"
    assert mx1.detalhe.anterior == {} and mx1.detalhe.lambdas == {}
    # iteração 2: mx recebe o y da iteração anterior (retorno) e a saída dele é relaxada
    (lei,) = mx2.detalhe.leituras
    assert lei[5:] == (1, "my") and classificar(lei, 2030, 2, "mx") == "retorno"
    chave = ("x", "BR", "total", 2030)
    (bruto,), (grav,) = mx2.detalhe.bruto, mx2.detalhe.gravado
    ant, lam = mx2.detalhe.anterior[chave], mx2.detalhe.lambdas[chave]
    assert lam == 0.5
    assert grav[4] == pytest.approx(lam * bruto[4] + (1 - lam) * ant)
    assert my2.detalhe.lambdas == {}  # y não é relaxada


def test_detalhar_nao_muda_o_resultado_e_aceita_funcao():
    bar0, integ0 = _integrador(a=0.5, b=1.0)
    integ0.rodar([2030, 2031])
    bar1, integ1 = _integrador(a=0.5, b=1.0)
    integ1.detalhar = lambda ano, it, mod: mod == "my" and ano == 2031
    evs = _eventos_modulo(integ1, (2030, 2031))
    assert bar1.estado().equals(bar0.estado())
    com = {(ev.ano, ev.modulo) for ev in evs if ev.detalhe is not None}
    assert com == {(2031, "my")}
    assert bar1.origem(("x", "BR", "total", 2031))[1] == "mx"


@pytest.fixture
def execucao(raiz_tmp):
    rodada = Rodada(CONFIG, raiz_tmp)
    return Execucao(rodada, Fluxo.de_config(CONFIG, raiz_tmp))


def _ate_parar(exe, modo, alvo=None):
    return list(exe.avancar(modo, alvo))


def _desenha(exe):
    """Monta todas as peças da tela da parada atual (não pode dar erro)."""
    p = exe.parada
    assert narrativa(exe, p)
    if p.tipo == "modulo":
        for cada in (False, True):
            tabela_entrou(exe, p, cada)
            tabela_saiu(exe, p, cada)
    if p.tipo == "iteracao":
        tabela_iteracao(exe, p)
    if p.tipo != "fim":
        for so, cada in ((True, False), (False, True)):
            tabela_barramento(exe, p, so, cada)


def test_paradas_da_execucao(execucao, raiz_tmp):
    exe = execucao
    mods = exe.fluxo.modulos
    _ate_parar(exe, "proximo")
    p = exe.parada
    assert (p.tipo, p.ano, p.iteracao, p.indice) == ("modulo", 2026, 1, 0)
    assert p.detalhe is not None
    _desenha(exe)

    # filtro: para só nos preços ao consumidor, que leem o preço do etanol do mercado de
    # etanol (que roda depois). Na primeira iteração, ainda não há valor desse ano.
    exe.filtro = {"precos_consumidor"}
    _ate_parar(exe, "proximo")
    p = exe.parada
    assert (p.tipo, p.modulo, p.iteracao) == ("modulo", "precos_consumidor", 1)
    etanol = [lei for lei in p.detalhe.leituras if lei[0] == "preco_etanol" and lei[3] == 2026]
    assert etanol and all(classificar(lei, 2026, 1, p.modulo) == "sem" for lei in etanol)
    _desenha(exe)

    _ate_parar(exe, "iteracao")
    p = exe.parada
    assert (p.tipo, p.iteracao, p.variacao) == ("iteracao", 1, None)
    assert set(exe.por_modulo[(2026, 1)]) == set(mods)  # andou devagar: mediu todos
    _desenha(exe)

    # na segunda iteração, recebe o preço do etanol da iteração anterior (retorno)
    _ate_parar(exe, "proximo")
    p = exe.parada
    assert (p.modulo, p.iteracao) == ("precos_consumidor", 2)
    etanol = [lei for lei in p.detalhe.leituras if lei[0] == "preco_etanol" and lei[3] == 2026]
    assert {classificar(lei, 2026, 2, p.modulo) for lei in etanol} == {"retorno"}
    assert {lei[6] for lei in etanol} == {"mercado_etanol"}
    _desenha(exe)

    _ate_parar(exe, "ano")
    p = exe.parada
    assert p.tipo == "ano" and exe.anos[2026][1]
    _desenha(exe)

    # pula para 2029: para no primeiro módulo de 2029, com detalhe
    exe.filtro = set()
    _ate_parar(exe, "pular", 2029)
    p = exe.parada
    assert (p.tipo, p.ano, p.iteracao, p.indice) == ("modulo", 2029, 1, 0)
    assert p.detalhe is not None and set(exe.anos) == {2026, 2027, 2028}
    _desenha(exe)

    # o fim da iteração com variação calculada e a decisão do integrador
    exe.parar_fim_iteracao = True
    while not (exe.parada.tipo == "iteracao" and exe.parada.variacao is not None):
        _ate_parar(exe, "iteracao")
    p = exe.parada
    assert p.convergiu == (p.variacao <= exe.tolerancia)
    _desenha(exe)

    while not exe.terminou:
        _ate_parar(exe, "ano")
    assert exe.parada.tipo == "fim" and exe.pasta is not None
    assert set(exe.anos) == set(exe.rodada.anos)
    _desenha(exe)

    # o resultado é o mesmo de uma rodada normal
    normal = Rodada(CONFIG, raiz_tmp).executar(raiz_tmp / "normal")
    a = pd.read_parquet(exe.pasta / "estado.parquet")
    b = pd.read_parquet(normal / "estado.parquet")
    pd.testing.assert_frame_equal(a, b)


def test_pular_espelhos(execucao):
    exe = execucao
    exe.pular_espelhos = True
    tipos = exe.fluxo.tipos
    for _ in range(8):
        _ate_parar(exe, "proximo")
        p = exe.parada
        if p.tipo == "modulo":
            assert tipos[p.modulo] != "espelho"
