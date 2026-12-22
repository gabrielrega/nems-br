"""Passo a passo: o detalhe do integrador, a trilha gravada e as paradas da interface."""

import pandas as pd
import pytest
import yaml
from conftest import montar_raiz
from test_nucleo import _integrador

from interface.passo import (
    Reproducao,
    classificar,
    narrativa,
    tabela_barramento,
    tabela_entrou,
    tabela_iteracao,
    tabela_saiu,
)
from nucleo.fluxo import Fluxo
from nucleo.rodada import Rodada
from nucleo.trilha import Trilha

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


@pytest.fixture(scope="module")
def feita(tmp_path_factory):
    """Uma rodada pronta, com os eventos emitidos enquanto ela rodava."""
    raiz = tmp_path_factory.mktemp("raiz")
    montar_raiz(raiz)
    rodada = Rodada(CONFIG, raiz)
    eventos = list(rodada.passos(raiz / "rodadas" / "r1"))
    return raiz, rodada, eventos


@pytest.fixture
def rep(feita):
    raiz, rodada, _ = feita
    man = yaml.safe_load((rodada.pasta / "manifesto.yaml").read_text(encoding="utf-8"))
    return Reproducao.carregar(rodada.pasta, Fluxo.de_config(CONFIG, raiz), rodada.registro, man)


def test_trilha_devolve_os_eventos_da_rodada(feita):
    _, rodada, eventos = feita
    trilha = Trilha.carregar(rodada.pasta)
    assert len(trilha) == len(eventos)
    assert [trilha.evento(k) for k in range(len(eventos))] == eventos


def test_trilha_nao_muda_o_resultado_e_pode_ser_desligada(feita, tmp_path):
    raiz, rodada, _ = feita
    sem = Rodada(CONFIG, raiz).executar(tmp_path / "sem", trilha=False)
    assert not Trilha.existe(sem) and Trilha.existe(rodada.pasta)
    for nome in ("estado", "historico", "convergencia"):
        a = pd.read_parquet(rodada.pasta / f"{nome}.parquet")
        pd.testing.assert_frame_equal(a, pd.read_parquet(sem / f"{nome}.parquet"))


def test_barramento_reconstruido_no_fim_do_ano_e_o_estado_final(feita, rep):
    _, rodada, _ = feita
    estado = pd.read_parquet(rodada.pasta / "estado.parquet")
    rep.ir_para_fim()
    for ano in (rodada.anos[0], rodada.anos[-1]):
        final = estado[estado["ano"] == ano]
        esperado = {(v, r, s): x for v, r, s, _, x in final.itertuples(index=False, name=None)}
        assert {lin[:3]: lin[3] for lin in rep.registro_do_ano(ano)} == esperado


def _desenha(rep):
    """Monta todas as peças da tela da parada atual (não pode dar erro)."""
    p = rep.parada
    assert narrativa(rep, p)
    if p.tipo == "modulo":
        for cada in (False, True):
            tabela_entrou(rep, p, cada)
            tabela_saiu(rep, p, cada)
    if p.tipo == "iteracao":
        tabela_iteracao(rep, p)
    for so, cada in ((True, False), (False, True)):
        tabela_barramento(rep, p, so, cada)


def test_paradas_para_a_frente(rep):
    p = rep.parada
    assert (p.tipo, p.ano, p.iteracao, p.indice) == ("modulo", 2026, 1, 0)
    _desenha(rep)

    # filtro: para só nos preços ao consumidor, que leem o preço do etanol do mercado de
    # etanol (que roda depois). Na primeira iteração, ainda não há valor desse ano.
    rep.filtro = {"precos_consumidor"}
    rep.andar("passo")
    p = rep.parada
    assert (p.tipo, p.modulo, p.iteracao) == ("modulo", "precos_consumidor", 1)
    etanol = [lei for lei in p.detalhe.leituras if lei[0] == "preco_etanol" and lei[3] == 2026]
    assert etanol and all(classificar(lei, 2026, 1, p.modulo) == "sem" for lei in etanol)
    _desenha(rep)

    rep.andar("iteracao")
    p = rep.parada
    assert (p.tipo, p.iteracao, p.variacao) == ("iteracao", 1, None)
    assert set(rep.medidas(2026, 1)) == set(rep.fluxo.modulos)
    _desenha(rep)

    # na segunda iteração, recebe o preço do etanol da iteração anterior (retorno)
    rep.andar("passo")
    p = rep.parada
    assert (p.modulo, p.iteracao) == ("precos_consumidor", 2)
    etanol = [lei for lei in p.detalhe.leituras if lei[0] == "preco_etanol" and lei[3] == 2026]
    assert {classificar(lei, 2026, 2, p.modulo) for lei in etanol} == {"retorno"}
    assert {lei[6] for lei in etanol} == {"mercado_etanol"}
    _desenha(rep)

    rep.andar("iteracao")
    p = rep.parada
    assert p.convergiu == (p.variacao <= rep.tolerancia)
    _desenha(rep)

    rep.andar("ano")
    assert rep.parada.tipo == "ano" and rep.parada.ano == 2026 and rep.anos[2026][1]
    _desenha(rep)


def test_voltar_passa_pelas_mesmas_paradas(rep):
    for modo in ("passo", "iteracao", "ano"):
        rep.ir_para_inicio()
        ida = [rep.pos]
        while rep.andar(modo):
            ida.append(rep.pos)
        assert rep.no_fim and rep.parada.tipo == "fim"
        assert not rep.andar(modo)
        volta = [rep.pos]
        while rep.andar(modo, -1):
            volta.append(rep.pos)
        # por iteração e por ano, a volta vai até o primeiro fim, sem o ponto de partida
        assert volta[::-1] == (ida if modo == "passo" else ida[1:])
    rep.ir_para_fim()
    _desenha(rep)


def test_ir_direto_a_um_ponto(rep):
    assert rep.ir_para(2040, 2, "mercado_etanol")
    p = rep.parada
    assert (p.ano, p.iteracao, p.modulo) == (2040, 2, "mercado_etanol")
    assert rep.ir_para(2029)
    assert (rep.parada.ano, rep.parada.iteracao, rep.parada.indice) == (2029, 1, 0)
    assert rep.ir_para(2030, 999) and rep.parada.iteracao == rep.anos[2030][0]
    antes = rep.pos
    assert not rep.ir_para(1999) and not rep.ir_para(2030, 1, "nao_existe")
    assert rep.pos == antes


def test_pular_espelhos(rep):
    rep.pular_espelhos = True
    for _ in range(8):
        rep.andar("passo")
        if rep.parada.tipo == "modulo":
            assert rep.fluxo.tipos[rep.parada.modulo] != "espelho"
