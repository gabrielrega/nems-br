"""Fase 5: emissões do sistema energético (EPM-BR)."""

import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_emissoes.yaml").read_text("utf-8"))
PDE = pd.read_parquet(RAIZ / "dados/base/pde2035/emissoes.parquet")
PDE = PDE.set_index(["figura", "setor", "ano"]).valor


def _rodar(raiz, saida, fim=2035, **entradas):
    r = Rodada("config/rodadas/fase5.yaml", raiz, entradas)
    r.anos = list(range(2025, fim + 1))
    pasta = r.executar(raiz / saida)
    assert pd.read_parquet(pasta / "convergencia.parquet")["convergiu"].all()
    e = pd.read_parquet(pasta / "estado.parquet")
    return e[e.regiao == "BR"].set_index(["variavel", "setor", "ano"]).valor.sort_index()


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("emissoes")
    for pasta in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    return raiz


@pytest.fixture(scope="module")
def ref(raiz):
    return _rodar(raiz, "ref")


def test_ano_base_fecha_com_a_epe(ref):
    """BEN 2026: 442,3 no total e 220,8 nos transportes. Nada foi ajustado a esses números."""
    assert ref["emissoes", "total", 2025] == pytest.approx(442.3, rel=0.03)
    assert ref["emissoes", "transportes", 2025] == pytest.approx(
        PDE["10-1", "transportes", 2025], rel=0.02
    )
    for f in ("oleo_diesel", "gasolina", "glp"):
        assert ref["emissoes_fonte", f, 2025] == pytest.approx(PDE["10-3", f, 2025], rel=0.03), f
    assert ref["emissoes_pib", "total", 2025] == pytest.approx(1, abs=0.005)


def test_fatores_reproduzem_o_passado():
    """Os mesmos fatores sobre o BEN de 2005 ficam a menos de 3% do total da EPE."""
    from comparar_emissoes import pelo_ben

    ben = pd.read_parquet(RAIZ / "dados/base/ben/ben_consolidado.parquet")
    total = pelo_ben(ben, 2005)["combustao"] + PDE["10-1", "fugitivas", 2005]
    assert total == pytest.approx(313.4, rel=0.03)
    assert pelo_ben(ben, 2025)["transportes_co2"] == pytest.approx(220.8, rel=0.005)


def test_setores_fontes_e_gases_somam_o_total(ref):
    for ano in (2025, 2030, 2035):
        s = ref["emissoes", :, ano]
        coque = s["coque_siderurgia"]
        partes = s.drop(["total", "total_com_coque", "coque_siderurgia"]).sum()
        assert partes == pytest.approx(s["total"])
        assert s["total_com_coque"] == pytest.approx(s["total"] + coque)
        f = ref["emissoes_fonte", :, ano]
        assert f.drop("total").sum() == pytest.approx(s["total"])
        gases = ref["emissoes_gas", :, ano].sum()
        assert gases + s["fugitivas"] == pytest.approx(s["total"])


def test_biomassa_nao_emite_co2():
    bio = [i for i in CAL["itens"] if i["fonte"] == "biomassa"]
    assert bio
    assert all("co2" not in i["coef"] for i in bio)


def test_seca_e_pib_aumentam_as_emissoes(raiz, ref):
    seca = _rodar(raiz, "seca", fim=2030, hidrologia="0.7")
    assert seca["emissoes", "eletrico_sin", 2030] > 1.2 * ref["emissoes", "eletrico_sin", 2030]
    pib = _rodar(raiz, "pib", fim=2030, pib_delta=1.0)
    for s in ("transportes", "industrial", "total"):
        assert pib["emissoes", s, 2030] > ref["emissoes", s, 2030], s


def test_nenhum_modulo_le_as_emissoes():
    """O EPM-BR só contabiliza. A captura as lê e também não devolve nada: se outro módulo ler
    emissões ou captura, o laço precisa ser revisto."""
    for arq in (RAIZ / "contratos").rglob("*.yaml"):
        c = yaml.safe_load(arq.read_text("utf-8"))
        lidas = [v for v in c.get("le") or [] if str(v).startswith(("emissoes", "co2_capturado"))]
        # a captura abate do total, e a região Brasil do WEPS só soma o balanço do mundo
        assert not lidas or c["modulo"] in ("captura", "regiao_brasil"), arq.name
