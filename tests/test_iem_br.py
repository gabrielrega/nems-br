"""IEM-BR (fase 1): equações e portão de ajuste ao ano base."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.iem.calibracao import coeficiente_tipo
from nemsbr.iem.modulo import ajuste_exportacao, preco_pesado_acido, preco_tipo_petroleo
from nemsbr.iem.saldo import valor_anual
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text(encoding="utf-8"))
TOL_AGREGADO = 0.01  # 1% para agregados do ano base (plano, seção Validação)
TOL_DETALHE = 0.03  # 3% para o detalhe


@pytest.mark.parametrize("k", [0.79, 0.918, 1.064])
def test_coeficiente_tipo_reproduz_a_razao(k):
    brent, r_hs = 70.0, 0.9024
    p = preco_tipo_petroleo(brent, preco_pesado_acido(brent, r_hs), coeficiente_tipo(k, r_hs))
    assert p == pytest.approx(k * brent)


def test_ajuste_de_exportacao_sem_desvio_nao_muda_o_preco():
    assert ajuste_exportacao(60.0, 105000, 0.0, 0.25, -0.25) == 60.0


def test_ajuste_de_exportacao_tem_o_sinal_do_iem():
    # Mais exportação → mais oferta mundial → preço menor (IEM-10).
    assert ajuste_exportacao(60.0, 105000, 500.0, 0.25, -0.25) < 60.0
    assert ajuste_exportacao(60.0, 105000, -500.0, 0.25, -0.25) > 60.0


def test_valor_anual_conta_dias():
    assert valor_anual(1.0, 100.0, 2025) == pytest.approx(36.5)
    assert valor_anual(1.0, 100.0, 2028) == pytest.approx(36.6)


@pytest.fixture
def rodada_ano_base(tmp_path):
    """Roda o MVP só no ano base, com o Brent histórico (EIA) como cenário."""
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    ano = CAL["ano_base"]
    (tmp_path / "dados/entradas/brent").mkdir(parents=True)
    pd.DataFrame(
        {
            "variavel": ["brent"],
            "regiao": ["MUNDO"],
            "setor": ["total"],
            "ano": [ano],
            "valor": [CAL["brent_ano_base"]],
        }
    ).to_parquet(tmp_path / "dados/entradas/brent/historico.parquet", index=False)
    cfg = tmp_path / "config/rodadas/mvp_fase1.yaml"
    dados = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    dados["anos"] = {"inicio": ano, "fim": ano}
    dados["entradas"]["cenario_brent"] = "historico"
    cfg.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/mvp_fase1.yaml", tmp_path).executar(tmp_path / "saida")
    return pd.read_parquet(pasta / "estado.parquet")


def test_portao_fase1_saldos_do_ano_base_contra_a_anp(rodada_ano_base):
    """Portão da fase 1: o MVP reproduz os saldos de 2025 da ANP (todos os fluxos)."""
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    anp = anp[anp["ano"] == CAL["ano_base"]]
    sinal = anp["operacao"].map({"exportacao": 1, "importacao": -1})
    valor = anp["valor_usd"] * sinal / 1e6
    eh_petroleo = anp["produto"] == "PETRÓLEO"
    esperado = {
        "saldo_petroleo": valor[eh_petroleo].sum(),
        "saldo_derivados": valor[~eh_petroleo].sum(),
    }
    esperado["saldo_total"] = esperado["saldo_petroleo"] + esperado["saldo_derivados"]
    e = rodada_ano_base[rodada_ano_base["variavel"] == "comercio_valor"].set_index("setor")
    for setor, ref in esperado.items():
        assert e.loc[setor, "valor"] == pytest.approx(ref, rel=TOL_AGREGADO), setor


def test_portao_fase1_valor_por_fluxo(rodada_ano_base):
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    anp = anp[anp["ano"] == CAL["ano_base"]]
    anp = anp.assign(fluxo=anp["produto_id"] + "_" + anp["operacao"]).set_index("fluxo")
    e = rodada_ano_base[rodada_ano_base["variavel"] == "comercio_valor"].set_index("setor")
    for fluxo in list(CAL["petroleo"]) + list(CAL["derivados"]):
        assert e.loc[fluxo, "valor"] == pytest.approx(
            anp.loc[fluxo, "valor_usd"] / 1e6, rel=TOL_DETALHE
        ), fluxo
