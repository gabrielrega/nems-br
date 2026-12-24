"""Fase 2 (primeiro laço): equações, convergência, portão do ano base e testes de resposta."""

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nemsbr.tdm.constantes import TEP_M3
from nemsbr.tdm.modulos import custo_otto, logit_flex, preco_etanol_mercado
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_fase2.yaml").read_text("utf-8"))
CAL_IEM = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]
TOL_AGREGADO, TOL_DETALHE = 0.01, 0.03
REGIOES = ["N", "NE", "CO", "SE", "S"]


# --- equações ----------------------------------------------------------------------------


def test_logit_sobe_quando_o_etanol_fica_mais_barato():
    base = logit_flex(-1.0, 0.5, 6.0, 4.2, 0.30)
    assert logit_flex(-1.0, 0.5, 6.0, 3.8, 0.30) > base
    assert logit_flex(-1.0, 0.5, 6.5, 4.2, 0.30) > base


def test_custo_otto_e_a_media_por_energia():
    pg, pe, m = 6.0, 4.0, 0.30
    so_gasolina = custo_otto(0.0, 0.9, pg, pe, m)
    assert so_gasolina == pytest.approx(
        pg / ((1 - m) * TEP_M3["gasolina_a"] + m * TEP_M3["etanol_anidro"])
    )
    assert custo_otto(1.0, 1.0, pg, pe, m) == pytest.approx(pe / TEP_M3["etanol_hidratado"])


def test_mercado_de_etanol_inverte_a_oferta():
    p = preco_etanol_mercado(4.0, 110.0, 100.0, 0.75)
    assert 100.0 * (p / 4.0) ** 0.75 == pytest.approx(110.0)
    assert preco_etanol_mercado(4.0, 100.0, 100.0, 0.75) == pytest.approx(4.0)


# --- rodadas -----------------------------------------------------------------------------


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


def _rodar(raiz: Path, anos: tuple[int, int], cenario: str, saida: str) -> pd.DataFrame:
    cfg = raiz / "config/rodadas/fase2.yaml"
    dados = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    dados["anos"] = {"inicio": anos[0], "fim": anos[1]}
    dados["entradas"]["cenario_brent"] = cenario
    cfg.write_text(yaml.safe_dump(dados, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/fase2.yaml", raiz).executar(raiz / saida)
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    assert conv["convergiu"].all(), conv[~conv["convergiu"]]
    return pd.read_parquet(pasta / "estado.parquet")


@pytest.fixture(scope="module")
def rodada_ano_base(tmp_path_factory):
    raiz = _copiar(tmp_path_factory.mktemp("base"))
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


@pytest.fixture(scope="module")
def rodadas_brent(tmp_path_factory):
    """Mesmas premissas, Brent de referência e Brent 50% mais alto, 2026–2030."""
    raiz = _copiar(tmp_path_factory.mktemp("resposta"))
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=7)
    ref = brent.gerar(p)
    brent.salvar("referencia", ref, p, raiz)
    brent.salvar("alto", ref.assign(valor=ref["valor"] * 1.5), p, raiz)
    return (
        _rodar(raiz, (2026, 2030), "referencia", "s_ref"),
        _rodar(raiz, (2026, 2030), "alto", "s_alto"),
    )


def _v(e, variavel, regiao="BR", setor="total", ano=ANO):
    x = e[(e.variavel == variavel) & (e.regiao == regiao) & (e.setor == setor) & (e.ano == ano)]
    assert len(x) == 1, (variavel, regiao, setor, ano)
    return float(x["valor"].iloc[0])


def test_portao_fase2_consumo_rodoviario_contra_o_ben(rodada_ano_base):
    """Portão da fase 2: o laço convergido reproduz o consumo rodoviário de 2025 do BEN."""
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    rod = ben[(ben.ano == ANO) & (ben.conta == "RODOVIÁRIO")].set_index("fonte")["valor"]
    e = rodada_ano_base
    modelo = {
        "GASOLINA": _v(e, "transporte_consumo", setor="gasolina_a"),
        "ÁLCOOL ETÍLICO ANIDRO E HIDRATADO": _v(e, "transporte_consumo", setor="etanol_anidro")
        + _v(e, "transporte_consumo", setor="etanol_hidratado"),
        "ÓLEO DIESEL": _v(e, "transporte_consumo", setor="diesel_a"),
        "BIODIESEL": _v(e, "transporte_consumo", setor="biodiesel"),
    }
    for fonte, valor in modelo.items():
        assert valor == pytest.approx(rod[fonte], rel=TOL_DETALHE), fonte
    assert sum(modelo.values()) == pytest.approx(sum(rod[f] for f in modelo), rel=TOL_AGREGADO)


def test_portao_fase2_vendas_por_regiao_contra_a_anp(rodada_ano_base):
    for r in REGIOES:
        for setor in ["gasolina_c", "etanol_hidratado", "diesel_b"]:
            assert _v(rodada_ano_base, "transporte_volume", r, setor) == pytest.approx(
                CAL["regioes"][r][f"volume_{setor}"], rel=TOL_DETALHE
            ), (r, setor)


def test_portao_fase2_precos_e_saldo_do_ano_base(rodada_ano_base):
    e = rodada_ano_base
    assert _v(e, "preco_etanol") == pytest.approx(CAL["preco_etanol_ano_base"], rel=TOL_AGREGADO)
    for r in REGIOES:
        assert _v(e, "preco_consumidor", r, "gasolina_c") == pytest.approx(
            CAL["regioes"][r]["preco_gasolina_c"], rel=TOL_DETALHE
        )
    anp = pd.read_parquet(RAIZ / "dados/base/anp/comercio_exterior_anual.parquet")
    anp = anp[anp.ano == ANO]
    saldo = (anp["valor_usd"] * anp["operacao"].map({"exportacao": 1, "importacao": -1})).sum()
    assert _v(e, "comercio_valor", setor="saldo_total") == pytest.approx(
        saldo / 1e6, rel=TOL_AGREGADO
    )


def test_resposta_brent_alto(rodadas_brent):
    """Brent 50% mais alto: o etanol ganha participação e preço, a gasolina C cai e a
    importação de gasolina A diminui."""
    ref, alto = rodadas_brent
    for ano in range(2026, 2031):
        assert _v(alto, "participacao_etanol_flex", ano=ano) > _v(
            ref, "participacao_etanol_flex", ano=ano
        )
        assert _v(alto, "preco_etanol", ano=ano) > _v(ref, "preco_etanol", ano=ano)
        assert _v(alto, "transporte_volume", setor="gasolina_c", ano=ano) < _v(
            ref, "transporte_volume", setor="gasolina_c", ano=ano
        )
        assert _v(alto, "comercio_volume", setor="gasolina_a_importacao", ano=ano) <= _v(
            ref, "comercio_volume", setor="gasolina_a_importacao", ano=ano
        )


def test_resposta_tem_ordem_de_grandeza_plausivel(rodadas_brent):
    ref, alto = rodadas_brent
    g_ref = _v(ref, "transporte_volume", setor="gasolina_c", ano=2030)
    g_alto = _v(alto, "transporte_volume", setor="gasolina_c", ano=2030)
    # Brent +50% sobe a gasolina C em cerca de 15–20%; a queda da gasolina C fica entre 2% e
    # 40%, faixa larga que só barra respostas absurdas.
    assert 0.02 < 1 - g_alto / g_ref < 0.40
    assert np.isfinite(_v(alto, "preco_etanol", ano=2030))
