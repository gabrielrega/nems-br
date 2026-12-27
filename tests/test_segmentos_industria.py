"""Fase 5: demanda industrial movida pela produção dos segmentos do BEN (DEM-2, DEM-4, DEM-10)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.demanda import segmentos as sg
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

ENTRADAS = {"cenario_brent": "referencia", "pib_delta": 0, "hidrologia": "recente"}


def _cal(nome="calibracao_demandas.yaml"):
    return yaml.safe_load((RAIZ / "dados/parametros" / nome).read_text("utf-8"))


@pytest.fixture(scope="module")
def ben():
    return pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")


@pytest.fixture(scope="module")
def pde():
    x = pd.read_parquet(RAIZ / "dados/base/pde2035/industria_segmentos.parquet")
    return x.pivot(index="ano", columns="segmento", values="mil_tep")


@pytest.fixture(scope="module")
def estado(tmp_path_factory):
    r = Rodada("config/rodadas/fase4.yaml", RAIZ, ENTRADAS)
    r.anos = [2025, 2026, 2027]
    pasta = r.executar(tmp_path_factory.mktemp("seg"))
    return pd.read_parquet(pasta / "estado.parquet")


def test_atividade_do_grupo_aceita_indice_ou_media():
    v = {"a": 2.0, "b": 4.0}
    assert sg.atividade_do_grupo("a", v.__getitem__) == 2.0
    assert sg.atividade_do_grupo({"a": 0.25, "b": 0.75}, v.__getitem__) == pytest.approx(3.5)


@pytest.mark.parametrize("ano", [2010, 2012, 2025])
def test_consumo_por_indice_soma_a_industria_do_ben(ben, ano):
    from calibrar_demandas import GRUPOS, _ben_grupos

    tab = sg.consumo_por_indice(ben, ano, GRUPOS["industrial_total"])
    real = _ben_grupos(ben)["industrial"].loc[ano]
    for g in tab.columns:
        assert tab[g].sum() == pytest.approx(real[g], rel=1e-5), g
    # o bagaço de alimentos é todo do açúcar
    assert tab.loc["ind_alimentos", "cana"] == 0 and tab.loc["ind_acucar"].sum() > 0


@pytest.mark.parametrize(
    "nome",
    ["calibracao_demandas.yaml"]
    + [
        f"retro/calibracao_demandas_{a}_{v}.yaml"
        for a in (2010, 2012)
        for v in ("nenhuma", "pre_amostra")
    ],
)
def test_pesos_da_calibracao_somam_um(nome):
    for g, c in _cal(nome)["setores"]["industrial"]["grupos"].items():
        assert set(c["atividade"]) <= set(sg.INDICES), g
        assert sum(c["atividade"].values()) == pytest.approx(1.0, abs=1e-6), g
        assert c["elasticidade"] == 1.0  # a média só equivale à soma dos segmentos com ε = 1


def test_indices_historicos_partem_do_ano_base():
    prod = pd.read_parquet(RAIZ / "dados/base/industria/producao_segmentos.parquet")
    i = sg.indices_historicos(prod, 2010)
    assert list(i.columns) == sg.INDICES and not i.isna().any().any()
    assert np.allclose(i.loc[2010], 1.0)
    x = prod[(prod.segmento == "alimentos_e_bebidas") & (prod.componente == "acucar")]
    x = x.set_index("ano").indice
    assert i.loc[2025, "ind_acucar"] == pytest.approx(x[2025] / x[2010])


def test_segmentos_do_pde_somam_o_total_publicado(pde):
    """Totais do setor industrial da figura 2-3 do PDE 2035, 10³ tep."""
    assert set(pde.columns) == set(sg.SEGMENTO_INDICE)
    for ano, total in {2025: 96115.5, 2030: 103794.8, 2035: 114321.3}.items():
        assert pde.loc[ano].sum() == pytest.approx(total, rel=0.002)


def test_producao_pde_reproduz_o_efeito_intensidade(pde):
    esp = pd.DataFrame(
        {k: [100.0, 95.0] for k in sg.CONSUMO_ESPECIFICO}, index=[2025, 2035]
    ).assign(ind_acucar=[448.8, 429.7])
    acucar = pd.Series({2025: 44.7, 2035: 48.2})
    dln_p, partes = sg.producao_pde(pde, esp, acucar, -9000.0)
    peso = [sg._peso_log(a, b) for a, b in zip(partes.consumo_ini, partes.consumo_fim, strict=True)]
    assert float((np.array(peso) * partes.dln_intensidade).sum()) == pytest.approx(-9000.0)
    assert np.exp(dln_p["ind_acucar"]) == pytest.approx(48.2 / 44.7)
    assert np.exp(partes.dln_intensidade["ind_cimento"]) == pytest.approx(0.95)
    # consumo = produção × consumo por unidade, em cada segmento
    assert np.allclose(partes.dln_consumo, partes.dln_producao + partes.dln_intensidade)


def test_consumo_por_segmento_soma_a_industria(estado, ben):
    def v(var, ano):
        return estado[(estado.variavel == var) & (estado.ano == ano)].set_index("setor").valor

    for ano in (2025, 2026, 2027):
        seg = v("demanda_industrial_segmento", ano)
        assert set(seg.index) == set(sg.INDICES)
        assert seg.sum() == pytest.approx(v("demanda_industrial", ano)["total"], rel=1e-6)
    seg = v("demanda_industrial_segmento", 2025)
    x = ben[(ben.ano == 2025) & (ben.fonte_id == "total")].set_index("conta_id").valor
    for conta, k in sg.SEGMENTO_INDICE.items():
        modelo = seg[k] + (seg["ind_acucar"] if k == "ind_alimentos" else 0)
        assert modelo == pytest.approx(x[conta], rel=1e-5), conta


def test_choque_num_segmento_move_so_o_que_ele_usa(tmp_path):
    """Dobrar a produção de um segmento soma, em cada fonte, o consumo dele no ano base."""
    from nemsbr.demanda.modulos import DemandaSetorial

    class Estado:
        ano = 2025

        def __init__(self, choque):
            self.choque = choque

        def valor(self, variavel, regiao, setor="total", ano=None):
            return self.choque.get(setor, 1.0)

        def tem(self, *a, **k):
            return False

    m = object.__new__(DemandaSetorial)
    m.cal, m.ano_base, m.setores = _cal(), 2025, ["industrial"]
    m.contrato = type("C", (), {"le": [], "grava": []})()
    m.linha = lambda var, reg, v, setor="total": {"variavel": var, "setor": setor, "valor": v}

    def rodar(choque):
        d = m.rodar(Estado(choque), 2025)
        return {k: x.set_index("setor").valor for k, x in d.groupby("variavel")}

    a, b = rodar({}), rodar({"ind_cimento": 2.0})
    seg_a, seg_b = a["demanda_industrial_segmento"], b["demanda_industrial_segmento"]
    assert seg_b["ind_cimento"] == pytest.approx(2 * seg_a["ind_cimento"])
    assert seg_b.drop("ind_cimento").to_numpy() == pytest.approx(
        seg_a.drop("ind_cimento").to_numpy()
    )
    dif = b["demanda_industrial"] - a["demanda_industrial"]
    assert dif["total"] == pytest.approx(seg_a["ind_cimento"])
    assert dif["cana"] == pytest.approx(0.0, abs=1e-6)
