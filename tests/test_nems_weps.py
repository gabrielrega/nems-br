"""NEMS-BR e WHAM na mesma rodada. Precisa do pacote público do WEPS e é pulado sem ele."""

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada
from weps import fronteira, wham_dados, wham_entradas
from weps import wham as lp

RAIZ = Path(__file__).resolve().parents[1]
IMPORTADO = (RAIZ / "build/weps/barramento_wham_r.parquet").exists()
pytestmark = pytest.mark.skipif(not IMPORTADO, reason="pacote do WEPS não importado")


@pytest.fixture(scope="module")
def ligada(tmp_path_factory):
    raiz = tmp_path_factory.mktemp("nems_weps")
    for pasta in ("config", "contratos"):
        shutil.copytree(RAIZ / pasta, raiz / pasta)
    for pasta in ("build", "dados"):
        (raiz / pasta).symlink_to(RAIZ / pasta)
    cfg = yaml.safe_load((raiz / "config/rodadas/nems_weps.yaml").read_text("utf-8"))
    cfg["anos"]["fim"] = 2028
    (raiz / "config/rodadas/t.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    r = Rodada("config/rodadas/t.yaml", raiz)
    pasta = r.executar(raiz / "saida", trilha=False)
    e = pd.read_parquet(pasta / "estado.parquet")
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    wham = next(m for m in r.modulos if m.nome == "wham")
    return e.set_index(["variavel", "regiao", "setor", "ano"]).valor, conv, wham


def test_converge_e_atende_a_demanda(ligada):
    t, conv, _ = ligada
    assert conv.convergiu.all()
    assert t["wham_demanda_nao_atendida"].max() < 0.01


def test_ano_montado_uma_vez_da_o_mesmo_que_montar_sempre(ligada):
    """O LP guardado, com os números trocados e partida fria, repete o LP montado do zero."""
    _, _, wham = ligada
    d, antes = wham.dados, wham.passadas[2026]
    guardados, quentes = lp.Problemas(), lp.Problemas(quente=True)
    for brent in (70.0, 90.0):
        e = wham._mundo(2027, brent)
        dem = lp.demanda_do_ano(e, 2027)
        novo = lp.resolver_passadas(d, e, 2027, dem, antes)
        assert lp.resolver_passadas(d, e, 2027, dem, antes, guardados) == novo
        quente = lp.resolver_passadas(d, e, 2027, dem, antes, quentes)
        assert quente.primeira.total_petroleo == pytest.approx(
            novo.primeira.total_petroleo, rel=1e-3
        )
        if brent == 70.0:
            montados = dict(guardados.passadas)
    assert all(guardados.passadas[k] is p for k, p in montados.items())


def test_um_so_preco_mundial_do_gas(ligada):
    """WHM-25: o gás do WHAM fora dos EUA e do México varia como o GNL que o Brasil importa."""
    t, _, wham = ligada
    base = lp.preco_oferta(
        wham.dados, wham._mundo(2025, wham.brent_base), 2025, "sup_ANZ", "natgas"
    )
    gnl = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_precos_fase5.yaml").read_text("utf-8")
    )["gas"]["preco_origem_ano_base"]["gnl"]
    for ano in (2026, 2028):
        e = wham._mundo(ano, t["brent", "MUNDO", "total", ano])
        razao = lp.preco_oferta(wham.dados, e, ano, "sup_ANZ", "natgas") / base
        assert razao == pytest.approx(t["gas_preco", "BR", "gnl", ano] / gnl, rel=1e-6)
        hh = lp.preco_oferta(wham.dados, e, ano, lp.EUA, "natgas")
        assert hh == pytest.approx(float(e.henry_hub[ano]))


def test_carvao_importado_segue_o_preco_mundial(ligada):
    """WHM-26 e ELE-12: índice perto de 1 em 2026, subindo devagar, igual nos dois modelos."""
    t, _, _ = ligada
    cambio = t["cambio", "BR", "total"]
    base = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_precos_fase5.yaml").read_text("utf-8")
    )["cambio_ano_base"]
    for ano in (2026, 2028):
        mundo = t["weps_carvao_preco", "MUNDO", "total", ano]
        assert 0.9 < mundo < 1.2
        assert t["eletricidade_indice_combustivel", "BR", "carvao", ano] == pytest.approx(
            mundo * cambio[ano] / base, rel=1e-3
        )


def test_partida_invalida():
    with pytest.raises(ValueError, match="partida_wham"):
        r = Rodada("config/rodadas/nems_weps.yaml", RAIZ, {"partida_wham": "morna"})
        next(m for m in r.modulos if m.nome == "wham").preparar([2026])


def test_brasil_chega_igual_ao_wham(ligada):
    t, _, _ = ligada
    for ano in (2026, 2027, 2028):
        assert t["weps_petroleo_producao", "BRZ", "total", ano] == pytest.approx(
            t["producao_petroleo", "BR", "total", ano] / 1000, rel=5e-4
        )
        diesel = t["derivados_demanda", "BR", "oleo_diesel", ano] * 6.28981 / 365 / 1000
        assert t["weps_wham_demanda", "BRZ", "distillate", ano] == pytest.approx(diesel, rel=5e-4)


def test_gas_nacional_fica_no_brasil(ligada):
    """Sem liquefação, a importação do WHAM é a do NEMS-BR: gasoduto mais GNL."""
    t, _, wham = ligada
    for ano in (2026, 2028):
        fluxo = wham.passadas[ano].resultado.fluxo
        assert not [
            k for k in fluxo if k[0] == "sup_BRZ" and k[1] != "dem_BRZ" and k[2] == "natgas"
        ]
        entra = sum(
            x
            for k, x in fluxo.items()
            if k[1] == "dem_BRZ" and k[2] == "natgas" and k[0] != "sup_BRZ"
        )
        fora = sum(t["gas_oferta", "BR", s, ano] for s in ("gasoduto", "gnl"))
        assert entra == pytest.approx(fora * 0.0353147, abs=0.01)


def test_margem_do_wham_soma_no_preco(ligada):
    """WHM-20: P = k · Brent + ΔM, igual para todos os derivados."""
    t, _, _ = ligada
    cal = yaml.safe_load((RAIZ / "dados/parametros/iem_br.yaml").read_text("utf-8"))["derivados"]
    for ano in (2026, 2028):
        brent = t["brent", "MUNDO", "total", ano]
        margem = t["wham_margem_refino", "MUNDO", "total", ano]
        for fluxo in ("oleo_diesel_importacao", "gasolina_a_exportacao"):
            p = t["iem_preco_derivado", "BR", fluxo, ano]
            assert p - cal[fluxo]["k"] * brent == pytest.approx(margem, abs=0.05)


def test_interpolacao_do_mundo_passa_pelos_casos():
    d = wham_dados.carregar(RAIZ)
    casos = {c: wham_entradas.carregar(RAIZ, d, [2021, 2022, 2030], c) for c in ("R", "HP", "LP")}
    for c, e in casos.items():
        x = wham_entradas.interpolar(casos, pd.Series({2030: float(e.brent[2030])}))
        assert x.gas.loc["USA", 2030] == pytest.approx(e.gas.loc["USA", 2030]), c
        um, dois = (y.demanda[y.demanda.ano == 2030].valor.sum() for y in (x, e))
        assert um == pytest.approx(dois)


def test_brent_sobe_so_quando_a_capacidade_aperta(tmp_path):
    """WHM-21: com folga, vale o cenário; sem folga, o preço sobe até a produção caber."""
    for pasta in ("config", "contratos"):
        shutil.copytree(RAIZ / pasta, tmp_path / pasta)
    for pasta in ("build", "dados"):
        (tmp_path / pasta).symlink_to(RAIZ / pasta)
    cfg = yaml.safe_load((tmp_path / "config/rodadas/nems_weps_brent.yaml").read_text("utf-8"))
    cfg["anos"]["fim"] = 2027
    cfg["entradas"]["capacidade_opep"] = 18.0
    (tmp_path / "config/rodadas/t.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    pasta = Rodada("config/rodadas/t.yaml", tmp_path).executar(tmp_path / "saida", trilha=False)
    assert pd.read_parquet(pasta / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(pasta / "estado.parquet")
    t = e.set_index(["variavel", "regiao", "setor", "ano"]).valor
    chave = ("weps_petroleo_producao", "MID_OPEC", "total")
    # 2026: sem limite seriam 18,6; 2027: seriam 17,5
    assert t["brent", "MUNDO", "total", 2026] > 1.01 * t["brent_cenario", "MUNDO", "total", 2026]
    assert t[(*chave, 2026)] == pytest.approx(18.0, abs=0.02)
    assert t["brent", "MUNDO", "total", 2027] == pytest.approx(
        t["brent_cenario", "MUNDO", "total", 2027]
    )
    assert t[(*chave, 2027)] < 18.0


def test_comercio_do_brasil_igual_nos_dois_modelos(ligada):
    """WHM-23: petróleo e cada derivado entram e saem do Brasil no WHAM como no NEMS-BR."""
    t, _, wham = ligada
    for ano in (2026, 2028):
        res = wham.passadas[ano].resultado
        assert not [k for k in res.folgas if k.startswith("brasil")]
        fluxo = res.fluxo

        def vol(p, op, ano=ano):
            return t["comercio_volume", "BR", f"{p}_{op}", ano] / 1000

        cru = t["weps_petroleo_importacao_liquida", "BRZ", "total", ano]
        esperado = vol("petroleo", "importacao") - vol("petroleo", "exportacao")
        assert cru == pytest.approx(esperado, abs=1e-3)
        for c, p in (("distillate", "oleo_diesel"), ("gasoline", "gasolina_a")):
            entra = sum(
                x for k, x in fluxo.items() if k[2] == c and k[1] == "dem_BRZ" and k[0] != "ref_BRZ"
            )
            sai = sum(
                x for k, x in fluxo.items() if k[2] == c and k[0] == "ref_BRZ" and k[1] != "dem_BRZ"
            )
            assert entra == pytest.approx(vol(p, "importacao"), abs=1e-3)
            assert sai == pytest.approx(vol(p, "exportacao"), abs=1e-3)


def test_navios_e_avioes_nao_contam_duas_vezes(ligada):
    """O que sai da exportação do NEMS-BR volta para a demanda do Brasil no WHAM."""
    t, _, wham = ligada
    fluxo = wham.passadas[2028].resultado.fluxo
    sai = sum(
        x
        for k, x in fluxo.items()
        if k[0] == "ref_BRZ" and k[1] != "dem_BRZ" and k[2].startswith("resid")
    )
    nems = t["derivados_demanda", "BR", "oleo_combustivel", 2028] * 6.28981 / 365 / 1000
    exporta = t["comercio_volume", "BR", "oleo_combustivel_exportacao", 2028] / 1000
    demanda = t["weps_wham_demanda", "BRZ", "resid", 2028]
    assert demanda > nems
    assert sai + demanda == pytest.approx(exporta + nems, abs=1e-3)


def test_fronteira_igual_nos_dois_modelos(ligada):
    """Todo item marcado como `igual` em config/fronteira_brasil.yaml."""
    f = fronteira.ler(RAIZ)
    tabela = ligada[0].unstack("ano")
    nems, weps = (fronteira.do_barramento(f, tabela, lado) for lado in ("nems", "weps"))
    iguais = [k for k, i in f["itens"].items() if i["ligacao"] == "igual"]
    assert len(iguais) >= 4
    for k in iguais:
        assert (nems[k] - weps[k]).abs().max() < 2e-3, k
