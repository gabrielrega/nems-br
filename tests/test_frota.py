"""Frota de veículos leves (FRT-1 a FRT-3): estoque por safra, fração flex e vendas."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.retro import historico as h
from nemsbr.tdm.frota import ModeloFrota, estoque, otto_efetiva, sobrevivencia

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
FROTA = CAL["frota"]
CURVAS = {c: tuple(v) for c, v in FROTA["sucateamento"].items()}
EMPLAC = pd.read_parquet(RAIZ / "dados/base/anfavea/emplacamentos_leves.parquet")


def test_sobrevivencia_comeca_em_um_e_cai():
    a, b = CURVAS["automoveis"]
    s = sobrevivencia([0, 10, 19, 40], a, b)
    assert s[0] > 0.99 and s[1] > s[2] > s[3]
    assert s[2] == pytest.approx(0.5, abs=0.05)  # vida mediana de uns 19 anos


def test_estoque_reproduz_a_frota_da_anfavea():
    anf = pd.read_parquet(RAIZ / "dados/base/anfavea/frota_estimada.parquet")
    for ano, g in anf.groupby("ano"):
        for cat in ("automoveis", "comerciais_leves"):
            v = EMPLAC[EMPLAC.categoria == cat]
            n = estoque(v, ano, {cat: CURVAS[cat]}).sum()
            assert n == pytest.approx(float(g[g.categoria == cat].frota.iloc[0]), rel=0.01)


def test_fracao_flex_do_estoque_confere_com_o_sindipecas():
    comp = h.carregar_compilado(RAIZ)
    for ano, tol in ((2012, 0.01), (2016, 0.01), (2022, 0.05)):
        n = estoque(EMPLAC, ano, CURVAS)
        f = n["flex"] / otto_efetiva(n, FROTA["peso_eletrificado"])
        assert f == pytest.approx(comp["frota_flex"]["pontos"][ano]["valor"], abs=tol)
    n25 = estoque(EMPLAC, 2025, CURVAS)
    assert n25["flex"] / otto_efetiva(n25, FROTA["peso_eletrificado"]) == pytest.approx(
        CAL["fracao_flex_ano_base"], abs=1e-4
    )


def _projetar(anos, pib, pop):
    m = ModeloFrota(FROTA, EMPLAC, 2025, FROTA["eletrificados_alvo"])
    p, v = FROTA["posse_ano_base"], FROTA["vendas_por_habitante_ano_base"]
    out = {}
    for a in anos:
        m.projetar_ano(a, pib[a], pop[a], v, p)
        n, vend = m.estado(a)
        p, v = n.sum() / (pop[a] * 1e6), vend.sum() / (pop[a] * 1e6)
        out[a] = (n, vend)
    return out


def test_vendas_pela_equacao_seguem_a_frota_e_saturam():
    anos = list(range(2026, 2051))
    pib = {a: 1.024 ** (a - 2025) for a in anos}  # perto do PDE
    pop = {a: FROTA["populacao_ano_base"] * 1.003 ** (a - 2025) for a in anos}
    r = _projetar(anos, pib, pop)
    v25 = EMPLAC[EMPLAC.ano == 2025].unidades.sum()
    assert r[2026][1].sum() == pytest.approx(v25, rel=0.15)  # sem salto no primeiro ano
    tot = {a: r[a][0].sum() for a in anos}
    assert tot[2035] > tot[2026] and tot[2050] > tot[2035]
    assert (tot[2050] - tot[2040]) < (tot[2035] - tot[2025 + 1])  # desacelera (satura)
    assert tot[2050] / (pop[2050] * 1e6) < 0.4
    # eletrificados chegam à participação do PDE em 2035
    n35 = r[2035][0]
    assert n35["eletrificado"] / n35.sum() == pytest.approx(0.080, abs=0.002)


def test_mais_renda_mais_frota():
    anos = list(range(2026, 2036))
    pop = {a: FROTA["populacao_ano_base"] for a in anos}
    base = _projetar(anos, {a: 1.02 ** (a - 2025) for a in anos}, pop)
    alto = _projetar(anos, {a: 1.03 ** (a - 2025) for a in anos}, pop)
    assert alto[2035][0].sum() > base[2035][0].sum()
