"""Leitor do restart do WEPS, testado com um arquivo sintético no mesmo formato.

O restart real (Restart_final_R.hdf5, 80 MB) não fica no repositório. Se a variável de
ambiente WEPS_RESTART apontar para ele, o último teste confere a leitura do Brent.
"""

import os

import pandas as pd
import pytest

pytest.importorskip("tables")

from weps.restart import RestartWEPS  # noqa: E402


@pytest.fixture
def restart(tmp_path):
    caminho = tmp_path / "restart.hdf5"
    anos = list(range(2001, 2006))
    with pd.HDFStore(caminho, mode="w") as st:
        st.put(
            "_variablelisting",
            pd.DataFrame(
                {"location": ["onedim", "twodim"], "units": ["$/bbl", "MMb/d"]},
                index=pd.Index(["wptpprc", "svhcrude"], name="var"),
            ),
        )
        st.put("wptpprc", pd.DataFrame({"val": [60.0, 61, 62, 63, 64]}, index=anos))
        st.put("svhcrude", pd.DataFrame([[1.0] * 5, [2.0] * 5], index=["BRZ", "USA"], columns=anos))
        st.put("svhcrude_subtype/LTO", pd.DataFrame([[0.5] * 5], index=["USA"], columns=anos))
    with RestartWEPS(caminho) as r:
        yield r


def test_lista_variaveis_e_subtipos(restart):
    assert restart.variaveis() == ["svhcrude", "wptpprc"]
    assert restart.subtipos("svhcrude") == ["LTO"]


def test_serie_no_tempo_vai_para_mundo(restart):
    b = restart.para_barramento("wptpprc")
    assert set(b["regiao"]) == {"MUNDO"}
    assert b.loc[b["ano"] == 2005, "valor"].item() == 64
    assert b["variavel"].iloc[0] == "weps_wptpprc"


def test_regioes_por_ano_e_subtipo_como_setor(restart):
    b = restart.para_barramento("svhcrude")
    assert len(b) == 10
    assert b[(b["regiao"] == "BRZ") & (b["ano"] == 2003)]["valor"].item() == 1.0
    s = restart.para_barramento("svhcrude", "LTO")
    assert set(s["setor"]) == {"lto"}


@pytest.mark.skipif(not os.environ.get("WEPS_RESTART"), reason="restart real não disponível")
def test_restart_real_tem_brent():
    with RestartWEPS(os.environ["WEPS_RESTART"]) as r:
        b = r.para_barramento("wptpprc")
        assert b["valor"].max() > 0
        assert "BRA" in set(r.ler("svhcrude").index)  # produção de petróleo por país
