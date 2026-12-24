"""Fase 5: expansão da capacidade elétrica decidida pelo modelo (ECP-BR)."""

import shutil
import sys
from itertools import pairwise
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.emm.despacho import SUBSISTEMAS
from nemsbr.emm.expansao import faixas_bateria
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import contratadas  # noqa: E402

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
    # em cada mês, o que há de contratado mais a capacidade nova cobre a carga da hora crítica
    for ano in (2030, 2035, 2050):
        ic = ref["eletricidade_indice_carga", "BR", "total", ano]
        for i in range(12):
            mes = f"mes_{i + 1:02d}"
            firme = ref["eletricidade_firme_contratada", "BR", mes, ano]
            for s, reg in SUBSISTEMAS.items():
                for f, perfil in CAL["perfil"][s].items():
                    c = CAL["fontes"][f].get("credito_ponta", perfil)
                    firme += ref[NOVA, reg, f, ano] * (c[i] if isinstance(c, list) else c)
            carga = ref["eletricidade_ponta_por_carga", "BR", mes, ano] * ic
            assert firme >= carga * 0.999, (ano, mes)  # 0,1%: a tolerância da rodada


def test_hidreletrica_pior_pede_mais_potencia(raiz, ref):
    e = _rodar(raiz, "crise", cenario_hidraulica="crise")
    req = ("eletricidade_potencia", "BR", "requisito", 2035)
    assert e[req] > ref[req] + 5000
    firmes = ("gas", "gas_retrofit", "bateria")
    potencia = [e[NOVA, "BR", f, 2035] - ref[NOVA, "BR", f, 2035] for f in firmes]
    assert sum(potencia) > 2500  # eólica e biomassa cobrem o resto


def test_potencia_medida_na_hora_critica():
    """Confere a base da ponta com os dados por hora do ONS e o cálculo do requisito."""
    p = pd.read_parquet(RAIZ / "dados/base/ons/ponta_mensal.parquet")
    p = p.set_index(["ano", "mes", "variavel"]).valor.unstack()
    # a ponta da carga líquida saiu da tarde para a noite
    assert p.hora[2016, 2] <= 16 and p.hora[2025, 2] >= 18
    # nas horas críticas, hidrelétrica, térmica, eólica e solar somam a carga, a menos da troca
    # com os vizinhos e do erro de medição
    j = p.loc[2021:]
    assert ((j.hidro + j.termica) / j.liquida).between(0.9, 1.06).all()
    pico = (
        1.05
        * j.carga.loc[2023:]
        .unstack("mes")
        .div(j.carga_media.loc[2023:].groupby("ano").mean(), axis=0)
        .mean()
        * p.carga_media[2025].mean()
    )
    e = pd.read_parquet(RAIZ / "dados/espelhos/potencia_hidro_seca.parquet")
    e = e[(e.variavel == "eletricidade_ponta_por_carga") & (e.ano == 2030)].set_index("setor").valor
    assert e["mes_02"] == pytest.approx(pico[2], rel=1e-6)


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
    # o bagaço para de crescer quando a cana não sustenta mais (RFM-4)
    bio, pot = ref[NOVA, "BR", "biomassa", :], ref["bagaco", "BR", "bagaco_potencial", :]
    cresceu = bio.diff() > 1
    assert (bio[cresceu] <= pot[bio.index][cresceu] * 1.001 + 1).all()
    for ano, mw in CAL["disponivel"]["gas_retrofit"].items():
        assert ref[NOVA, "BR", "gas_retrofit", int(ano)] <= mw + 1


def test_bateria_vale_menos_quando_ha_muitas():
    d = CAL["fontes"]["bateria"]["degraus_credito"]
    for a, b in pairwise(d):
        assert all(y <= x for x, y in zip(a["credito"], b["credito"], strict=True))
    # as contratadas ocupam as primeiras faixas, e além da última não há crédito
    f = faixas_bateria(d, 100e3, 6e3)
    assert f[0] == (pytest.approx(d[1]["ate"] * 100e3 - 6e3), d[1]["credito"])
    assert f[-1] == (None, [0.0] * 12)


def test_custos_de_potencia_sao_os_dos_leiloes():
    c = CAL["fontes"]
    # R$ de 2026 por kW firme: perto de 2.570 no gás novo, 2.220 no existente e 870 na bateria
    firme = {
        f: c[f]["anuidade"] / c[f]["credito_ponta"] for f in ("gas", "gas_retrofit", "bateria")
    }
    assert 2350 < firme["gas"] < 2574
    assert 2000 < firme["gas_retrofit"] < 2220
    assert 780 < firme["bateria"] < 870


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


def test_contratos_de_reserva_conferem_com_os_leiloes():
    r = pd.read_csv(RAIZ / "dados/base/aneel/reserva_capacidade.csv")
    total = r.groupby("leilao").mw_contratado.sum()
    assert total["02/2026"] == pytest.approx(18977.158, abs=0.01)  # EPE e CCEE
    assert total["03/2026"] == pytest.approx(501.321, abs=0.5)
    assert total["05/2026"] + total["06/2026"] == pytest.approx(2996.818, abs=0.01)
    gas = r[(r.leilao == "02/2026") & (r.inicio == "2028-10-01")]
    assert len(gas) == 51 and gas.mw_contratado.sum() == pytest.approx(7394.559, abs=0.01)


def test_contratada_sem_o_pde(ref):
    """Só as térmicas da lei que têm contrato são inflexíveis, Angra 3 fica de fora, e o que perde
    contrato passa para a lista da ECP, sem sumir nem contar duas vezes."""
    v = ref["eletricidade_gas_inflexivel", "BR", "total", :]
    assert v[2030] == pytest.approx(753.763) and v[2045] == 0
    assert (ref["eletricidade_indice_capacidade", "BR", "nuclear", :] == 1).all()
    u, r = contratadas.ler(RAIZ)
    t = contratadas.termicas(u, r, {"gas": 1.0, "carvao": 1.0, "oleo": 1.0})
    soma = t.gas + t.gas_livre
    assert soma.loc[2032:].max() - soma.loc[2032:].min() < 1
    assert ref["eletricidade_receita_reserva", "BR", "total", 2025] == 0
    assert 30e3 < ref["eletricidade_receita_reserva", "BR", "total", 2032] < 55e3


def test_angra_3_entra_uma_vez():
    """O índice da nuclear em 2033 soma Angra 3 (1,4 GW) uma vez à capacidade existente."""
    e = pd.read_parquet(RAIZ / "dados/espelhos/premissas_eletricidade.parquet")
    n = e[(e.variavel == "eletricidade_indice_capacidade") & (e.setor == "nuclear")]
    n = n.set_index("ano").valor
    assert n[2032] == pytest.approx(1, abs=0.02)
    assert n[2035] == pytest.approx(1.706, abs=0.01)
