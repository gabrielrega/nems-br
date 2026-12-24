"""Fase 5: consumo do setor energético movido pela oferta que o usa (DEM-5)."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))


@pytest.fixture(scope="module")
def estado(tmp_path_factory):
    entradas = {"cenario_brent": "referencia", "pib_delta": 0, "hidrologia": "recente"}
    r = Rodada("config/rodadas/fase4.yaml", RAIZ, entradas)
    r.anos = [2025, 2026, 2027, 2028]
    return pd.read_parquet(r.executar(tmp_path_factory.mktemp("se")) / "estado.parquet")


def _i(estado, variavel, setor="total", ano=2028):
    """Valor do ano sobre o de 2025."""
    x = estado[(estado.variavel == variavel) & (estado.regiao == "BR") & (estado.setor == setor)]
    x = x.set_index("ano").valor
    return float(x[ano] / x[2025])


def test_bagaco_segue_o_etanol_de_cana(estado):
    cana = _i(estado, "etanol_demanda") * _i(estado, "etanol_cana_razao")
    assert _i(estado, "demanda_setor_energetico", "cana") == pytest.approx(cana, rel=2e-3)
    # o milho avança no PDE: o bagaço cresce menos que a demanda de etanol
    assert _i(estado, "etanol_cana_razao") < 1
    assert cana < _i(estado, "etanol_demanda")


def test_diesel_fixo_e_eletricidade_pela_media_das_ofertas(estado):
    assert _i(estado, "demanda_setor_energetico", "oleo_diesel") == pytest.approx(1.0)
    pesos = CAL["energetico"]["pesos_composto"]
    assert sum(pesos.values()) == pytest.approx(1.0) and len(set(pesos.values())) == 1
    partes = {
        "refino": _i(estado, "demanda_setor_energetico", "derivados_petroleo"),
        "ep": _i(estado, "producao_petroleo"),
        "etanol_cana": _i(estado, "demanda_setor_energetico", "cana"),
    }
    media = sum(w * partes[k] for k, w in pesos.items())
    assert _i(estado, "demanda_setor_energetico", "eletricidade") == pytest.approx(media, rel=2e-3)


def test_etanol_de_cana_explica_o_bagaco_melhor_que_o_passeio_aleatorio():
    import avaliar_energetico as av

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    cons = av._ben_grupos(ben)["setor_energetico"]
    m, y = av.motores(ben), cons["cana"].astype(float)
    novo, e5 = av.avaliar(
        y, lambda b: av._prev(y, av._atividade(m, ["etanol_cana"], cons, b), 1, False, b)
    )
    rw, rw5 = av.avaliar(y, lambda b: pd.Series(y.loc[b], index=range(b + 1, av.FIM + 1)))
    assert max(novo.values()) < 0.05
    assert all(novo[k] < rw[k] for k in rw)
    assert av._dm(e5.abs(), rw5.abs()) < 0.05


def test_retro_usa_o_etanol_de_cana_realizado():
    for ab in (2010, 2012):
        x = pd.read_parquet(RAIZ / f"dados/espelhos/retro/motores_{ab}_nenhuma.parquet")
        r = x[x.variavel == "etanol_cana_razao"].set_index("ano").valor
        assert r[ab] == pytest.approx(1.0)
        assert r[2025] < 0.8  # milho e menos exportação
