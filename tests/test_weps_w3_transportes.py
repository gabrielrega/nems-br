"""W3, transportes: o módulo contra o restart publicado e a opção que o liga à demanda mundial."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

RAIZ = Path(__file__).resolve().parents[1]
if not (RAIZ / "build/weps/transportes.npz").exists():
    pytest.skip("precisa do pacote do WEPS (scripts/weps_importar.py)", allow_module_level=True)

from weps import REGIOES  # noqa: E402
from weps.transportes import COMBUSTIVEIS, TOMADA, Transportes  # noqa: E402
from weps.transportes_dados import CASOS, carregar  # noqa: E402
from weps.transportes_mundo import CENARIOS, TransporteMundo, metas  # noqa: E402
from weps.transportes_portao import comparar  # noqa: E402


@pytest.mark.parametrize("caso", CASOS)
def test_bate_com_o_restart_publicado(caso):
    """Gasolina e diesel por modo e região, fora dos EUA (a EIA troca os deles pelos do AEO). O
    restart não está todo convergido, sobretudo no HP: o original em Fortran, compilado e rodado com
    estas mesmas entradas, desvia do publicado igual a este módulo (0,003% entre os dois)."""
    t = comparar(RAIZ, caso)
    t = t[(t.regiao != "USA") & t.combustivel.isin(["mg", "ds"])]
    grandes = t[t.publicado > 50]
    assert (grandes.erro.abs() <= 0.005).mean() > 0.97
    assert grandes.erro.abs().max() < 0.05
    mundo = t.groupby(["combustivel", "ano"])[["modulo", "publicado"]].sum()
    assert (mundo.modulo / mundo.publicado - 1).abs().max() < 0.005


@pytest.fixture(scope="module")
def mundo():
    m = TransporteMundo(RAIZ, "politicas_declaradas")
    for a in range(2022, 2051):
        m.diferenca(a, "HP", 0.0)
    return m


def test_metas_sao_atingidas(mundo):
    alvo = metas(RAIZ / CENARIOS, "politicas_declaradas")
    for ano, r in ((2025, "CHI"), (2030, "OAS"), (2035, "EUR"), (2035, "USA")):
        i, k = ano - 1980, REGIOES.index(r)
        assert mundo.com.parte_venda_tec[i, k, 0, TOMADA].sum() == pytest.approx(alvo[i, k])
    # conferência com um número que não entrou na conta: cerca de metade das vendas em 2035 (AIE)
    v = mundo.com.venda_tec[2035 - 1980, :, 0]
    assert 0.45 < v[:, TOMADA].sum() / v.sum() < 0.55


def test_sem_numero_da_aie_nada_muda(mundo):
    for a in (2030, 2050):
        d = mundo.diferenca(a, "HP", 0.0)
        for r in ("RUS", "URA", "MID", "AFR", "BRZ"):
            assert np.allclose(d[REGIOES.index(r)], 0.0, atol=1e-6)
        china = d[REGIOES.index("CHI")]
        assert china[COMBUSTIVEIS.index("mg")] < 0 < china[COMBUSTIVEIS.index("el")]


def test_refazer_o_ano_nao_muda_o_passado():
    m = TransporteMundo(RAIZ, "politicas_atuais")
    primeira = {a: m.diferenca(a, "HP", 0.0).copy() for a in range(2022, 2029)}
    m.diferenca(2028, "HP", 0.7)
    assert not np.allclose(m.diferenca(2028, "LP", 0.5), primeira[2028], atol=1e-9)
    assert np.allclose(m.diferenca(2028, "HP", 0.0), primeira[2028], rtol=1e-12)


def test_ajuste_so_mexe_no_ano_pedido(mundo):
    x = pd.DataFrame(
        [
            ("CHI", "gasoline", 2040, 3.0),
            ("CHI", "gasoline", 2041, 3.0),
            ("BRZ", "gasoline", 2040, 1.0),
        ],
        columns=["ieo", "produto", "ano", "valor"],
    )
    y = mundo.ajustar(x, 2040, "HP", 0.0)
    assert y.valor[0] < 3.0 and y.valor[1] == 3.0 and y.valor[2] == 1.0


def test_cenario_invalido():
    with pytest.raises(ValueError, match="eletricos_mundo"):
        TransporteMundo(RAIZ, "muitos")


def test_a_conta_e_leve():
    par, casos = carregar(RAIZ)
    m = Transportes(par, casos["R"])
    assert np.isfinite([m.resolver(a).sum() for a in range(2022, 2051)]).all()
