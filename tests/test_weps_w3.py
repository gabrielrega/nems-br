"""W3: a demanda do resto do mundo calculada, com uma chave só."""

from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
if not (RAIZ / "build/weps/w3.npz").exists():
    pytest.skip("precisa do pacote do WEPS (scripts/weps_importar.py)", allow_module_level=True)

from weps import REGIOES  # noqa: E402
from weps.transportes import INICIO, TOMADA  # noqa: E402
from weps.w3 import BRASIL, CENARIOS, EUA, PRODUTOS, W3, C, S, criar, metas  # noqa: E402
from weps.w3_portao import comparar  # noqa: E402


def rodar(ate: int = 2050, **k) -> W3:
    w = W3(RAIZ, **k)
    for a in range(2022, ate + 1):
        w.resolver(a, "HP", 0.0)
    return w


@pytest.fixture(scope="module")
def sem_hipotese():
    return rodar()


def test_desligada_nao_existe_e_hipotese_sem_ela_e_erro():
    assert criar(RAIZ, {}) is None
    assert criar(RAIZ, {"w3": "desligada", "eletricos_mundo": "eia", "pib_mundo": 0}) is None
    for k, v in (
        ("eletricos_mundo", "politicas_atuais"),
        ("pib_mundo", 1),
        ("eua_mundo", "sem_regras"),
    ):
        with pytest.raises(ValueError, match=f"{k}.*w3: ligada"):
            criar(RAIZ, {k: v})
    with pytest.raises(ValueError, match="w3 deve ser"):
        criar(RAIZ, {"w3": "metade"})
    with pytest.raises(ValueError, match="eletricos_mundo"):
        criar(RAIZ, {"w3": "ligada", "eletricos_mundo": "muitos"})


def test_sem_hipotese_so_os_eua_mudam(sem_hipotese):
    for ano in (2024, 2030, 2050):
        d = sem_hipotese.demanda(ano, "HP", 0.0)
        assert all(abs(v) < 1e-6 for (r, _), v in d.items() if r != "USA")
        eua = [abs(d["USA", p]) for p in PRODUTOS]
        assert max(eua) < 1e-6 if ano < 2025 else max(eua) > 0.1


def test_emissoes_batem_com_as_publicadas(sem_hipotese):
    """Fora os EUA, a conta com os fatores da EIA refaz o CO2 do IEO2023."""
    for ano in (2030, 2050):
        calc = np.delete(sem_hipotese.feitos[ano][1].emissoes, [EUA], -1).sum()
        pub = np.delete(sem_hipotese.dados["R_emissoes"][..., ano - 2021], [EUA], -1).sum()
        assert calc == pytest.approx(pub, rel=1e-6)


def test_modulos_respondem_como_nos_casos_da_eia():
    """PIB alto e baixo e petróleo caro e barato: a variação do total fora os EUA e o Brasil."""
    t = comparar(RAIZ).set_index(["modulo", "caso", "ano"])
    erro = (t.calculado - t.publicado).abs()
    for modulo in ("edifícios", "indústria", "transportes"):
        assert erro[modulo].max() < 0.01, modulo
    fora_da_conta = erro[erro.index.get_level_values("caso").isin(["HP", "LP"])]
    assert fora_da_conta.max() < 0.02
    assert erro.max() < 0.08


def test_metas_de_eletricos_sao_atingidas():
    w = rodar(2035, eletricos="politicas_declaradas")
    alvo = metas(RAIZ / CENARIOS, "politicas_declaradas")
    for ano, r in ((2025, "CHI"), (2030, "OAS"), (2035, "EUR")):
        i, k = ano - INICIO, REGIOES.index(r)
        assert w.tr_com.parte_venda_tec[i, k, 0, TOMADA].sum() == pytest.approx(alvo[i, k])
    # número que não entrou na conta: cerca de metade das vendas mundiais em 2035 (AIE)
    v = w.tr_com.venda_tec[2035 - INICIO, :, 0]
    assert 0.45 < v[:, TOMADA].sum() / v.sum() < 0.55


def test_mais_eletricos_pedem_mais_usina(sem_hipotese):
    w = rodar(2040, eletricos="politicas_declaradas")
    a, b = w.feitos[2040][1], sem_hipotese.feitos[2040][1]
    k = REGIOES.index("CHI")
    finais = [S[s] for s in ("rs", "cm", "in", "tr", "un")]
    mais_carga = (a.consumo - b.consumo)[C["el"], finais, k].sum() / 3.412
    mais_geracao = (a.geracao - b.geracao)[:, k].sum()
    assert mais_carga > 0
    assert 0.95 * mais_carga < mais_geracao < 1.3 * mais_carga  # com as perdas da rede
    assert (a.consumo - b.consumo)[C["mg"], S["tr"], k] < 0


def test_carvao_fecha_e_brasil_nao_muda():
    w = rodar(2040, pib=1.0)
    a = w.feitos[2040][1]
    cons, prod, imp, exp = a.carvao
    assert cons.sum() == pytest.approx(prod.sum(), rel=1e-6)
    assert imp.sum() == pytest.approx(exp.sum(), rel=1e-6)
    assert np.allclose(a.consumo[..., BRASIL], a.base[..., BRASIL])
    assert ("BRZ", "gasoline") not in w.demanda(2040, "HP", 0.0)


def test_refazer_o_ano_nao_muda_o_passado():
    w = rodar(2028, eletricos="politicas_atuais", pib=0.5)
    antes = w.demanda(2028, "HP", 0.0)
    assert w.demanda(2028, "LP", 0.6) != antes
    depois = w.demanda(2028, "HP", 0.0)
    assert all(depois[k] == pytest.approx(v, abs=1e-9) for k, v in antes.items())


def test_sem_as_regras_os_eua_gastam_mais_gasolina(sem_hipotese):
    livre = rodar(eua="sem_regras")
    a = livre.demanda(2050, "HP", 0.0)["USA", "gasoline"]
    assert a > sem_hipotese.demanda(2050, "HP", 0.0)["USA", "gasoline"] + 1.0
