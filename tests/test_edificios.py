"""Fase 5: eletricidade dos edifícios movida por estoques (DEM-11 e DEM-12)."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.demanda import edificios as ed
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
ANOS = [2025, 2026, 2027, 2028]


def _rodar(destino, pib_delta):
    entradas = {"cenario_brent": "referencia", "pib_delta": pib_delta, "hidrologia": "recente"}
    r = Rodada("config/rodadas/fase4.yaml", RAIZ, entradas)
    r.anos = ANOS
    x = pd.read_parquet(r.executar(destino) / "estado.parquet")
    return x[x.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"]


@pytest.fixture(scope="module")
def rodadas(tmp_path_factory):
    return {d: _rodar(tmp_path_factory.mktemp(f"ed{d}"), d) for d in (0, 1)}


def test_sucateamento_tira_metade_na_vida_mediana():
    assert ed.sobrevivencia(0) == 1
    assert ed.sobrevivencia(ed.VIDA_MEDIANA) == pytest.approx(0.5)
    assert ed.estoque({2000: 10.0, 2015: 4.0, 2020: 99.0}, 2015) == pytest.approx(9.0)


def test_base_le_o_grafico_e_a_pmc_completos():
    area, vendas = ed.ler_area(RAIZ), ed.ler_vendas(RAIZ)
    assert list(area.index) == list(range(2006, 2024)) and area.is_monotonic_increasing
    assert list(vendas) == list(range(2000, 2026))
    assert vendas[2022] == pytest.approx(100, abs=0.05)


def test_area_constante_quando_a_obra_repoe_a_demolicao():
    assert ed.proxima_area(1000.0, 1.0, 1000 * ed.DEMOLICAO) == pytest.approx(1000)


def test_projecao_e_historico_dao_o_mesmo_estoque():
    """A projeção alimentada com vendas constantes repete a soma das vendas sobreviventes."""
    cal = CAL["edificios"]
    p = ed.Projecao(cal, 2025)
    assert p.rodar(2025, 1, 1, 1) == {"eletrodomesticos": 1.0, "area_comercial": 1.0}
    v = {int(a): x for a, x in cal["vendas"].items()}
    base = ed.estoque(v, 2025)
    for t in (2026, 2027):
        v[t] = v[2025]
        assert p.rodar(t, 1, 1, 1)["eletrodomesticos"] == pytest.approx(ed.estoque(v, t) / base)
    # repetir o ano, como faz a iteração até a convergência, não acumula
    assert p.rodar(2027, 1, 1, 1) == p.rodar(2027, 1, 1, 1)


def test_estoque_entra_na_demanda_e_a_referencia_nao_muda(rodadas):
    ref = rodadas[0]
    for setor, ativ in (("residencial", "pib_per_capita"), ("comercial", "servicos")):
        c = CAL["setores"][setor]["grupos"]["eletricidade"]
        for t in ANOS:
            esc = ref["atividade_indice", "domicilios", t] if setor == "residencial" else 1.0
            d = (
                c["base"]
                * esc
                * ref["atividade_indice", ativ, t] ** c["elasticidade"]
                * ref["atividade_indice", c["estoque"]["indice"], t] ** c["estoque"]["elasticidade"]
                * math.exp(c["tendencia"][t - 2025])
            )
            assert ref[f"demanda_{setor}", "eletricidade", t] == pytest.approx(d, rel=1e-4)


def test_renda_maior_compra_mais_e_o_efeito_cresce_com_o_estoque(rodadas):
    ref, alto = rodadas[0], rodadas[1]
    c = CAL["setores"]["residencial"]["grupos"]["eletricidade"]

    def desvio(variavel, setor, t):
        return math.log(alto[variavel, setor, t] / ref[variavel, setor, t])

    estoque = [desvio("atividade_indice", "eletrodomesticos", t) for t in ANOS]
    assert estoque[0] == 0 and all(np.diff(estoque) > 0)
    area = [desvio("atividade_indice", "area_comercial", t) for t in ANOS]
    assert all(np.diff(area) > 0)
    # a eletricidade sobe mais do que só pela renda
    renda = c["elasticidade"] * desvio("atividade_indice", "pib_per_capita", 2028)
    assert desvio("demanda_residencial", "eletricidade", 2028) > renda


def test_estoques_erram_menos_que_a_atividade_e_a_area_mais_que_uma_reta():
    import avaliar_edificios as av

    d, eps = av.dados(), av.elasticidades()
    m = {s: av.avaliar(d, s, eps[s])["mape"] for s in av.ADOTADOS}
    for s in av.ADOTADOS:
        for versao in ("com estoque, amostra toda", "com estoque, só o passado"):
            assert m[s][versao] < min(m[s]["só atividade (antes)"], m[s]["passeio aleatório"])
            assert m[s][versao] < m[s]["AR(1)"]
    c = m["comercial"]
    assert c["com estoque, só o passado"] < c["com tendência, só o passado"]


def test_coeficientes_da_calibracao_sao_os_estimados():
    import avaliar_edificios as av

    d, eps = av.dados(), av.elasticidades()
    for s in av.ADOTADOS:
        ativ, indice, ini = av.CASOS[s]
        e = ed.estimar(d[s] - eps[s] * d[ativ], d[indice], ini, av.FIM)
        usado = CAL["setores"][s]["grupos"]["eletricidade"]["estoque"]
        assert usado == {"indice": indice, "elasticidade": round(e["coef"], 3)}


def test_calor_e_solar_na_calibracao():
    c = yaml.safe_load((RAIZ / "dados/parametros/calibracao_casas.yaml").read_text("utf-8"))
    assert 0.03 < c["calor"]["sensibilidade_2015"] < 0.06
    assert c["calor"]["ganho_por_decada"] > 0
    # sem dado do ano, vale o clima médio
    sem_dado = {**c["calor"], "graus": {}}
    assert ed.carga_do_calor(c["calor"], 2040) == ed.carga_do_calor(sem_dado, 2040)
    assert ed.efeito_do_calor(c["calor"], 2025, 2025) == 1
    # 8,5 TWh em 2025: a diferença entre o BEN e a EPE
    mw = c["solar"]["mw"]
    assert ed.solar_propria(c["solar"], mw[2024], mw[2025]) * 0.01163 == pytest.approx(
        8.5, rel=0.05
    )
    for arq in ("calibracao_demandas_fase5", "retro/calibracao_demandas_2010_nenhuma"):
        d = yaml.safe_load((RAIZ / f"dados/parametros/{arq}.yaml").read_text("utf-8"))
        g = d["setores"]["residencial"]["grupos"]["eletricidade"]
        assert g["calor"] == c["calor"] and g["solar"] == c["solar"]


@pytest.fixture(scope="module")
def fase5(tmp_path_factory):
    r = Rodada("config/rodadas/fase5.yaml", RAIZ, {})
    r.anos = [2026, 2027]
    x = pd.read_parquet(r.executar(tmp_path_factory.mktemp("casas")) / "estado.parquet")
    return x[x.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"]


def _medido(e, ano, com_calor=True):
    d = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_demandas_fase5.yaml").read_text("utf-8")
    )
    c = d["setores"]["residencial"]["grupos"]["eletricidade"]
    mw = c["solar"]["mw"]
    x = c["base"] - ed.solar_propria(c["solar"], mw[2024], mw[2025])
    x *= e["atividade_indice", "domicilios", ano]
    x *= e["atividade_indice", "pib_per_capita", ano] ** c["elasticidade"]
    x *= e["atividade_indice", "eletrodomesticos", ano] ** c["estoque"]["elasticidade"]
    if com_calor:
        x *= ed.efeito_do_calor(c["calor"], ano, 2025)
    return c, x


def test_calor_entra_na_demanda_das_casas(fase5):
    c, com = _medido(fase5, 2027)
    _, sem = _medido(fase5, 2027, com_calor=False)
    solar = ed.solar_propria(
        c["solar"], *(fase5["geracao_distribuida", "capacidade", a] for a in (2026, 2027))
    )
    d = fase5["demanda_residencial", "eletricidade", 2027]
    assert d == pytest.approx(com + solar, rel=2e-3)
    assert abs(d - sem - solar) > 2 * abs(d - com - solar)


def test_solar_se_soma_ao_consumo_medido(fase5):
    c, medido = _medido(fase5, 2026)
    solar = ed.solar_propria(
        c["solar"], c["solar"]["mw"][2025], fase5["geracao_distribuida", "capacidade", 2026]
    )
    assert solar > 0.04 * medido
    assert fase5["demanda_residencial", "eletricidade", 2026] == pytest.approx(
        medido + solar, rel=2e-3
    )
