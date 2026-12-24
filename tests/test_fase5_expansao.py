"""Fase 5: expansão da capacidade elétrica decidida pelo modelo (ECP-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_expansao.yaml").read_text("utf-8"))
NOVA = "eletricidade_capacidade_nova"


def _rodar(raiz, saida, config="fase5", fim=2035, inicio=2025, **entradas):
    cfg = raiz / f"config/rodadas/{config}.yaml"
    original = cfg.read_text("utf-8")
    d = yaml.safe_load(original)
    d["anos"] = {"inicio": inicio, "fim": fim}
    d["entradas"].update(entradas)
    try:
        cfg.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
        pasta = Rodada(f"config/rodadas/{config}.yaml", raiz).executar(raiz / saida)
    finally:
        cfg.write_text(original, encoding="utf-8")
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e.set_index(["variavel", "regiao", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("fase5")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref", fim=2050)


def test_ano_base_nao_constroi_e_reproduz_a_fase4(raiz, ref):
    fase4 = _rodar(raiz, "f4", config="fase4", fim=2025)
    assert ref[NOVA, "BR", :, 2025].abs().max() == 0
    for v in ("eletricidade_geracao", "eletricidade_tarifa"):
        a, b = ref[v, "BR", :, 2025], fase4[v, "BR", :, 2025]
        assert (a - b).abs().max() < 1e-3 * b.abs().max(), v


def test_atende_a_carga_e_a_ponta_ate_2050(ref):
    assert ref["eletricidade_geracao", "BR", "deficit", :].max() < 1
    falta = ref["eletricidade_potencia", "BR", "falta", :]
    assert falta[falta.index >= 2028].max() < 1  # antes de 2028 só o retrofit pode entrar
    for ano in (2030, 2035, 2050):
        firme = sum(ref[NOVA, "BR", f, ano] * c["credito_ponta"] for f, c in CAL["fontes"].items())
        assert firme >= ref["eletricidade_potencia", "BR", "requisito", ano] - 1


def test_capacidade_nova_nao_diminui_e_respeita_ritmo_e_potencial(ref):
    ic = ref["eletricidade_indice_carga", "BR", "total", :]
    for f, c in CAL["fontes"].items():
        n = ref[NOVA, "BR", f, :]
        passo = n.diff().dropna()
        assert passo.min() > -1e-3, f
        # a carga da iteração anterior entra no limite; folga de 0,1%
        assert (passo <= c["ritmo_anual"] * ic[passo.index].clip(lower=1) * 1.001 + 1).all(), f
        assert n[n.index < c["primeiro_ano"]].max() < 1e-3, f
        assert n.max() <= c.get("potencial", float("inf")) + 1, f
    for ano, mw in CAL["disponivel"]["gas_retrofit"].items():
        assert ref[NOVA, "BR", "gas_retrofit", int(ano)] <= mw + 1


def test_despacho_usa_a_capacidade_nova(ref):
    """A geração eólica cresce pela energia da capacidade nova, menos o corte."""
    cresce = (
        ref["eletricidade_geracao", "BR", "eolica", 2050]
        - ref["eletricidade_geracao", "BR", "eolica", 2027]
    )
    nova = ref[NOVA, "BR", "eolica", 2050]
    assert 0.25 * nova < cresce < 0.55 * nova


def test_solar_mais_barata_entra_mais(raiz, ref):
    arq = raiz / "dados/parametros/calibracao_expansao.yaml"
    original = arq.read_text("utf-8")
    d = yaml.safe_load(original)
    d["fontes"]["solar"]["anuidade"] *= 0.7
    try:
        arq.write_text(yaml.safe_dump(d), encoding="utf-8")
        e = _rodar(raiz, "solar", fim=2050)
    finally:
        arq.write_text(original, encoding="utf-8")
    # com o PIB da tendência, a expansão de energia só começa depois de 2035
    assert e[NOVA, "BR", "solar", 2050] > 1000 + 2 * ref[NOVA, "BR", "solar", 2050]
    assert e[NOVA, "BR", "eolica", 2050] < ref[NOVA, "BR", "eolica", 2050]


def test_mais_carga_pede_mais_capacidade(raiz, ref):
    e = _rodar(raiz, "pib", pib_delta=1.0)
    assert e[NOVA, "BR", :, 2035].sum() > ref[NOVA, "BR", :, 2035].sum()


def test_chuva_da_rodada_nao_muda_o_plano(raiz):
    """A seca chega ao despacho; o planejamento continua com a afluência padrão."""
    seca, normal = (_rodar(raiz, f"h{h}", fim=2026, hidrologia=h) for h in ("0.7", "recente"))
    hidro = ("eletricidade_geracao", "BR", "hidro", 2026)
    assert seca[hidro] < normal[hidro]
    # o plano só sente a seca pela carga, que responde à tarifa
    ponta = ("eletricidade_potencia", "BR", "ponta", 2026)
    assert 0.98 * normal[ponta] < seca[ponta] < normal[ponta]


def test_angra_3_entra_uma_vez():
    """O índice da nuclear em 2033 soma Angra 3 (1,4 GW) uma vez à capacidade existente."""
    e = pd.read_parquet(RAIZ / "dados/espelhos/premissas_eletricidade.parquet")
    n = e[(e.variavel == "eletricidade_indice_capacidade") & (e.setor == "nuclear")]
    n = n.set_index("ano").valor
    assert n[2032] == pytest.approx(1, abs=0.02)
    assert n[2035] == pytest.approx(1.706, abs=0.01)
