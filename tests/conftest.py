import shutil
from pathlib import Path

import pytest

from nemsbr.entradas import brent
from nucleo import Registro

RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture
def registro() -> Registro:
    return Registro.carregar(RAIZ / "config")


def montar_raiz(destino: Path) -> Path:
    """Cópia mínima do repositório com um cenário de Brent sintético."""
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, destino / pasta)
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=7)
    brent.salvar("referencia", brent.gerar(p), p, destino)
    return destino


@pytest.fixture
def raiz_tmp(tmp_path: Path) -> Path:
    return montar_raiz(tmp_path)
