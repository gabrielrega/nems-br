"""Fase 4, etapa 1: despacho hidrotérmico do SIN (EMM-BR)."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nemsbr.entradas import brent
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
CAL = yaml.safe_load((RAIZ / "dados/parametros/calibracao_eletricidade.yaml").read_text("utf-8"))
CAL_IEM = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))
ANO = CAL["ano_base"]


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


@pytest.fixture(scope="module")
def raiz(tmp_path_factory):
    r = tmp_path_factory.mktemp("ele")
    for pasta in [
        "config",
        "contratos",
        "dados/parametros",
        "dados/espelhos",
        "dados/base/anfavea",
        "dados/base/frota",
    ]:
        shutil.copytree(RAIZ / pasta, r / pasta)
    p = brent.ParametrosBrent(inicio=2025, fim=2050, semente=7)
    ref = brent.gerar(p)
    ref.loc[ref.ano == ANO, "valor"] = CAL_IEM["brent_ano_base"]
    brent.salvar("referencia", ref, p, r)
    return r


def test_portao_eletricidade_ano_base_contra_o_ons(raiz):
    e = _rodar(raiz, (ANO, ANO), {"hidrologia": "2025"}, "base")
    sub = CAL["subsistemas"]
    obs = {
        f: sum(sum(s["geracao"][f]) / 12 for s in sub.values())
        for f in ["hidro", "termica", "eolica", "solar"]
    }
    carga = sum(sum(s["carga"]) / 12 for s in sub.values())
    assert _v(e, "eletricidade_geracao", "carga") == pytest.approx(carga, rel=1e-6)
    assert _v(e, "eletricidade_geracao", "deficit") == pytest.approx(0.0, abs=1.0)
    for f, x in obs.items():
        assert _v(e, "eletricidade_geracao", f) == pytest.approx(x, rel=0.03), f


def test_hidrologia_seca_aumenta_termica_e_cmo(raiz):
    mlt = _rodar(raiz, (2026, 2027), {"hidrologia": "recente"}, "mlt")
    seca = _rodar(raiz, (2026, 2027), {"hidrologia": "0.5"}, "seca")
    for ano in (2026, 2027):
        assert _v(seca, "eletricidade_geracao", "termica", ano) > _v(
            mlt, "eletricidade_geracao", "termica", ano
        )
        assert _v(seca, "eletricidade_cmo", ano=ano) > _v(mlt, "eletricidade_cmo", ano=ano)
        assert _v(seca, "eletricidade_geracao", "hidro", ano) < _v(
            mlt, "eletricidade_geracao", "hidro", ano
        )


def test_fase4_sem_deficit_ate_2050(raiz):
    e = _rodar(raiz, (2026, 2050), {"hidrologia": "recente"}, "longo")
    for ano in range(2026, 2051):
        carga = _v(e, "eletricidade_geracao", "carga", ano)
        assert _v(e, "eletricidade_geracao", "deficit", ano) <= 1e-3 * carga, ano
