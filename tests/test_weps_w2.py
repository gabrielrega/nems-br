"""WEPS, etapa W2: o WHAM. A curva de oferta e a leitura das tabelas usam dados sintéticos; o resto
precisa do pacote público do WEPS e é pulado sem ele."""

import shutil
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada
from weps import wham, wham_dados, wham_entradas, wham_tetos

RAIZ = Path(__file__).resolve().parents[1]
IMPORTADO = (RAIZ / "build/weps/barramento_wham_r.parquet").exists()
precisa = pytest.mark.skipif(not IMPORTADO, reason="pacote do WEPS não importado")


def test_teto_ao_preco_interpola_a_curva():
    curva = [(0.0, 10.0), (2.0, 30.0), (3.0, 80.0)]
    assert wham.teto_ao_preco(curva, 5.0) == 0.0
    assert wham.teto_ao_preco(curva, 20.0) == pytest.approx(1.0)
    assert wham.teto_ao_preco(curva, 55.0) == pytest.approx(2.5)
    assert wham.teto_ao_preco(curva, 200.0) == 3.0


def test_ler_tabela_do_aimms(tmp_path):
    arq = tmp_path / "t.txt"
    arq.write_text(
        "! Note: exemplo\n! Unit: b/d\nComposite Table:\nr_s  c  valor\na  x  1.5e+03\nb  y  2\n;"
    )
    t = wham_dados.ler_tabela(arq)
    assert t.valor.astype(float).tolist() == [1500.0, 2.0]
    assert t.r_s.tolist() == ["a", "b"]


def test_tetos_de_gas_somam_o_total_do_gecf():
    p = yaml.safe_load((RAIZ / wham_tetos.ARQUIVO).read_text("utf-8"))
    nomes = {r for g in p["gas_regioes"].values() for r in g.get("regioes", [])}
    historia = pd.Series(range(1, len(nomes) + 1), sorted(nomes), dtype=float)
    t = wham_tetos.tetos_gas(p, historia)
    total = sum(g["total"] for g in p["gas_regioes"].values()) * wham_tetos.BCFD_POR_BCM
    assert sum(t.values()) == pytest.approx(total)
    assert t["sup_MID_OPEC"] == pytest.approx(70.1, abs=0.1)
    assert t["sup_MID_nOPEC"] > 0


@precisa
def test_tetos_cobrem_o_que_ja_se_produz(dados):
    """O defeito do pacote: o teto do gás da Opep do Oriente Médio era menor que a produção."""
    d, e = dados
    for r in ("sup_MID_OPEC", "sup_MID_nOPEC", "sup_BRZ", "sup_RUS", "sup_CHI"):
        assert d.max_gas[r] > float(e.gas_hist[r])


@pytest.fixture(scope="module")
def dados():
    d = wham_dados.carregar(RAIZ)
    e = wham_entradas.carregar(RAIZ, d, list(range(2021, 2051)))
    return wham_tetos.aplicar(RAIZ, d, e.gas_hist), e


@pytest.fixture(scope="module")
def ate_2028(dados):
    d, e = dados
    caro = replace(e, ate_steo=2022, brent=e.brent.where(e.brent.index <= 2022, 2 * e.brent))
    anos = list(range(2022, 2029))
    return d, e, wham.rodar(d, e, anos), caro, wham.rodar(d, caro, anos)


@precisa
def test_balancos_fecham(ate_2028):
    d, e, res, _, _ = ate_2028
    for ano, r in res.items():
        dem = wham.demanda_do_ano(e, ano)
        assert not [k for k, v in r.folgas.items() if k.startswith("falta") and v > 1e-4]
        for c in ("gasoline", "distillate", "natgas"):
            chega = sum(x for k, x in r.fluxo.items() if k[1] in d.demanda and k[2] == c)
            assert chega == pytest.approx(sum(v for (_, p), v in dem.items() if p == c), rel=1e-5)
        entra = sum(x for k, x in r.fluxo.items() if k[1] in d.refino and k[2] in wham.PETROLEO)
        assert entra == pytest.approx(sum(r.memoria.petroleo.values()), rel=1e-6)
        assert max(r.memoria.utilizacao.values()) <= 0.93 + 1e-6


@precisa
def test_mundo_fica_perto_da_eia(ate_2028):
    """A produção do mundo não é imposta de 2025 em diante: sai da demanda e do refino."""
    _, e, res, _, _ = ate_2028
    eia = e.petroleo.sum()
    for ano in range(2025, 2029):
        assert sum(res[ano].memoria.petroleo.values()) == pytest.approx(eia[ano], rel=0.03)


@precisa
def test_brent_alto_encarece_os_derivados_e_nao_o_gas(ate_2028):
    d, e, res, caro, res_caro = ate_2028
    a = wham.precos_atacado(d, e, res[2028])
    b = wham.precos_atacado(d, caro, res_caro[2028])
    for r in d.demanda:
        assert b[r, "gasoline"] > a[r, "gasoline"] + 30
    assert wham.preco_oferta(d, caro, 2028, "sup_RUS", "natgas") == wham.preco_oferta(
        d, e, 2028, "sup_RUS", "natgas"
    )


@precisa
def test_rodada_no_nucleo_da_o_mesmo_resultado(ate_2028, tmp_path):
    """O módulo, com as demandas do barramento, devolve o que a rotina direta devolve."""
    _, _, res, _, _ = ate_2028
    for pasta in ("config", "contratos"):
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    for pasta in ("build", "dados"):
        (tmp_path / pasta).symlink_to(RAIZ / pasta)
    cfg = yaml.safe_load((tmp_path / "config/rodadas/weps_w2.yaml").read_text("utf-8"))
    cfg["anos"]["fim"] = 2025
    (tmp_path / "config/rodadas/t.yaml").write_text(yaml.safe_dump(cfg))
    pasta = Rodada("config/rodadas/t.yaml", tmp_path).executar(tmp_path / "saida")
    e = pd.read_parquet(pasta / "estado.parquet")
    x = e[(e.variavel == "weps_petroleo_producao") & (e.setor == "total") & (e.ano == 2025)]
    direto = res[2025].memoria.petroleo
    for r, v in zip(x.regiao, x.valor, strict=True):
        assert v == pytest.approx(direto["sup_" + r], abs=1e-3)


@precisa
def test_brasil_do_nems_br_entra_no_wham(tmp_path):
    """A rodada ligada entrega no WHAM a mesma produção do HSM-BR, com o Brent na moeda dele."""
    for pasta in ("config", "contratos"):
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    for pasta in ("build", "dados"):
        (tmp_path / pasta).symlink_to(RAIZ / pasta)
    cfg = yaml.safe_load((tmp_path / "config/rodadas/weps_w2_brasil.yaml").read_text("utf-8"))
    cfg["anos"]["fim"] = 2028
    (tmp_path / "config/rodadas/t.yaml").write_text(yaml.safe_dump(cfg))
    pasta = Rodada("config/rodadas/t.yaml", tmp_path).executar(tmp_path / "saida", trilha=False)
    e = pd.read_parquet(pasta / "estado.parquet")
    t = e[e.setor == "total"].set_index(["variavel", "regiao", "ano"]).valor
    for ano in range(2025, 2029):
        hsm = t["producao_petroleo", "BR", ano] / 1000
        assert t["weps_petroleo_producao", "BRZ", ano] == pytest.approx(hsm, abs=1e-4)
    assert t["brent", "MUNDO", 2028] / t["weps_brent", "MUNDO", 2028] == pytest.approx(
        1.358, abs=0.01
    )


def test_regiao_dada_nao_entra_na_divisao_do_gas():
    """WHM-17: com a produção do Brasil dada, o aumento do gás se divide entre as outras."""
    regioes = ["sup_USA", "sup_RUS", "sup_BRZ", "sup_OAS", "sup_CHI", "sup_EUR"]
    d = type("D", (), {"oferta": regioes})()
    mem = wham.Memoria(gas=dict.fromkeys(regioes, 10.0))
    teto = dict.fromkeys(regioes, 100.0)
    sem, _ = wham.alvos_gas(d, 2030, mem, 0.01, teto)
    com, _ = wham.alvos_gas(d, 2030, mem, 0.01, teto, frozenset(["sup_BRZ"]))
    assert com["sup_OAS"][1] > sem["sup_OAS"][1]
    assert com["sup_BRZ"] == (10.0, 10.0)


@precisa
def test_refino_do_brasil_separado_conserva_a_regiao():
    """WHM-22: a separação divide a refinaria única e não deixa rota barata entre as duas."""
    junto = wham_dados.carregar(RAIZ, refino_brasil="junto")
    d = wham_dados.carregar(RAIZ)
    assert "ref_BRZ" in d.refino and "ref_BRZ" not in junto.refino
    assert d.capacidade_refino["ref_BRZ"] == pytest.approx(2.177, abs=0.001)
    for t in ("capacidade_refino", "expansao"):
        novo, velho = getattr(d, t), getattr(junto, t)
        assert novo["ref_BRZ"] + novo["ref_CSA"] == pytest.approx(velho["ref_CSA"])
    for u in ("Coker", "FCC", "Hydro"):
        soma = d.capacidade_unidade["ref_BRZ", u, 2030] + d.capacidade_unidade["ref_CSA", u, 2030]
        assert soma == pytest.approx(junto.capacidade_unidade["ref_CSA", u, 2030])
    vizinhos = [
        k
        for k in d.arcos
        if {k[0][4:7], k[1][4:7]} == {"BRZ", "CSA"} and "ref_" in k[0] + k[1] and k[2] != "natgas"
    ]
    assert vizinhos
    assert min(d.arcos[k] for k in vizinhos) > 1.0
    assert d.arcos["ref_BRZ", "dem_BRZ", "gasoline", "domestic"] == pytest.approx(0.1)
    assert ("ref_CSA", "dem_BRZ", "gasoline", "domestic") not in d.arcos
    assert d.refino_para_ieo["BRZ", "ref_BRZ"] == 1.0
    assert ("BRZ", "ref_CSA") not in d.refino_para_ieo
