"""W3, transportes: o módulo contra o restart publicado."""

from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
if not (RAIZ / "build/weps/transportes.npz").exists():
    pytest.skip("precisa do pacote do WEPS (scripts/weps_importar.py)", allow_module_level=True)

from weps.transportes import Transportes  # noqa: E402
from weps.transportes_dados import CASOS, carregar  # noqa: E402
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


def test_a_conta_e_leve():
    par, casos = carregar(RAIZ)
    m = Transportes(par, casos["R"])
    assert np.isfinite([m.resolver(a).sum() for a in range(2022, 2051)]).all()
