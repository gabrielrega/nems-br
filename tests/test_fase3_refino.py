"""Fase 3, etapa 1: refino e abastecimento (LFMM-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nemsbr.lfmm.refino import resolver_refino
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_refino.yaml").read_text("utf-8"))
CAL_IEM = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]
TOL_AGREGADO, TOL_DETALHE = 0.01, 0.03


def _lp(demanda_diesel, preco_imp=100.0, preco_exp=90.0, limite=100.0):
    return resolver_refino(
        {"r": {"limite": limite, "phi": 1.0, "rend": {"diesel": 0.5, "nafta": 0.5}}},
        ["diesel", "nafta"],
        {"diesel": demanda_diesel, "nafta": 10.0},
        {},
        {"nafta": 0.0},
        {"diesel": preco_imp, "nafta": 80.0},
        {"diesel": preco_exp, "nafta": 70.0},
        p_nac=60.0,
        p_imp=65.0,
        s_max=0.8,
        petroleo_disponivel=1e6,
    )


def test_lp_importa_o_que_falta_e_valoriza_pela_importacao():
    r = _lp(demanda_diesel=80.0)
    assert r["carga"]["r"] == pytest.approx(100.0)
    assert r["importacao"]["diesel"] == pytest.approx(30.0)
    assert r["valor_marginal"]["diesel"] == pytest.approx(100.0)
    assert r["nacional"] == pytest.approx(80.0) and r["importado"] == pytest.approx(20.0)


def test_lp_exporta_o_excedente_e_valoriza_pela_exportacao():
    r = _lp(demanda_diesel=20.0)
    assert r["exportacao"]["diesel"] == pytest.approx(30.0)
    assert r["valor_marginal"]["diesel"] == pytest.approx(90.0)
    assert r["exportacao"]["nafta"] == pytest.approx(40.0)


def test_lp_nao_refina_com_margem_negativa():
    r = resolver_refino(
        {"r": {"limite": 100.0, "phi": 1.0, "rend": {"diesel": 1.0}}},
        ["diesel"],
        {"diesel": 50.0},
        {},
        {},
        {"diesel": 50.0},
        {"diesel": 40.0},
        p_nac=60.0,
        p_imp=65.0,
        s_max=1.0,
        petroleo_disponivel=1e6,
    )
    assert r["carga"]["r"] == pytest.approx(0.0)
    assert r["importacao"]["diesel"] == pytest.approx(50.0)


def _copiar(tmp_path: Path) -> Path:
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    return tmp_path


def _rodar(raiz: Path, anos, cenario: str, saida: str) -> pd.DataFrame:
    cfg = raiz / "config/rodadas/fase3.yaml"
    dados = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    dados["anos"] = {"inicio": anos[0], "fim": anos[1]}
    dados["entradas"]["cenario_brent"] = cenario
    cfg.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/fase3.yaml", raiz).executar(raiz / saida)
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    assert conv["convergiu"].all(), conv[~conv["convergiu"]]
    return pd.read_parquet(pasta / "estado.parquet")


@pytest.fixture(scope="module")
def rodada_ano_base(tmp_path_factory):
    raiz = _copiar(tmp_path_factory.mktemp("base3"))
    (raiz / "dados/entradas/brent").mkdir(parents=True)
    pd.DataFrame(
        {
            "variavel": ["brent"],
            "regiao": ["MUNDO"],
            "setor": ["total"],
            "ano": [ANO],
            "valor": [CAL_IEM["brent_ano_base"]],
        }
    ).to_parquet(raiz / "dados/entradas/brent/historico.parquet", index=False)
    return _rodar(raiz, (ANO, ANO), "historico", "saida")


def _v(e, variavel, setor="total", ano=ANO):
    x = e[(e.variavel == variavel) & (e.regiao == "BR") & (e.setor == setor) & (e.ano == ano)]
    assert len(x) == 1, (variavel, setor, ano)
    return float(x["valor"].iloc[0])


def test_portao_refino_producao_das_refinarias_contra_o_ben(rodada_ano_base):
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    ref = ben[(ben.ano == ANO) & (ben.conta == "REFINARIAS DE PETRÓLEO")].set_index("fonte")
    pares = {
        "GASOLINA": "gasolina_a",
        "ÓLEO DIESEL": "oleo_diesel",
        "ÓLEO COMBUSTÍVEL": "oleo_combustivel",
        "QUEROSENE": "querosene_de_aviacao",
        "NAFTA": "nafta",
        "GLP": "glp",
    }
    soma_m = soma_b = 0.0
    for fonte, produto in pares.items():
        m, b = _v(rodada_ano_base, "refino_producao_ben", produto), ref.loc[fonte, "valor"]
        assert m == pytest.approx(b, rel=TOL_DETALHE), fonte
        soma_m, soma_b = soma_m + m, soma_b + b
    assert soma_m == pytest.approx(soma_b, rel=TOL_AGREGADO)


def test_portao_refino_carga_e_comercio_contra_a_anp(rodada_ano_base):
    e = rodada_ano_base
    proc = pd.read_parquet(RAIZ / "dados/base/anp/refino_processamento_mensal.parquet")
    p25 = proc[proc.ano == ANO]
    petroleo = p25[p25.materia_prima != "outras_cargas"].m3.sum() / 1e3 * 6.289811 / 365
    modelo = _v(e, "refino_carga", "petroleo_nacional") + _v(
        e, "refino_carga", "petroleo_importado"
    )
    # a ANP inclui o petróleo das formuladoras, que o modelo trata como produção fixa
    assert modelo == pytest.approx(petroleo, rel=TOL_DETALHE)
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    anp = anp[anp.ano == ANO].set_index(["produto_id", "operacao"])["mil_bbl_dia"]
    for fluxo in [
        "oleo_diesel_importacao",
        "gasolina_a_importacao",
        "glp_importacao",
        "nafta_importacao",
        "petroleo_exportacao",
        "petroleo_importacao",
    ]:
        prod, op = fluxo.rsplit("_", 1)
        assert _v(e, "comercio_volume", fluxo) == pytest.approx(anp[(prod, op)], rel=TOL_DETALHE), (
            fluxo
        )


def test_portao_refino_saldo_externo_do_ano_base(rodada_ano_base):
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    anp = anp[anp.ano == ANO]
    saldo = (anp["valor_usd"] * anp["operacao"].map({"exportacao": 1, "importacao": -1})).sum()
    assert _v(rodada_ano_base, "comercio_valor", "saldo_total") == pytest.approx(
        saldo / 1e6, rel=TOL_AGREGADO
    )


def test_fase3_converge_e_a_capacidade_nova_entra(tmp_path):
    raiz = _copiar(tmp_path)
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=7)
    brent.salvar("referencia", brent.gerar(p), p, raiz)
    e = _rodar(raiz, (2026, 2032), "referencia", "s")
    assert _v(e, "refino_carga", "rnest", 2030) > 1.5 * _v(e, "refino_carga", "rnest", 2026)
    for ano in range(2026, 2033):
        assert (
            _v(e, "refino_producao", "oleo_diesel", ano)
            <= _v(e, "derivados_demanda", "oleo_diesel", ano) * 1.2
        )
