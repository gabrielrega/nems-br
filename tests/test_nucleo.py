import math

import pandas as pd
import pytest

from nucleo import (
    Barramento,
    ConfigConvergencia,
    Contrato,
    ErroContrato,
    Integrador,
    Modulo,
    Registro,
    VisaoEstado,
)
from nucleo.registro import ErroRegistro, Variavel


# --- registro sintético para testar o integrador sem depender do config real ---------
def _registro_xy() -> Registro:
    reg = Registro(regioes={"BR": "Brasil"}, setores={"total": "total"})
    for nome in ["x", "y"]:
        reg.variaveis[nome] = Variavel(
            nome, nome, "u", frozenset({"BR"}), frozenset({"total"}), 1e-9
        )
    return reg


def _contrato(nome, le, grava, **params):
    return Contrato(
        modulo=nome,
        tipo="nativo",
        descricao="",
        classe="",
        le=tuple(le),
        grava=tuple(grava),
        parametros=params,
    )


class Afim(Modulo):
    """saida = a * entrada + b"""

    def rodar(self, estado: VisaoEstado, ano: int) -> pd.DataFrame:
        (entra,), (sai,) = self.contrato.le, self.contrato.grava
        x = estado.valor(entra, "BR", padrao=0.0)
        return pd.DataFrame([self.linha(sai, "BR", self.p["a"] * x + self.p["b"])])


def _integrador(a, b, tol=1e-6, max_it=200, relax=None, a_y=None, b_y=None, acel="fixa"):
    """x = a * y + b  e  y = a_y * x + b_y (por padrão, a_y = a e b_y = b)."""
    reg = _registro_xy()
    bar = Barramento(reg)
    a_y = a if a_y is None else a_y
    b_y = b if b_y is None else b_y
    mods = [
        Afim(_contrato("mx", ["y"], ["x"], a=a, b=b), raiz="."),
        Afim(_contrato("my", ["x"], ["y"], a=a_y, b=b_y), raiz="."),
    ]
    cfg = ConfigConvergencia(
        tolerancia=tol, max_iteracoes=max_it, relaxacao=relax or {}, aceleracao=acel
    )
    return bar, Integrador(bar, mods, cfg)


def test_integrador_converge_para_o_ponto_fixo():
    # x = 0.5 y + 1 e y = 0.5 x + 1  ->  x = y = 2
    bar, integ = _integrador(0.5, 1.0)
    (status,) = integ.rodar([2030])
    assert status.convergiu
    assert bar.valor("x", 2030, "BR") == pytest.approx(2.0, rel=1e-5)
    assert bar.valor("y", 2030, "BR") == pytest.approx(2.0, rel=1e-5)


def test_relaxacao_faz_convergir_um_laco_que_oscila():
    # x = -1.5 y + 5 e y = x: o laço oscila e diverge sem relaxação; ponto fixo x = y = 2
    _, sem = _integrador(-1.5, 5.0, max_it=30, a_y=1.0, b_y=0.0)
    assert not sem.rodar([2030])[0].convergiu
    bar, com = _integrador(-1.5, 5.0, max_it=200, relax={"x": 0.5}, a_y=1.0, b_y=0.0)
    (status,) = com.rodar([2030])
    assert status.convergiu
    assert bar.valor("x", 2030, "BR") == pytest.approx(2.0, rel=1e-4)


@pytest.mark.parametrize("a", [-1.5, -3.0, -0.2])
def test_secante_acha_o_mesmo_ponto_fixo_em_menos_iteracoes(a):
    """Laço tipo cobweb x = a·y + b, y = x: a relaxação adaptativa (secante) chega ao mesmo
    ponto fixo que a relaxação fixa, com menos iterações."""
    b = 2.0 * (1 - a)  # ponto fixo x = y = 2
    bar_f, fixa = _integrador(a, b, max_it=500, relax={"x": 0.2}, a_y=1.0, b_y=0.0)
    bar_s, sec = _integrador(a, b, max_it=500, relax={"x": 0.2}, a_y=1.0, b_y=0.0, acel="secante")
    (st_f,), (st_s,) = fixa.rodar([2030]), sec.rodar([2030])
    assert st_f.convergiu and st_s.convergiu
    assert bar_s.valor("x", 2030, "BR") == pytest.approx(2.0, rel=1e-5)
    assert st_s.iteracoes < st_f.iteracoes


def test_aceleracao_desconhecida_e_recusada():
    with pytest.raises(ValueError, match="aceleração"):
        _integrador(0.5, 1.0, acel="newton")


def test_convergencia_mede_o_residuo_bruto_e_nao_o_relaxado():
    bar, integ = _integrador(0.5, 1.0, tol=1e-6, max_it=3000, relax={"x": 0.1, "y": 0.1})
    (status,) = integ.rodar([2030])
    assert status.convergiu
    # com lambda pequeno, parar cedo pelo valor relaxado deixaria x longe de 2
    assert bar.valor("x", 2030, "BR") == pytest.approx(2.0, rel=1e-4)


def test_historico_guarda_todas_as_iteracoes():
    bar, integ = _integrador(0.5, 1.0)
    (status,) = integ.rodar([2030])
    hist = bar.historico()
    assert hist["iteracao"].max() == status.iteracoes
    assert set(hist["modulo"]) == {"mx", "my"}


# --- contratos e visão restrita ------------------------------------------------------
def test_visao_bloqueia_variavel_nao_declarada_e_ano_futuro():
    reg = _registro_xy()
    bar = Barramento(reg)
    bar.semear(
        pd.DataFrame(
            [{"variavel": "y", "regiao": "BR", "setor": "total", "ano": 2031, "valor": 1.0}]
        )
    )
    visao = VisaoEstado(bar, _contrato("m", [], ["x"]), 2030)
    with pytest.raises(ErroContrato, match="não está declarada"):
        visao.valor("y", "BR")
    visao2 = VisaoEstado(bar, _contrato("m", ["y"], ["x"]), 2030)
    with pytest.raises(ErroContrato, match="posterior"):
        visao2.valor("y", "BR", ano=2031)


@pytest.mark.parametrize(
    "linhas, erro",
    [
        ([{"variavel": "y", "regiao": "BR", "setor": "total", "valor": 1}], "não declaradas"),
        ([], "não gravou"),
        ([{"variavel": "x", "regiao": "SP", "setor": "total", "valor": 1}], "regiões"),
        ([{"variavel": "x", "regiao": "BR", "setor": "total", "valor": math.nan}], "não finitos"),
        ([{"variavel": "x", "regiao": "BR", "setor": "total", "valor": 1}] * 2, "duplicadas"),
        (
            [{"variavel": "x", "regiao": "BR", "setor": "total", "valor": 1, "ano": 2031}],
            "outro ano",
        ),
    ],
)
def test_validar_saida_recusa_saidas_fora_do_contrato(linhas, erro):
    c = _contrato("m", [], ["x"])
    df = pd.DataFrame(
        linhas,
        columns=["variavel", "regiao", "setor", "valor"]
        + (["ano"] if linhas and "ano" in linhas[0] else []),
    )
    with pytest.raises(ErroContrato, match=erro):
        c.validar_saida(df, 2030, _registro_xy())


def test_contrato_com_variavel_fora_do_registro(tmp_path, registro):
    arq = tmp_path / "c.yaml"
    arq.write_text("modulo: m\ntipo: real\ndescricao: d\nclasse: a:B\ngrava: [nao_existe]\n")
    with pytest.raises(ErroRegistro):
        Contrato.carregar(arq, registro)


def test_contrato_espelho_exige_fonte(tmp_path, registro):
    arq = tmp_path / "c.yaml"
    arq.write_text("modulo: m\ntipo: espelho\ndescricao: d\nclasse: a:B\ngrava: [brent]\n")
    with pytest.raises(ErroContrato, match="fonte"):
        Contrato.carregar(arq, registro)


def test_registro_real_carrega(registro):
    assert registro.variavel("brent").unidade == "USD/bbl"
    assert set(registro.grupos_regionais["sin"]) == {"SIN_SECO", "SIN_S", "SIN_NE", "SIN_N"}


def test_barramento_salva_e_carrega(tmp_path):
    bar, integ = _integrador(0.5, 1.0)
    integ.rodar([2030, 2031])
    bar.salvar(tmp_path)
    de_volta = Barramento.carregar(tmp_path, bar.registro)
    pd.testing.assert_frame_equal(bar.estado(), de_volta.estado())
    assert len(de_volta.historico()) == len(bar.historico())
