"""Produção física da indústria por segmento do BEN (motor do IDM-BR)."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.dados import producao as pr

RAIZ = Path(__file__).resolve().parents[1]
PASTA = RAIZ / "dados/base/industria"
SEG = pd.read_parquet(PASTA / "producao_segmentos.parquet")
FISICA = pd.read_parquet(PASTA / "producao_fisica.parquet")
PIM = pd.read_parquet(PASTA / "pim_anual.parquet")
PESOS = yaml.safe_load((PASTA / "pesos.yaml").read_text("utf-8"))
TOTAL = SEG[SEG.componente == "total"].pivot(index="ano", columns="segmento", values="indice")


def _consumo() -> pd.DataFrame:
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    c = ben[(ben.fonte_id == "total") & ben.conta_id.isin([*pr.SEGMENTOS, "industrial_total"])]
    return c.pivot(index="ano", columns="conta_id", values="valor")


def test_segmentos_sao_os_do_ben_e_nao_tem_falha():
    assert set(TOTAL.columns) == set(pr.SEGMENTOS)
    assert list(TOTAL.index) == list(range(pr.ANO_INI, pr.ANO_FIM + 1))
    assert (SEG.indice > 0).all()
    assert TOTAL.loc[pr.ANO_INDICE].to_numpy() == pytest.approx(100.0)
    c = _consumo()
    assert c[pr.SEGMENTOS].sum(axis=1).to_numpy() == pytest.approx(
        c["industrial_total"].to_numpy(), rel=1e-6
    )


def test_toneladas_e_indice_contam_a_mesma_historia():
    f = FISICA.pivot(index="ano", columns="produto", values="mil_t")
    assert f.loc[2025, "ferro_gusa_e_aco"] == pytest.approx(33408.9, abs=0.1)  # Aço Brasil
    for s in ("cimento", "ferro_gusa_e_aco", "ferro_ligas", "papel_e_celulose"):
        razao = f.loc[2025, s] / f.loc[2010, s]
        assert TOTAL.loc[2025, s] / TOTAL.loc[2010, s] == pytest.approx(razao)
    assert f["ferro_ligas"].first_valid_index() == 1973  # os zeros da tabela são falta de dado


def test_nao_ferrosos_em_2025_seguem_a_pim():
    s = "nao_ferrosos_e_outros_da_metalurgia"
    pim = PIM[(PIM.uf == "BR") & (PIM.codigo == pr.PIM_NAO_FERROSOS)].set_index("ano")["indice"]
    esperado = pim[2025] / pim[2024]
    assert TOTAL.loc[2025, s] / TOTAL.loc[2024, s] == pytest.approx(esperado)
    linha = SEG[(SEG.segmento == s) & (SEG.ano == 2025)].iloc[0]
    assert linha.origem == "pim_encadeada" and linha.mil_t < 4500  # original preservado


def test_alimentos_sao_a_media_dos_componentes():
    a = SEG[SEG.segmento == "alimentos_e_bebidas"].pivot(
        index="ano", columns="componente", values="indice"
    )
    w = PESOS["alimentos_e_bebidas"]
    media = w["acucar"] * a["acucar"] + w["exceto_acucar"] * a["exceto_acucar"]
    assert a["total"].to_numpy() == pytest.approx(media.to_numpy(), rel=1e-3)


def test_pesos_somam_um():
    for w in PESOS.values():
        assert sum(w.values()) == pytest.approx(1.0, abs=1e-3)


def test_encadear_preserva_a_principal_e_segue_a_auxiliar():
    p = pd.Series({2001: 10.0, 2002: 20.0, 2003: 99.0})
    aux = pd.Series({2000: 1.0, 2001: 2.0, 2002: 4.0, 2003: 6.0})
    s = pr.encadear(p, aux, [2000, 2003])
    assert s.to_dict() == pytest.approx({2000: 5.0, 2001: 10.0, 2002: 20.0, 2003: 30.0})


def test_media_ponderada_recusa_serie_sem_peso():
    i = pd.DataFrame({"a": [100.0], "b": [100.0]}, index=[pr.ANO_INDICE])
    with pytest.raises(ValueError, match="b"):
        pr.media_ponderada(i, pd.Series({"a": 1.0}))


def test_intensidade_fixa_explica_o_consumo_industrial():
    """Com o consumo por unidade de 2010, a produção por segmento erra menos de 3% na média."""
    c = _consumo()
    anos = range(2011, pr.ANO_FIM + 1)
    prev = (c.loc[2010, pr.SEGMENTOS] * TOTAL.loc[anos] / TOTAL.loc[2010]).sum(axis=1)
    assert (prev / c.loc[anos, "industrial_total"] - 1).abs().mean() < 0.03
