"""Fase 5, etapa 1: teste retroativo da demanda condicionada (ano base 2010)."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.retro import comparacao as cmp
from nemsbr.retro import historico as h
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
AB = 2010
CONFIG = "config/rodadas/retro2010.yaml"


def _cal(nome):
    return yaml.safe_load((RAIZ / "dados/parametros" / nome).read_text("utf-8"))


# --- núcleo: a rodada troca parâmetros sem duplicar contratos ---------------------------
def test_rodada_sobrepoe_parametros_com_campos_das_entradas():
    r = Rodada(CONFIG, RAIZ, {"tendencia": "pre_amostra"})
    por_modulo = {c.modulo: c for c in r.contratos}
    assert por_modulo["residencial"].parametros["calibracao"] == (
        "dados/parametros/retro/calibracao_demandas_2010_pre_amostra.yaml"
    )
    assert por_modulo["motores_realizados"].fonte.endswith(
        "motores_{retro_ano_base}_{tendencia}.parquet"
    )
    # o contrato original não muda
    original = Rodada("config/rodadas/fase4.yaml", RAIZ)
    res = {c.modulo: c for c in original.contratos}["residencial"]
    assert res.parametros["calibracao"] == "dados/parametros/calibracao_demandas.yaml"


@pytest.mark.parametrize(
    "item, erro",
    [
        ({"contrato": "contratos/fase4/residencial.yaml", "outro": 1}, "desconhecidos"),
        ({"contrato": "contratos/fase4/residencial.yaml", "fonte": "x.parquet"}, "só espelhos"),
        (
            {
                "contrato": "contratos/fase4/residencial.yaml",
                "parametros": {"calibracao": "{nada}"},
            },
            "não está nas entradas",
        ),
    ],
)
def test_rodada_recusa_sobreposicao_invalida(tmp_path, item, erro):
    cfg = yaml.safe_load((RAIZ / CONFIG).read_text("utf-8"))
    cfg["modulos"] = [item]
    (tmp_path / "c.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True), "utf-8")
    with pytest.raises(ValueError, match=erro):
        Rodada(tmp_path / "c.yaml", RAIZ)


# --- motores realizados -----------------------------------------------------------------
def test_motores_historicos():
    comp = h.carregar_compilado(RAIZ)
    anos = list(range(2010, 2026))
    m = h.mistura_anidro_anual(anos)
    assert m[2012] == pytest.approx(0.20)
    assert m[2016] == pytest.approx(0.27)
    assert m[2025] == pytest.approx(
        _cal("calibracao_fase2.yaml")["mistura_anidro_ano_base"], abs=1e-4
    )
    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    b = h.mistura_biodiesel_ben(ben, _cal("calibracao_fase2.yaml")["fatores_ben"], anos)
    assert b[2010] == pytest.approx(0.05, abs=0.003)  # B5
    assert b[2025] == pytest.approx(
        _cal("calibracao_fase2.yaml")["mistura_biodiesel_ano_base"], abs=0.002
    )
    f = h.fracao_flex(comp, anos)
    assert f.is_monotonic_increasing and 0.4 < f[2010] < f[2025] < 0.8
    assert h.habitantes_por_domicilio(comp, anos)[2010] == pytest.approx(3.31)


def test_precos_realizados_batem_com_a_calibracao_de_2025():
    """O mesmo caminho de preços dá, em 2025, os preços das calibrações da projeção."""
    mot = pd.read_parquet(RAIZ / "dados/espelhos/retro/motores_2010_nenhuma.parquet")
    f2 = _cal("calibracao_fase2.yaml")
    for r in h.REGIOES:
        for p in ("gasolina_c", "etanol_hidratado", "diesel_b"):
            x = mot[(mot.variavel == "preco_consumidor") & (mot.regiao == r) & (mot.setor == p)]
            assert float(x[x.ano == 2025].valor.iloc[0]) == pytest.approx(
                f2["regioes"][r][f"preco_{p}"], rel=1e-4
            )
    glp = mot[(mot.variavel == "preco_energia") & (mot.setor == "glp") & (mot.ano == 2025)]
    assert float(glp.valor.iloc[0]) == pytest.approx(
        _cal("calibracao_precos.yaml")["derivados"]["glp"]["preco_ano_base"], rel=0.005
    )


# --- rodadas ----------------------------------------------------------------------------
@pytest.fixture(scope="module")
def comparacoes(tmp_path_factory):
    import sys

    sys.path.insert(0, str(RAIZ / "scripts"))
    from calibrar_demandas import _ben_grupos

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    uf = yaml.safe_load((RAIZ / "config/dimensoes_uf.yaml").read_text("utf-8"))
    vendas = h.volumes_regionais(
        pd.read_parquet(RAIZ / "dados/base/anp/vendas_uf_mensal.parquet"),
        {k: v["ibge"] for k, v in uf["mapeamento_uf"].items()},
    )
    out = {}
    for v in ("nenhuma", "pre_amostra"):
        pasta = Rodada(CONFIG, RAIZ, {"tendencia": v}).executar(tmp_path_factory.mktemp(v))
        conv = pd.read_parquet(pasta / "convergencia.parquet")
        estado = pd.read_parquet(pasta / "estado.parquet")
        cal = _cal(f"retro/calibracao_demandas_{AB}_{v}.yaml")
        out[v] = (conv, cmp.series(estado, _ben_grupos(ben), ben, cal, vendas), pasta)
    return out


@pytest.mark.parametrize("variante", ["nenhuma", "pre_amostra"])
def test_retro_converge_e_reproduz_o_ano_base(comparacoes, variante):
    conv, df, pasta = comparacoes[variante]
    assert conv.convergiu.all()
    assert conv.ano.min() == AB and conv.ano.max() == 2025
    # no ano base, o modelo devolve o BEN (só o arredondamento da calibração)
    assert cmp.erro_ano_base(df, AB) < 1e-4
    man = yaml.safe_load((pasta / "manifesto.yaml").read_text("utf-8"))
    sobre = [m for m in man["modulos"] if "parametros" in m]
    assert sobre and all(
        variante in m["parametros"]["calibracao"] or "fase2" in m["parametros"]["calibracao"]
        for m in sobre
    )
    assert any("retro/calibracao_demandas" in k for k in man["hashes"])


def test_retro_cobre_todos_os_setores_e_o_rodoviario(comparacoes):
    _, df, _ = comparacoes["nenhuma"]
    m = cmp.metricas(df, AB)
    assert set(m[m.nivel == "setor"].serie) == set(cmp.SETORES) | {"rodoviario"}
    assert len(m[m.nivel == "regiao"]) == 15
    tot = df[(df.serie == "total") & (df.ano == AB)].iloc[0]
    partes = df[(df.nivel == "setor") & (df.ano == AB)]
    assert tot.observado == pytest.approx(partes.observado.sum())


def test_tendencia_muda_so_o_que_deve(comparacoes):
    """As variantes diferem só nas tendências: no ano base dão o mesmo; o consumo do setor
    energético ligado ao refino segue a carga realizada nas duas; o residencial muda."""
    _, a, _ = comparacoes["nenhuma"]
    _, b, _ = comparacoes["pre_amostra"]
    ja, jb = a.set_index(["serie", "ano"]).modelo, b.set_index(["serie", "ano"]).modelo
    assert ja.xs(AB, level="ano").equals(jb.xs(AB, level="ano"))
    refino = "setor_energetico:derivados_petroleo"
    assert ja.loc[refino].equals(jb.loc[refino])
    assert not ja.loc["residencial"].equals(jb.loc["residencial"])


def test_industria_por_segmento_explica_o_consumo(comparacoes):
    """Com a produção física dos segmentos e sem tendência, a indústria erra menos de 2% na
    média (com o índice único de valor adicionado, 9,8%); por segmento, o erro é maior."""
    _, df, _ = comparacoes["nenhuma"]
    m = cmp.metricas(df, AB)
    assert m[m.serie == "industrial"].mape.iloc[0] < 2.0
    seg = m[m.nivel == "segmento"]
    assert len(seg) == 11
    d = df[df.nivel == "segmento"].groupby("ano")[["modelo", "observado"]].sum()
    s = df[df.serie == "industrial"].set_index("ano")
    assert (d.modelo / s.modelo - 1).abs().max() < 1e-6
    assert (d.observado / s.observado - 1).abs().max() < 1e-4
