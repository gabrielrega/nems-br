"""A busca do Brent de equilíbrio (WHM-21), sem o pacote do WEPS."""

import numpy as np
import pytest

from weps.brent_endogeno import achar_preco


def chamada(p: float) -> float:
    return 60 - 8 * np.log(p)


@pytest.mark.parametrize("perto", [None, 70.0, 95.0, 149.0])
def test_acha_o_preco_em_que_cabe(perto):
    preco, excesso = achar_preco(chamada, 25.0, 60.0, 150.0, perto)
    assert chamada(preco) == pytest.approx(25.0, abs=0.006)
    assert excesso == 0


@pytest.mark.parametrize("perto", [None, 70.0])
def test_piso_e_maximo(perto):
    assert achar_preco(chamada, 40.0, 60.0, 150.0, perto) == (60.0, 0.0)
    preco, excesso = achar_preco(chamada, 10.0, 60.0, 150.0, perto)
    assert preco == pytest.approx(150.0)
    assert excesso == pytest.approx(chamada(150.0) - 10.0)
