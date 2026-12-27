"""Fase 4, etapa 3: preços do gás, do GLP e do óleo combustível, resposta das demandas e
ligação do gás com o despacho (EMM-BR)."""

import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.precos.modulos import preco_mundial
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_precos.yaml").read_text("utf-8"))
CAL_DEM = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]


def _rodar(raiz, anos, entradas, saida):
    cfg = raiz / "config/rodadas/fase4.yaml"
    d = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    d["anos"] = {"inicio": anos[0], "fim": anos[1]}
    d["entradas"].update(
        {"cenario_brent": "referencia", "pib_delta": 0, "hidrologia": "recente", "gas_mundial": 1}
        | {"carvao_mundial": 1}
    )
    d["entradas"].update(entradas)
    cfg.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/fase4.yaml", raiz).executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    return pd.read_parquet(pasta / "estado.parquet")


def _v(e, variavel, setor="total", ano=ANO, regiao="BR"):
    x = e[(e.variavel == variavel) & (e.regiao == regiao) & (e.setor == setor) & (e.ano == ano)]
    return float(x["valor"].iloc[0])


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    r = tmp_path_factory.mktemp("precos")
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/entradas",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, r / pasta)
    # Brent 50% acima da referência a partir de 2026
    ref = pd.read_parquet(r / "dados/entradas/brent/referencia.parquet")
    alto = ref.copy()
    alto.loc[alto.ano > ANO, "valor"] *= 1.5
    alto.to_parquet(r / "dados/entradas/brent/teste_alto.parquet", index=False)
    meta = yaml.safe_load((r / "dados/entradas/brent/referencia.yaml").read_text("utf-8"))
    (r / "dados/entradas/brent/teste_alto.yaml").write_text(
        yaml.safe_dump(meta, allow_unicode=True), "utf-8"
    )
    return r


@pytest.fixture(scope="module")
def referencia(raiz):
    return _rodar(raiz, (2026, 2032), {}, "ref")


def test_precos_de_referencia_estao_atualizados(referencia):
    """Na rodada de referência, os preços ficam nos de referência (o pivô das demandas). Se
    falhar, rode scripts/calibrar_precos_referencia.py."""
    ref = pd.read_parquet(RAIZ / "dados/espelhos/precos_referencia.parquet")
    p = referencia[referencia.variavel == "preco_energia"].merge(
        ref, on=["regiao", "setor", "ano"], suffixes=("", "_ref")
    )
    assert len(p) > 0
    assert (p["valor"] / p["valor_ref"] - 1).abs().max() < 0.005


def test_ano_base_reproduz_os_precos_de_2025(raiz):
    e = _rodar(raiz, (ANO, ANO), {}, "base")
    g = CAL["gas"]
    for s, x in g["segmento_ano_base"].items():
        assert _v(e, "gas_preco", s) == pytest.approx(x, rel=0.02), s
    assert _v(e, "gas_preco", "suprimento") == pytest.approx(g["suprimento_ano_base"], rel=0.02)
    assert _v(e, "preco_energia", "glp") == pytest.approx(
        CAL["derivados"]["glp"]["preco_ano_base"], rel=0.02
    )
    for g_ in ("gas", "oleo"):
        assert _v(e, "eletricidade_indice_combustivel", g_) == pytest.approx(1.0, rel=0.02)


def test_gas_mundial_muda_so_o_gnl(raiz, referencia):
    caro = _rodar(raiz, (2026, 2026), {"gas_mundial": 1.5}, "gnl_caro")
    for o, razao in (("nacional", 1.0), ("gasoduto", 1.0), ("gnl", 1.5)):
        assert _v(caro, "gas_preco", o, 2026) == pytest.approx(
            razao * _v(referencia, "gas_preco", o, 2026)
        )
    assert _v(caro, "gas_preco", "industrial", 2026) > _v(
        referencia, "gas_preco", "industrial", 2026
    )
    with pytest.raises(ValueError, match="gas_mundial"):
        preco_mundial({"gas_mundial": 0}, "gas_mundial")


def test_brent_alto_encarece_o_gas_e_reduz_a_demanda(raiz, referencia):
    alto = _rodar(raiz, (2026, 2032), {"cenario_brent": "teste_alto"}, "alto")
    ano = 2032
    for s in ("suprimento", "industrial", "residencial"):
        assert _v(alto, "gas_preco", s, ano) > _v(referencia, "gas_preco", s, ano), s
    assert _v(alto, "eletricidade_indice_combustivel", "gas", ano) > _v(
        referencia, "eletricidade_indice_combustivel", "gas", ano
    )

    # na indústria, o óleo sobe mais que o gás (o gás tem margens fixas em reais): cai o
    # consumo de derivados e o gás ganha participação
    def razao(e):
        return _v(e, "demanda_industrial", "gas_natural", ano) / _v(
            e, "demanda_industrial", "derivados_petroleo", ano
        )

    assert _v(alto, "demanda_industrial", "derivados_petroleo", ano) < _v(
        referencia, "demanda_industrial", "derivados_petroleo", ano
    )
    assert razao(alto) > razao(referencia)
    # GLP residencial mais caro: menos GLP e mais lenha
    assert _v(alto, "demanda_residencial", "glp", ano) < _v(
        referencia, "demanda_residencial", "glp", ano
    )
    assert _v(alto, "demanda_residencial", "lenha", ano) > _v(
        referencia, "demanda_residencial", "lenha", ano
    )


def _preco(e, chave, ano):
    if chave.startswith("eletricidade_"):
        return _v(e, "eletricidade_tarifa", chave.removeprefix("eletricidade_"), ano)
    return _v(e, "preco_energia", chave, ano)


@pytest.mark.parametrize(
    ("setor", "grupo"), [("industrial", "gas_natural"), ("industrial", "eletricidade")]
)
def test_resposta_ao_preco_segue_a_elasticidade_com_defasagem(raiz, referencia, setor, grupo):
    """DEM-9: com a defasagem completa, ln(D_alto/D_ref) = Σ η_k · Σ w_i ln(P_k/P_k,ref)."""
    alto = _rodar(raiz, (2026, 2032), {"cenario_brent": "teste_alto"}, f"alto_{grupo}")
    ano = 2032
    w = CAL_DEM["defasagem_preco"]
    precos = CAL_DEM["setores"][setor]["grupos"][grupo]["precos"]
    esperado = 0.0
    for k, eta in precos.items():
        for i, wi in enumerate(w):
            a = ano - i
            esperado += eta * wi * math.log(_preco(alto, k, a) / _preco(referencia, k, a))
    obs = math.log(
        _v(alto, f"demanda_{setor}", grupo, ano) / _v(referencia, f"demanda_{setor}", grupo, ano)
    )
    assert obs == pytest.approx(esperado, abs=0.002)


def test_tarifa_de_2025_e_a_do_informativo(raiz):
    e = _rodar(raiz, (ANO, ANO), {"hidrologia": "2025"}, "base_tarifa")
    el = CAL["eletricidade"]
    assert _v(e, "eletricidade_custo", "total") == pytest.approx(
        el["custo_energia_ano_base"], rel=0.02
    )
    for c, t in el["tarifa_ano_base"].items():
        assert _v(e, "eletricidade_tarifa", c) == pytest.approx(t, rel=0.01), c


def test_brent_alto_encarece_a_eletricidade(raiz, referencia):
    alto = _rodar(raiz, (2026, 2032), {"cenario_brent": "teste_alto"}, "alto_ele")
    ano = 2032
    assert _v(alto, "eletricidade_custo", "variavel", ano) > _v(
        referencia, "eletricidade_custo", "variavel", ano
    )
    for c in CAL["eletricidade"]["tarifa_ano_base"]:
        assert _v(alto, "eletricidade_tarifa", c, ano) > _v(
            referencia, "eletricidade_tarifa", c, ano
        ), c
    assert _v(alto, "demanda_industrial", "eletricidade", ano) < _v(
        referencia, "demanda_industrial", "eletricidade", ano
    )


def test_gas_termico_segue_o_despacho(raiz, referencia):
    seca = _rodar(raiz, (2026, 2027), {"hidrologia": "0.5"}, "seca")
    ano = 2027
    assert _v(seca, "eletricidade_geracao", "gas", ano) > _v(
        referencia, "eletricidade_geracao", "gas", ano
    )
    assert _v(seca, "gas_indice_demanda", ano=ano) > _v(referencia, "gas_indice_demanda", ano=ano)
    assert _v(seca, "gas_oferta", "total", ano) > _v(referencia, "gas_oferta", "total", ano)
