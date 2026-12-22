"""Fase 5: escolha dos flex com uso por idade, carros a etanol à parte e inércia (TDM-2)."""

import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.tdm.modulos import custo_otto, logit_flex

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import avaliar_flex as af  # noqa: E402

CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
PAR = yaml.safe_load((RAIZ / "dados/parametros/tdm_br.yaml").read_text("utf-8"))["adotado"]


@pytest.fixture(scope="module")
def avaliacao():
    return af.avaliar()


def test_constante_reproduz_o_ano_base_dado_o_ano_anterior():
    g = PAR["flex"]
    for r in CAL["regioes"].values():
        s = logit_flex(
            r["constante_logit"],
            g["gama"],
            r["preco_gasolina_c"],
            r["preco_etanol_hidratado"],
            CAL["mistura_anidro_ano_base"],
            g["lambda"],
            r["participacao_flex_ano_anterior"],
        )
        assert s == pytest.approx(r["participacao_flex"], abs=1e-4)


def test_inercia_reparte_a_resposta_entre_os_anos():
    def caminho(s0, pg):
        s = s0
        for _ in range(30):
            s = logit_flex(-0.5, 0.8, pg, 4.2, 0.27, 0.3, s)
        return s

    base = caminho(0.5, 6.0)
    um_ano = logit_flex(-0.5, 0.8, 6.5, 4.2, 0.27, 0.3, base)
    assert base < um_ano < caminho(base, 6.5)


def test_custo_do_otto_inclui_os_carros_a_etanol():
    a = custo_otto(0.3, 0.8, 6.0, 4.2, 0.27, 0.05)
    assert a == pytest.approx(custo_otto(0.3 + 0.05 / 0.8, 0.8, 6.0, 4.2, 0.27))


def test_distribuicao_dos_carros_a_etanol_vem_das_vendas_de_2001_2002():
    w = {r: v["intensidade_etanol_dedicado"] for r, v in CAL["regioes"].items()}
    assert w["N"] < w["NE"] < w["S"] < w["CO"]
    vendas = pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet")
    v = vendas[vendas.ano.isin([2001, 2002])]
    assert v.groupby("ano").mes.nunique().eq(12).all()


def test_participacao_dos_flex_fica_abaixo_de_um(avaliacao):
    _, s = avaliacao
    assert s["estoque (antes)"].max() > 1  # o defeito que motivou a mudança
    assert s["uso, carros a etanol à parte"].max() < 0.85


def test_adotada_erra_menos_que_a_anterior_e_que_o_passeio_aleatorio(avaliacao):
    tab, _ = avaliacao
    t = tab[tab.conjunto == "amostra toda"].set_index("versao")
    adotada = t.loc["uso, carros a etanol à parte, inércia (adotada)"]
    for outra in ("estoque (antes)", "passeio aleatório", "AR(1)"):
        assert adotada.mape < t.loc[outra, "mape"]
    assert adotada.base_2010 < 0.15
    # só com o passado, melhora sobre a anterior, sem bater o passeio aleatório
    r = tab[tab.conjunto == "recursivo"].set_index("versao").mape
    assert r[adotada.name] < 0.7 * r["estoque (antes)"]


def test_retro_do_etanol_e_da_gasolina_dentro_de_dez_por_cento():
    for ab in (2010, 2012):
        txt = (RAIZ / f"docs/comparacao/retro{ab}.md").read_text("utf-8")
        for linha in ("Rodoviário: Gasolina A", "Rodoviário: Etanol (anidro e hidratado)"):
            erro = next(x for x in txt.splitlines() if x.startswith(f"| {linha} |"))
            assert float(erro.split("|")[2].strip().rstrip("%").replace(",", ".")) < 10
