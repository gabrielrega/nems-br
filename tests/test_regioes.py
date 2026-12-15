import pandas as pd
import pytest

from nucleo import regioes


def test_cada_uf_tem_uma_macrorregiao_e_um_subsistema(registro):
    t = regioes.tabela_uf(registro)
    assert len(t) == 27
    assert set(t["ibge"]) == {"N", "NE", "CO", "SE", "S"}
    assert set(t["sin"]) == {"SIN_N", "SIN_NE", "SIN_SECO", "SIN_S"}
    assert t.groupby("ibge").size().to_dict() == {"CO": 4, "N": 7, "NE": 9, "S": 3, "SE": 4}
    for uf in t["uf"]:
        assert uf in registro.regioes


def test_incidencia_mostra_subsistemas_que_cruzam_macrorregioes(registro):
    inc = regioes.incidencia(registro)
    assert inc.to_numpy().sum() == 27
    assert inc.loc["SIN_S", "S"] == 3 and inc.loc["SIN_S"].sum() == 3
    # O Maranhão (Nordeste) fica no subsistema Norte.
    assert inc.loc["SIN_N", "NE"] >= 1


def _por_uf(registro, valor=1.0):
    ufs = regioes.tabela_uf(registro)["uf"]
    return pd.DataFrame(
        {"variavel": "x", "regiao": ufs, "setor": "total", "ano": 2025, "valor": valor}
    )


def test_agregar_conserva_o_total(registro):
    df = _por_uf(registro)
    for para in ["ibge", "sin"]:
        out = regioes.agregar(df, registro, para)
        assert out["valor"].sum() == pytest.approx(27)
    assert regioes.agregar(df, registro, "ibge").set_index("regiao").loc["NE", "valor"] == 9


def test_agregar_recusa_regiao_que_nao_e_uf(registro):
    df = pd.DataFrame(
        {"variavel": ["x"], "regiao": ["SE"], "setor": ["total"], "ano": [2025], "valor": [1.0]}
    )
    with pytest.raises(ValueError, match="não são UF"):
        regioes.agregar(df, registro, "sin")


def test_converter_sin_para_ibge_conserva_o_total_e_usa_o_peso(registro):
    t = regioes.tabela_uf(registro)
    peso = pd.Series(1.0, index=t["uf"])
    peso["UF_MA"] = 0.0  # sem peso no Maranhão: nada do subsistema Norte vai para o Nordeste
    sin = pd.DataFrame(
        {
            "variavel": "x",
            "regiao": ["SIN_N", "SIN_NE", "SIN_SECO", "SIN_S"],
            "setor": "total",
            "ano": 2025,
            "valor": [10.0, 20.0, 30.0, 40.0],
        }
    )
    out = regioes.converter(sin, registro, "sin", "ibge", peso).set_index("regiao")["valor"]
    assert out.sum() == pytest.approx(100.0)
    assert out["S"] == pytest.approx(40.0)
    ne_do_sin_ne = 20.0
    assert out["NE"] == pytest.approx(ne_do_sin_ne)


def test_converter_exige_peso_para_todas_as_ufs(registro):
    sin = pd.DataFrame(
        {"variavel": ["x"], "regiao": ["SIN_S"], "setor": ["total"], "ano": [2025], "valor": [1.0]}
    )
    with pytest.raises(ValueError, match="sem as UFs"):
        regioes.converter(sin, registro, "sin", "ibge", pd.Series({"UF_PR": 1.0}))
