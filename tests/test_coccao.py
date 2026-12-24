"""Fase 5: GLP e lenha das casas seguem a população, e a lenha cai com a renda (DEM-3, nota k)."""

import math
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
CASAS = CAL["setores"]["residencial"]["grupos"]
ANOS = [2025, 2026, 2027, 2028]


def _rodar(destino, pib_delta):
    entradas = {"cenario_brent": "referencia", "pib_delta": pib_delta, "hidrologia": "recente"}
    r = Rodada("config/rodadas/fase4.yaml", RAIZ, entradas)
    r.anos = ANOS
    x = pd.read_parquet(r.executar(destino) / "estado.parquet")
    return x[x.regiao == "BR"].set_index(["variavel", "setor", "ano"])["valor"]


@pytest.fixture(scope="module")
def rodadas(tmp_path_factory):
    return {d: _rodar(tmp_path_factory.mktemp(f"coc{d}"), d) for d in (0, 1)}


def test_escala_da_coccao_e_a_populacao(rodadas):
    ref = rodadas[0]
    assert {g for g, c in CASAS.items() if c.get("escala") == "populacao"} == {"glp", "lenha"}
    pop, dom = (ref["atividade_indice", k, 2028] for k in ("populacao", "domicilios"))
    assert 1 < pop < dom  # as famílias encolhem
    tau = CASAS["glp"]["tendencia"][3]
    glp = CASAS["glp"]["base"] * pop * math.exp(tau)
    assert ref["demanda_residencial", "glp", 2028] == pytest.approx(glp, rel=1e-4)
    # os outros grupos continuam por domicílio
    gas = CASAS["gas_natural"]["base"] * dom * math.exp(CASAS["gas_natural"]["tendencia"][3])
    assert ref["demanda_residencial", "gas_natural", 2028] == pytest.approx(gas, rel=1e-4)


def test_renda_maior_reduz_a_lenha_com_a_elasticidade(rodadas):
    ref, alto = rodadas[0], rodadas[1]

    def desvio(variavel, setor):
        return math.log(alto[variavel, setor, 2028] / ref[variavel, setor, 2028])

    eps = CASAS["lenha"]["elasticidade"]
    assert eps < -1
    # o preço do GLP quase não muda com o PIB; daí a folga pequena
    esperado = eps * desvio("atividade_indice", "pib_per_capita")
    assert desvio("demanda_residencial", "lenha") == pytest.approx(esperado, abs=2e-3)
    assert desvio("demanda_residencial", "glp") == pytest.approx(0, abs=2e-3)


def test_elasticidade_da_lenha_e_a_estimada():
    import avaliar_coccao as av

    e = av.elasticidade_lenha(av.dados(), "pib_per_capita")
    assert CASAS["lenha"]["elasticidade"] == round(e, 3)


def test_versoes_adotadas_erram_menos_que_as_antigas_e_os_benchmarks():
    import avaliar_coccao as av

    t = {g: x["mape"] for g, x in av.avaliar(av.dados()).items()}
    glp, lenha = t["glp"], t["lenha"]
    assert glp["por habitante (adotada)"] == glp.min()
    rec = lenha["por habitante e renda, só o passado"]
    for outra in (
        "por domicílio (antes)",
        "por habitante",
        "passeio aleatório",
        "AR(1)",
        "por habitante e tendência, só o passado",
    ):
        assert rec < lenha[outra], outra
    assert t["gas_natural"]["por domicílio (mantida)"] < t["gas_natural"]["por habitante"]
