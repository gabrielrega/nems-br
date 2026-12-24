"""Frota de veículos leves (FRT-1 a FRT-3): estoque por safra, fração flex e vendas."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.retro import historico as h
from nemsbr.tdm.frota import (
    ConsumoSafra,
    ModeloFrota,
    estoque,
    otto_efetiva,
    parcelas_uso,
    quilometragem,
    sobrevivencia,
)
from nucleo.rodada import Rodada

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


def test_parcelas_do_uso_pesam_mais_os_carros_novos():
    f, e = parcelas_uso(EMPLAC, 2025, CURVAS, FROTA["peso_eletrificado"])
    assert f == pytest.approx(CAL["fracao_flex_ano_base"], abs=1e-4)
    assert e == pytest.approx(CAL["fracao_etanol_dedicado_ano_base"], abs=1e-4)
    # quilometragem do inventário do MMA: metade no ano da venda, queda até 2.000 km
    assert quilometragem([0, 1, 10, 30, 45]).tolist() == [10000, 19400, 14000, 2000, 2000]
    n = estoque(EMPLAC, 2010, CURVAS)
    f10, e10 = parcelas_uso(EMPLAC, 2010, CURVAS, FROTA["peso_eletrificado"])
    otto = otto_efetiva(n, FROTA["peso_eletrificado"])
    assert f10 > 1.1 * n["flex"] / otto  # os flex eram os carros novos
    assert e10 < 0.7 * n["etanol"] / otto  # os carros a etanol, os velhos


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


def _consumo():
    tabela = pd.read_parquet(RAIZ / "dados/base/frota/consumo_safra.parquet")
    return ConsumoSafra(
        tabela, dict.fromkeys(("gasolina", "flex", "etanol", "flex_etanol"), 1), 2025
    )


def test_consumo_por_safra_melhora_e_a_frota_segue_devagar():
    c, peso = _consumo(), FROTA["peso_eletrificado"]
    frota10, novos10 = c.medias(EMPLAC, 2010, CURVAS, peso, 0.0)
    frota25, novos25 = c.medias(EMPLAC, 2025, CURVAS, peso, 0.0)
    assert novos25 < novos10 and frota25 < frota10
    # km/l dos flex de 2024 no inventário; 2025 repete 2024
    assert c.por_km("automoveis", "flex", 2025, 0.0) == pytest.approx(1 / 14.93)
    assert c.por_km("automoveis", "gasolina", 1970, 0.0) == pytest.approx(1 / 8.90)
    # o ganho só vale depois do ano base
    assert c.por_km("automoveis", "flex", 2020, 0.02) == c.por_km("automoveis", "flex", 2020, 0.0)
    assert c.por_km("automoveis", "flex", 2035, 0.02) == pytest.approx(1 / 14.93 / 1.02**10)


def test_ganho_de_eficiencia_reduz_a_gasolina_com_rebote(raiz_tmp):
    def rodar(**entradas):
        r = Rodada("config/rodadas/fase2.yaml", raiz_tmp, entradas)
        r.anos = list(range(2025, 2036))
        e = pd.read_parquet(r.executar(raiz_tmp / f"r{len(entradas)}") / "estado.parquet")
        return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor

    ref, efic = rodar(), rodar(ganho_eficiencia=3.0)
    k = "consumo_especifico"
    assert ref[k, "frota", 2025] == pytest.approx(1)
    assert ref[k, "frota", 2035] == pytest.approx(ref[k, "frota_referencia", 2035])
    razao = efic[k, "frota", 2035] / ref[k, "frota", 2035]
    assert razao < 0.96

    def otto(e):
        c = e["transporte_consumo"]
        return sum(c[s, 2035] for s in ("gasolina_a", "etanol_anidro", "etanol_hidratado"))

    # a energia cai, mas menos do que o consumo por km: o carro que gasta menos roda mais
    assert razao < otto(efic) / otto(ref) < 0.99
