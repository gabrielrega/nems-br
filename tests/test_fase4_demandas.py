"""Fase 4, etapa 2: demandas setoriais (análogos do RDM, CDM e IDM) e ligações com a oferta."""

import io
import math
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_demandas.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]
PDE = RAIZ / "build/fontes/pde_relatorio_final.zip"
TOTAL_PDE = {
    "residencial": "Residencial",
    "comercial": "Comercial",
    "publico": "Público",
    "agropecuario": "Agropecuário",
    "industrial": "Industrial",
    "nao_energetico": "Consumo Final Não",
}


def _rodar(raiz, anos, entradas, saida):
    cfg = raiz / "config/rodadas/fase4.yaml"
    d = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    d["anos"] = {"inicio": anos[0], "fim": anos[1]}
    d["entradas"].update(entradas)
    cfg.write_text(yaml.safe_dump(d, allow_unicode=True), encoding="utf-8")
    pasta = Rodada("config/rodadas/fase4.yaml", raiz).executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    return pd.read_parquet(pasta / "estado.parquet")


def _v(e, variavel, setor="total", ano=ANO, regiao="BR"):
    x = e[(e.variavel == variavel) & (e.regiao == regiao) & (e.setor == setor) & (e.ano == ano)]
    return float(x["valor"].iloc[0])


def _base(setor, grupo=None):
    grupos = CAL["setores"][setor]["grupos"]
    return grupos[grupo]["base"] if grupo else sum(g["base"] for g in grupos.values())


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    # o Brent de referência do repositório: é o dos preços de referência das demandas
    r = tmp_path_factory.mktemp("dem")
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
    return r


@pytest.fixture(scope="module")
def referencia(raiz):
    return _rodar(raiz, (2026, 2035), {"pib_delta": 0, "hidrologia": "recente"}, "ref")


def test_ano_base_reproduz_o_ben(raiz):
    e = _rodar(raiz, (ANO, ANO), {"pib_delta": 0}, "base")
    for s, cfg in CAL["setores"].items():
        for g, c in cfg["grupos"].items():
            assert _v(e, f"demanda_{s}", g) == pytest.approx(c["base"], rel=1e-6), (s, g)
    assert _v(e, "eletricidade_indice_carga") == pytest.approx(1.0, rel=1e-6)
    assert _v(e, "gas_indice_demanda") == pytest.approx(1.0, rel=1e-6)
    assert _v(e, "derivados_indice_demanda", "glp") == pytest.approx(1.0, rel=1e-6)


@pytest.mark.skipif(not PDE.exists(), reason="dados do PDE 2035 não baixados (build/fontes)")
def test_portao_demandas_seguem_o_pde_2035(referencia):
    from nemsbr.dados import mercado

    dem = mercado._arquivo(mercado.ler_zip(PDE), "02_Demanda de Energia")
    f22 = pd.read_excel(io.BytesIO(dem), sheet_name="Figura 2-2", header=5, index_col=0)
    for s, trecho in TOTAL_PDE.items():
        col = next(c for c in f22.columns if str(c).startswith(trecho))
        for ano in (2030, 2035):
            pde = f22.loc[ano, col] / f22.loc[ANO, col]
            modelo = _v(referencia, f"demanda_{s}", ano=ano) / _base(s)
            assert modelo == pytest.approx(pde, rel=0.005), (s, ano)


def test_ligacoes_com_a_oferta_perto_do_pde(referencia):
    """Carga do SIN e GLP a menos de 2% do PDE em 2035; gás fora das térmicas a menos de 3%. O
    térmico parte do BEN e segue o despacho, e difere do PDE."""
    esp = pd.read_parquet(RAIZ / "dados/espelhos/premissas_eletricidade.parquet")
    carga = esp[esp.variavel == "eletricidade_indice_carga"].set_index("ano")["valor"]
    gas = pd.read_parquet(RAIZ / "dados/espelhos/premissas_gas.parquet")
    gas = gas[gas.variavel == "gas_indice_demanda"].set_index("ano")["valor"]
    ref = pd.read_parquet(RAIZ / "dados/espelhos/premissas_refino.parquet")
    glp = ref[(ref.variavel == "derivados_indice_demanda") & (ref.setor == "glp")]
    glp = glp.set_index("ano")["valor"]
    assert _v(referencia, "eletricidade_indice_carga", ano=2035) == pytest.approx(
        carga.loc[2035], rel=0.02
    )
    assert _v(referencia, "derivados_indice_demanda", "glp", ano=2035) == pytest.approx(
        glp.loc[2035], rel=0.02
    )
    lig = CAL["ligacoes"]
    mercado, termico = lig["gas_demanda_mercado_ano_base"], lig["gas_termico_ano_base"]
    pde25 = lig["gas_termico_pde_ano_base"]
    pde = (mercado * gas.loc[2035] - pde25 * lig["gas_indice_termico_pde"][2035]) / (
        mercado - pde25
    )
    geracao = _v(referencia, "eletricidade_geracao", "gas", ano=2035) / lig["geracao_gas_ano_base"]
    nao_termico = mercado * _v(referencia, "gas_indice_demanda", ano=2035) - termico * geracao
    assert nao_termico / (mercado - termico) == pytest.approx(pde, rel=0.03)


def test_pib_maior_aumenta_demandas_e_carga(raiz, referencia):
    alto = _rodar(raiz, (2026, 2035), {"pib_delta": 1.0, "hidrologia": "recente"}, "pib_alto")
    fator_pib = 1.01 ** (2035 - ANO)
    assert _v(alto, "pib_indice", ano=2035) == pytest.approx(
        _v(referencia, "pib_indice", ano=2035) * fator_pib, rel=1e-9
    )
    # a eletricidade comercial responde com a elasticidade estimada (DEM-3), com a área construída
    # a mais que os serviços maiores pedem (DEM-12) e, como a
    # carga maior dilui os custos fixos e muda a tarifa, com a elasticidade-preço (DEM-9)
    cfg = CAL["setores"]["comercial"]["grupos"]["eletricidade"]
    preco = sum(
        eta
        * w
        * math.log(
            _v(alto, "eletricidade_tarifa", k.removeprefix("eletricidade_"), ano=2035 - i)
            / _v(referencia, "eletricidade_tarifa", k.removeprefix("eletricidade_"), ano=2035 - i)
        )
        for k, eta in cfg["precos"].items()
        for i, w in enumerate(CAL["defasagem_preco"])
    )
    razao = _v(alto, "demanda_comercial", "eletricidade", ano=2035) / _v(
        referencia, "demanda_comercial", "eletricidade", ano=2035
    )
    area = _v(alto, "atividade_indice", cfg["estoque"]["indice"], ano=2035) / _v(
        referencia, "atividade_indice", cfg["estoque"]["indice"], ano=2035
    )
    assert area > 1
    esperado = fator_pib ** cfg["elasticidade"] * area ** cfg["estoque"]["elasticidade"]
    assert razao == pytest.approx(esperado * math.exp(preco), rel=1e-6)
    # na cocção a população é igual nos dois casos: a lenha cai com a renda e o GLP não responde a
    # ela; os dois seguem o preço do GLP
    glp = sum(
        w
        * math.log(
            _v(alto, "preco_energia", "glp", ano=2035 - i)
            / _v(referencia, "preco_energia", "glp", ano=2035 - i)
        )
        for i, w in enumerate(CAL["defasagem_preco"])
    )
    casas = CAL["setores"]["residencial"]["grupos"]
    assert casas["lenha"]["elasticidade"] < 0 and casas["glp"]["elasticidade"] == 0
    c = casas["lenha"]
    lenha = fator_pib ** c["elasticidade"] * math.exp(c["precos"]["glp"] * glp)
    assert _v(alto, "demanda_residencial", "lenha", ano=2035) == pytest.approx(
        _v(referencia, "demanda_residencial", "lenha", ano=2035) * lenha, rel=1e-6
    )
    for var in ["eletricidade_indice_carga", "gas_indice_demanda", "demanda_industrial"]:
        assert _v(alto, var, ano=2035) > _v(referencia, var, ano=2035), var
    # mais carga, mais geração térmica ou mais CMO
    assert _v(alto, "eletricidade_geracao", "carga", ano=2035) > _v(
        referencia, "eletricidade_geracao", "carga", ano=2035
    )


def test_tendencias_comecam_em_zero_e_sao_finitas():
    for s, cfg in CAL["setores"].items():
        for g, c in cfg["grupos"].items():
            assert c["tendencia"][0] == 0.0, (s, g)
            assert all(math.isfinite(x) for x in c["tendencia"]), (s, g)
            assert len(c["tendencia"]) == CAL["anos"][1] - CAL["anos"][0] + 1
