"""O Brasil como região própria no balanço do mundo (passos 4 e 5 de docs/weps_brasil.md).

Precisa do pacote público do WEPS e é pulado sem ele.
"""

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada
from weps import REGIOES, mundo
from weps.w3_dados import C, S

RAIZ = Path(__file__).resolve().parents[1]
if not (RAIZ / "build/weps/w3.npz").exists():
    pytest.skip("pacote do WEPS não importado", allow_module_level=True)
ANOS = (2026, 2027)


def _rodar(pasta, dados=None):
    for p in ("config", "contratos"):
        shutil.copytree(RAIZ / p, pasta / p)
    (pasta / "dados").symlink_to(RAIZ / "dados")
    (pasta / "build/weps").mkdir(parents=True)
    for arq in (RAIZ / "build/weps").iterdir():
        if not (dados and arq.name == "w3.npz"):
            (pasta / "build/weps" / arq.name).symlink_to(arq)
    if dados:
        np.savez(pasta / "build/weps/w3.npz", **dados)
    cfg = yaml.safe_load((pasta / "config/rodadas/nems_weps.yaml").read_text("utf-8"))
    cfg["anos"]["fim"] = ANOS[-1]
    (pasta / "config/rodadas/t.yaml").write_text(yaml.safe_dump(cfg, allow_unicode=True))
    saida = Rodada("config/rodadas/t.yaml", pasta).executar(pasta / "saida", trilha=False)
    assert pd.read_parquet(saida / "convergencia.parquet").convergiu.all()
    e = pd.read_parquet(saida / "estado.parquet")
    return e.set_index(["variavel", "regiao", "setor", "ano"]).valor


@pytest.fixture(scope="module")
def rodada(tmp_path_factory):
    return _rodar(tmp_path_factory.mktemp("normal"))


def test_o_mundo_e_a_soma_das_16_regioes(rodada):
    for v, setores in mundo.GRANDEZAS.items():
        for s in setores:
            for a in ANOS:
                soma = sum(rodada[v, r, s, a] for r in REGIOES)
                assert rodada[v, "MUNDO", s, a] == pytest.approx(soma), (v, s)


def test_o_brasil_da_eia_nao_entra_em_nenhuma_soma(rodada, tmp_path):
    """Dobra o Brasil do IEO2023: nada muda, a não ser o nível do PIB, que é dele em 2025."""
    with np.load(RAIZ / "build/weps/w3.npz") as z:
        dados = {k: z[k].copy() for k in z.files}
    b = REGIOES.index("BRZ")
    for caso in ("R", "HP", "LP"):
        for k in ("consumo", "geracao", "carvao", "emissoes"):
            if k == "carvao":  # os exportadores vendem o que o Brasil dobrado compra a mais
                x = dados[f"{caso}_carvao"].astype(float)
                mais = x[2, b] * x[3] / x[3].sum(0)
                x[1] += mais
                x[3] += mais
                dados[f"{caso}_carvao"] = x
            dados[f"{caso}_{k}"][..., b, :] *= 2
    outra = _rodar(tmp_path, dados)
    for v in set(mundo.GRANDEZAS) - {"weps_mundo_pib"}:
        assert np.allclose(outra[v], rodada[v], rtol=2e-3, atol=0.5), v


def test_brasil_fecha_por_fonte_e_por_setor(rodada):
    """Fontes primárias mais eletricidade = energia entregue; a geração cobre consumo e perdas."""
    cal = yaml.safe_load(
        (RAIZ / "dados/parametros/calibracao_regiao_brasil.yaml").read_text("utf-8")
    )["eletricidade"]
    for a in ANOS:
        x = {v: rodada[v, "BRZ"].xs(a, level="ano") for v in mundo.GRANDEZAS}
        el = x["weps_mundo_eletricidade"].sum()
        entregue = x["weps_mundo_setor"].sum()
        assert x["weps_mundo_consumo"].sum() + el * mundo.TWH == pytest.approx(entregue, rel=1e-3)
        assert abs(x["weps_mundo_setor"]["mundo_nao_especificado"]) < 1
        ger = x["weps_mundo_geracao"].sum() + cal["importacao_twh"] - cal["exportacao_twh"]
        assert ger == pytest.approx(el * (1 + cal["perdas_por_consumo"]), rel=1e-6)
        # a energia de cada setor sai do mesmo NEMS-BR
        assert x["weps_mundo_setor"].min() > -1


def test_o_mesmo_petroleo_e_gas_do_wham(rodada):
    from weps.w3 import PRODUTOS

    for a in ANOS:
        wham = sum(
            rodada["weps_wham_demanda", "BRZ", p, a] * k
            for p, (_, k) in PRODUTOS.items()
            if p not in ("natgas", "petcoke_mktd")
        )
        bio = sum(
            rodada["transporte_consumo", "BR", c, a]
            for c in ("etanol_anidro", "etanol_hidratado", "biodiesel")
        )
        resto = rodada["weps_mundo_consumo", "BRZ", "mundo_liquidos", a] - wham
        assert 0 < resto - bio * 0.0396832 * 1.05 < 500  # coque e gás de refinaria
        gas = rodada["weps_wham_demanda", "BRZ", "natgas", a] * PRODUTOS["natgas"][1]
        assert 200 < rodada["weps_mundo_consumo", "BRZ", "mundo_gas", a] - gas < 400  # plataformas


def test_comercio_de_carvao_fecha_e_responde_ao_brasil(rodada):
    base = mundo.Pronto(RAIZ).ano(2030, "HP", 0.0)["carvao"]
    b = REGIOES.index("BRZ")
    novo = mundo.trocar_brasil_no_carvao(base, base[2, b] + 10)
    assert (novo[3] - base[3]).sum() == pytest.approx(10)
    assert (novo[1] - base[1]).sum() == pytest.approx(10)
    for a in ANOS:
        t = rodada["weps_mundo_carvao", "MUNDO"].xs(a, level="ano")
        assert t["mundo_imp"] == pytest.approx(t["mundo_exp"], rel=1e-5)


def test_eletricidade_e_calor_nao_contam_duas_vezes():
    fontes = [f for g in mundo.FONTES_PRIMARIAS.values() for f in g]
    assert len(fontes) == len(set(fontes))
    assert set(C) - set(fontes) == {"el", "ht", "hy"}
    assert sorted(s for g in mundo.GRUPOS_SETOR.values() for s in g) == sorted(S)


def test_eua_na_mesma_convencao_das_outras_regioes():
    """Fonte sem combustível entra pelo que uma térmica gastaria, também com o AEO2026."""
    from weps.w3 import EUA, W3

    m = W3(RAIZ)
    for a in range(2022, 2028):
        m.resolver(a, "HP", 0.0)
    x = m.balanco(2027)
    for f, i in (("he", 6), ("wn", 7)):
        assert x["consumo"][C[f], S["pg"], EUA] / x["geracao"][i, EUA] > 7
