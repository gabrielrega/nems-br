"""WEPS, etapa W1: critério de convergência (GPA), módulo dos edifícios e ponto fixo do IEO2023.

Os dois primeiros grupos usam dados sintéticos. O ponto fixo precisa do pacote público do
WEPS (scripts/weps_baixar.py e scripts/weps_importar.py) e é pulado sem ele.
"""

import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada
from weps import REGIOES
from weps.convergencia import anos_de_checagem, convergiu, gpa_regional, notas

RAIZ = Path(__file__).resolve().parents[1]
BUILD = RAIZ / "build/weps"


# --- GPA (Convergence Module) -------------------------------------------------------------


def _serie(valores):
    idx = pd.MultiIndex.from_tuples(
        [("BRZ", "el_rs", 2022 + i) for i in range(len(valores))], names=["regiao", "setor", "ano"]
    )
    return pd.Series(valores, index=idx, dtype=float)


def test_nota_segue_a_documentacao():
    """weps2020_convergence.pdf: 2% ou menos dá 4; 4% dá 3; 10% ou mais dá 0."""
    anterior = _serie([100, 100, 100, 100])
    atual = _serie([102, 104, 110, 150])
    t = notas(atual, anterior, _serie([0.02] * 4))
    assert list(t["nota"].round(6)) == [4.0, 3.0, 0.0, 0.0]


def test_piso_de_quantidade_ignora_valores_pequenos():
    t = notas(_serie([0.5, 1.9]), _serie([1.5, 0.1]), _serie([0.02, 0.02]), piso=2.0)
    assert list(t["nota"]) == [4.0, 4.0]


def test_media_regional_ignora_tolerancia_1_e_series_com_salto():
    idx = pd.MultiIndex.from_tuples(
        [
            ("BRZ", "el_rs", 2022),
            ("BRZ", "bm_rs", 2022),  # tolerância 1: fora
            ("BRZ", "ng_rs", 2022),  # variação de 150%: fora
        ],
        names=["regiao", "setor", "ano"],
    )
    tab = pd.DataFrame(
        {"variacao": [0.03, 0.5, 1.5], "tolerancia": [0.02, 1.0, 0.02], "nota": [3.5, 4, 0]},
        index=idx,
    )
    gpa = gpa_regional(tab)
    assert gpa.loc["BRZ", 2022] == pytest.approx(3.5)
    assert not convergiu(gpa, [2022])


def test_anos_de_checagem_de_3_em_3():
    assert anos_de_checagem(2021, 2050) == list(range(2021, 2050, 3))


# --- módulo dos edifícios com dados sintéticos ---------------------------------------------


def test_edificios_segue_a_equacao_dinamica(tmp_path):
    """EDF-1 a EDF-5 com coeficientes conhecidos, numa rodada de 2022 a 2024."""
    for pasta in ["config", "contratos"]:
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    anos = [2021, 2022, 2023, 2024]
    linhas = []
    for r in REGIOES:
        for i, a in enumerate(anos):
            linhas += [
                ("weps_renda_disponivel_ppp", r, "total", a, 100.0 * 1.05**i),
                ("weps_populacao", r, "total", a, 10.0),
                ("weps_preco", r, "el_rs", a, 20.0 * 1.10**i),
            ]
    bar = pd.DataFrame(linhas, columns=["variavel", "regiao", "setor", "ano", "valor"])
    (tmp_path / "build/weps").mkdir(parents=True)
    bar.to_parquet(tmp_path / "build/weps/barramento_ieo2023_r.parquet", index=False)
    coef = {
        "elasticidade_atividade": 0.6,
        "defasagem_atividade": 0.2,
        "elasticidade_preco": -0.3,
        "defasagem_preco": 0.0,
        "tendencia": -0.01,
        "multiplicador": [1.0, 0.98] + [1.0] * 27,
    }
    params = {
        "ultimo_ano_historico": 2021,
        "ultimo_ano": 2050,
        "setores": {
            "rs": {
                "consumo_ano_base": {
                    "el": {r: 50.0 for r in REGIOES},
                    "bm": {r: 8.0 for r in REGIOES},
                },
                "preco_ano_base": {"el": {r: 20.0 for r in REGIOES}},
                "atividade_ano_base": {r: 10.0 for r in REGIOES},
                "coeficientes": {"el": {r: coef for r in REGIOES}},
            }
        },
    }
    (tmp_path / "build/weps/parametros_edificios.yaml").write_text(yaml.safe_dump(params))
    cfg = {
        "nome": "teste",
        "anos": {"inicio": 2022, "fim": 2024},
        "entradas": {},
        "modulos": [
            {"contrato": "contratos/weps/glam.yaml"},
            {"contrato": "contratos/weps/precos.yaml"},
            {"contrato": "contratos/weps/residencial.yaml"},
        ],
    }
    # o espelho do GLAM grava quatro variáveis; o teste só tem duas
    glam = yaml.safe_load((tmp_path / "contratos/weps/glam.yaml").read_text())
    glam["grava"] = ["weps_populacao", "weps_renda_disponivel_ppp"]
    (tmp_path / "contratos/weps/glam.yaml").write_text(yaml.safe_dump(glam))
    (tmp_path / "config/rodadas/teste.yaml").write_text(yaml.safe_dump(cfg))
    pasta = Rodada("config/rodadas/teste.yaml", tmp_path).executar(tmp_path / "saida")
    e = pd.read_parquet(pasta / "estado.parquet")

    def q(setor, ano):
        x = e[(e.variavel == "weps_consumo") & (e.regiao == "BRZ") & (e.setor == setor)]
        return float(x[x.ano == ano]["valor"].iloc[0])

    # recursão à mão, 2022 a 2024
    ia = 1.0
    for i in (1, 2, 3):
        ia = math.exp(0.6 * math.log(1.05**i) + 0.2 * math.log(ia))
    ip = 1.10 ** (3 * -0.3)
    z = 0.99**29
    ie = 1 + 3 / 29 * (z - 1)
    assert q("el_rs", 2024) == pytest.approx(50.0 * ia * ip * ie * 1.0, rel=1e-9)
    # multiplicador de 2023
    ia2 = 1.0
    for i in (1, 2):
        ia2 = math.exp(0.6 * math.log(1.05**i) + 0.2 * math.log(ia2))
    ie2 = 1 + 2 / 29 * (z - 1)
    assert q("el_rs", 2023) == pytest.approx(50.0 * ia2 * 1.10 ** (2 * -0.3) * ie2 * 0.98, rel=1e-9)
    assert q("bm_rs", 2024) == pytest.approx(8.0 * 0.995**3, rel=1e-9)


# --- ponto fixo do IEO2023 ----------------------------------------------------------------

# Onde o restart final não é ponto fixo dos módulos de demanda (os preços mudaram depois deles
# na última iteração): docs/comparacao/weps_ponto_fixo.md
EXCECOES = {("el_rs", "AFR"), ("el_cm", "AFR"), ("ng_cm", "IND")}


@pytest.mark.skipif(
    not (BUILD / "parametros_edificios.yaml").exists()
    or not (BUILD / "barramento_ieo2023_r.parquet").exists(),
    reason="pacote do WEPS não importado (scripts/weps_baixar.py e scripts/weps_importar.py)",
)
def test_portao_ponto_fixo_do_ieo2023(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location("pf", RAIZ / "scripts/weps_ponto_fixo.py")
    pf = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pf)
    pasta = Rodada("config/rodadas/weps_w1.yaml", RAIZ).executar(tmp_path / "w1")
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    r = pf.resumo(pf.comparar(pd.read_parquet(pasta / "estado.parquet")))
    assert r["celulas"] == 15 * 20 * 29  # 15 regiões, 20 combustíveis e setores, 2022–2050
    assert r["convergiu"]  # critério do WEPS
    assert r["dentro"] / r["celulas"] >= 0.97
    for setor, regiao in r["fora"].index:
        assert setor == "rs_cm" or (setor, regiao) in EXCECOES, (setor, regiao)
