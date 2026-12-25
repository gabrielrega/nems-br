"""Fase 5: renováveis (RFM-BR), carros eletrificados (FRT-6 a FRT-8) e diesel (TDM-8, TDM-9)."""

import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.emm.expansao import custo_degraus
from nemsbr.rfm.renovaveis import difundir, fator_fio_b, mercado
from nemsbr.tdm.frota import caminho_plugin, vendas_otto
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
PAR = RAIZ / "dados/parametros"
REN = yaml.safe_load((PAR / "calibracao_renovaveis.yaml").read_text("utf-8"))
ECP = yaml.safe_load((PAR / "calibracao_expansao.yaml").read_text("utf-8"))
FRETE = yaml.safe_load((PAR / "calibracao_frete.yaml").read_text("utf-8"))
ELE = yaml.safe_load((PAR / "calibracao_eletrificados.yaml").read_text("utf-8"))
NOVA = "eletricidade_capacidade_nova"


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("rfm")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


def _rodar(raiz, saida, fim=2035, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
    r.anos = list(range(2025, fim + 1))
    pasta = r.executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref", fim=2050)


@pytest.fixture(scope="module")
def moderado(raiz):
    return _rodar(raiz, "mod", custo_renovaveis="moderado")


@pytest.fixture(scope="module")
def alto(raiz):
    return _rodar(raiz, "alto", fim=2050, cenario_pib="alto")


def test_mercado_e_difusao():
    assert mercado(100, 1.0, 2.0, 0.3) > mercado(100, 1.0, 4.0, 0.3)
    assert mercado(100, 1.2, 2.0, 0.3) == pytest.approx(1.2 * mercado(100, 1.0, 2.0, 0.3))
    assert difundir(50.0, 100.0, 0.05, 0.1) > 50.0
    assert difundir(50.0, 40.0, 0.05, 0.1) == 50.0  # o mercado encolhe e ninguém desinstala
    fio = REN["geracao_distribuida"]["fio_b"]
    assert fator_fio_b(fio, 2020, 0.2) == 1.0
    assert fator_fio_b(fio, 2040, 0.2) == pytest.approx(0.8)


def test_geracao_distribuida_parte_do_cadastro_da_aneel(raiz, ref):
    n = ref["geracao_distribuida", "capacidade", :]
    cad = pd.read_parquet(RAIZ / "dados/base/difusao/geracao_distribuida.parquet")
    obs = cad.groupby("ano").mw.sum().cumsum()
    for ano in (2025, 2026):
        assert n[ano] == pytest.approx(obs[ano], rel=1e-4)
    assert (n.diff().dropna() >= 0).all()
    assert (n <= ref["geracao_distribuida", "mercado", :] + 1).all()
    solar = REN["solar"]["centralizada_contratada"]
    media = {a: (n[a - 1] + n[a]) / 2 for a in (2035,)}
    base = solar[2025] + (obs[2024] + obs[2025]) / 2
    assert ref["eletricidade_indice_capacidade", "solar", 2035] == pytest.approx(
        (solar[2035] + media[2035]) / base, rel=1e-4
    )
    amplo = _rodar(raiz, "amplo", fim=2030, mercado_gd="amplo")
    assert amplo["geracao_distribuida", "capacidade", 2030] > 1.1 * n[2030]


def test_eletrificados_partem_do_observado_e_seguem_o_ritmo_dos_paises(raiz, ref):
    p = ref["vendas_eletrificados", "plugin", :]
    obs = ELE["caminho"]["plugin"]
    for ano in (2025, 2026):
        assert p[ano] == pytest.approx(obs[ano], rel=1e-3)
    c = ELE["caminho"]
    cam = caminho_plugin(obs[2026], 2026, 2050, c["a"]["referencia"], c["b"])
    assert p[2035] == pytest.approx(cam[2035], abs=0.05)
    assert 0.5 < p[2050] < 1
    lento = _rodar(raiz, "lento", fim=2030, eletrificados="lento")
    assert lento["vendas_eletrificados", "plugin", 2030] < 0.9 * p[2030]
    assert (
        lento["transporte_volume", "gasolina_c", 2030]
        > ref["transporte_volume", "gasolina_c", 2030]
    )


def test_eletricidade_dos_carros_parte_do_ben_e_entra_na_carga(ref):
    e = ref["eletricidade_veiculos", "total", :]
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ben = ben[(ben.fonte_id == "eletricidade") & (ben.ano == 2025)].set_index("conta_id").valor
    assert e[2025] == pytest.approx(ben["rodoviario"], rel=1e-3)
    d = ref["demanda_transportes_complemento", "eletricidade", :]
    assert d[2025] == pytest.approx(ben["transportes_total"], rel=1e-3)
    trens = d - e
    pib = ref["pib_indice", "total", 2035]
    assert trens[2035] / trens[2025] == pytest.approx(pib, rel=1e-3)


def test_eletrico_nao_conta_no_otto():
    v = pd.DataFrame(
        {
            "ano": [2020, 2030],
            "categoria": "automoveis",
            "combustivel": ["flex", "eletrificado"],
            "unidades": [10, 10],
        }
    )
    assert vendas_otto(v, {2025: 0.4}).unidades.tolist() == [10, 4]


def test_custo_menor_acelera_a_geracao_distribuida(ref, moderado):
    v = ("geracao_distribuida", "capacidade", 2035)
    assert moderado[v] > 1.05 * ref[v]
    t = ("geracao_distribuida_retorno", "total", 2035)
    assert moderado[t] < ref[t]
    assert (
        moderado["eletricidade_custo_expansao", "total", 2035]
        < ref["eletricidade_custo_expansao", "total", 2035]
    )


def test_degraus_do_recurso_em_custo_crescente():
    assert custo_degraus(150.0, [(100.0, 0.0), (100.0, 10.0), (None, 30.0)]) == 500.0
    assert custo_degraus(250.0, [(100.0, 0.0), (100.0, 10.0), (None, 30.0)]) == 2500.0
    for por_sub in REN["recurso"].values():
        for lista in por_sub.values():
            extras = [d["investimento_anual_extra"] + d["encargos_extra"] for d in lista]
            assert extras == sorted(extras) and extras[0] == 0
            assert lista[-1]["mw"] is None  # o último degrau é aberto: encarece, não proíbe


def test_anuidade_e_a_do_ano_de_cada_safra(alto):
    """Com o custo caindo, a anuidade média fica entre a do custo de 2050 e a dos degraus caros."""
    ref = alto  # com o PIB da tendência não entra solar centralizada
    c = ECP["fontes"]["solar"]
    media = (
        1e3
        * ref["eletricidade_anuidade_nova", "solar", 2050]
        / ref["eletricidade_capacidade_nova", "solar", 2050]
    )
    queda = 1 - REN["custo"]["conservador"]["solar"][2050]
    assert c["anuidade"] - queda * c["investimento_anual"] < media < c["anuidade"]
    gas = ref["eletricidade_anuidade_nova", "gas", 2050] / ref[NOVA, "gas", 2050]
    assert 1e3 * gas == pytest.approx(ECP["fontes"]["gas"]["anuidade"], rel=1e-3)


def test_diesel_segue_a_atividade_e_a_ferrovia(raiz, ref):
    x = sum(w * ref["atividade_indice", s, 2035] for s, w in FRETE["pesos"].items())
    vol = ref["transporte_volume", "diesel_b", :]
    assert vol[2035] / vol[2025] == pytest.approx(x, rel=1e-3)  # parcela das rodovias constante
    # a queda da parcela no PDE é só cenário
    pde = _rodar(raiz, "ferrovia", fim=2030, ferrovia="pde", ganho_caminhoes=0)
    rodovia, w = FRETE["parcela_rodoviaria"], FRETE["parcela_caminhoes"]
    fator = 1 - w + w * rodovia[2030] / rodovia[2025]
    assert pde["transporte_volume", "diesel_b", 2030] == pytest.approx(vol[2030] * fator, rel=2e-3)
    efic = _rodar(raiz, "caminhoes", fim=2030, ganho_caminhoes=2)
    assert efic["transporte_volume", "diesel_b", 2030] < 0.95 * vol[2030]


def test_diesel_responde_ao_desvio_do_preco(raiz, ref):
    """TDM-9: ajuste parcial ao desvio da referência; na referência, nada muda."""
    e = _rodar(raiz, "brent_alto", cenario_brent="alto")
    sem = _rodar(raiz, "brent_alto_sem", cenario_brent="alto", elasticidade_diesel=0)
    p, lam = FRETE["preco"], FRETE["preco"]["lambda"]
    vol, preco = "transporte_volume", "preco_consumidor"
    acumulado = 0.0
    for ano in range(2026, 2036):
        r = e[preco, "diesel_b", ano] / ref[preco, "diesel_b", ano]
        acumulado = lam * acumulado + (1 - lam) * p["elasticidade"] * math.log(r)
    queda = math.log(e[vol, "diesel_b", 2035] / sem[vol, "diesel_b", 2035])
    assert queda == pytest.approx(acumulado, rel=0.03)  # a média das regiões, no agregado
    assert queda < 0
    with pytest.raises(ValueError, match="elasticidade_diesel"):
        _rodar(raiz, "erro", fim=2026, elasticidade_diesel=0.5)


def test_bagaco_acompanha_a_cana(ref):
    """RFM-4: menos etanol de cana, menos exportação das usinas e menos potência nova possível."""
    b = REN["bagaco"]
    w = b["parcela_etanol"]
    for a in (2030, 2050):
        etanol = ref["etanol_producao", "cana", a] / b["etanol_cana_ano_base"]
        indice = w * etanol + (1 - w) * ref["atividade_indice", "ind_acucar", a]
        assert ref["bagaco", "bagaco_indice", a] == pytest.approx(indice, rel=2e-3)
        assert ref["bagaco", "bagaco_cana", a] == pytest.approx(673.2 * indice, rel=2e-3)
    pot = ref["bagaco", "bagaco_potencial", :]
    assert pot[2050] < pot[2035] < 1e4
    # a parte sem cana não gera: a geração a biomassa cai depois de 2040
    ger = ref["eletricidade_geracao", "biomassa", :]
    assert ger[2050] < ger[2040]
