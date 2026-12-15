"""Base Brasil e portão da fase 0: o BEN sai do barramento igual ao arquivo da EPE."""

import io
from pathlib import Path

import pandas as pd
import pytest

from nemsbr.dados import anp, ben
from nucleo import Registro
from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
BEN = RAIZ / "dados" / "base" / "ben" / "ben_consolidado.parquet"


@pytest.fixture(scope="module")
def ben_original() -> pd.DataFrame:
    return pd.read_parquet(BEN)


def test_portao_fase0_ben_refeito_a_partir_do_barramento(ben_original, tmp_path):
    pasta = Rodada("config/rodadas/fase0_ben.yaml", RAIZ).executar(tmp_path / "rodada")
    conv = pd.read_parquet(pasta / "convergencia.parquet")
    assert conv["convergiu"].all()
    assert (conv["ano"].min(), conv["ano"].max()) == (1970, 2025)

    refeito = ben.de_barramento(pd.read_parquet(pasta / "estado.parquet"))
    chaves = ["ano", "fonte_id", "conta_id"]
    junto = ben_original[chaves + ["valor"]].merge(
        refeito, on=chaves, how="outer", suffixes=("_epe", "_barramento"), indicator=True
    )
    assert (junto["_merge"] == "both").all(), "faltam ou sobram células no barramento"
    assert (junto["valor_epe"] == junto["valor_barramento"]).all()

    falhas = ben.checar_identidades(refeito)
    assert falhas["excecao_conhecida"].all(), falhas[~falhas["excecao_conhecida"]]


def test_identidades_do_ben_fecham_exceto_as_conhecidas(ben_original):
    falhas = ben.checar_identidades(ben_original)
    assert falhas["excecao_conhecida"].all()
    # as exceções são só as do alcatrão de 1970-1972, que já vêm assim no arquivo da EPE
    assert set(falhas["ano"]) <= {1970, 1971, 1972}


def test_ben_tem_a_grade_completa(ben_original):
    n_anos = ben_original["ano"].nunique()
    n_fontes = ben_original["fonte_id"].nunique()
    n_contas = ben_original["conta_id"].nunique()
    assert (n_anos, n_fontes, n_contas) == (56, 28, 47)
    assert len(ben_original) == n_anos * n_fontes * n_contas
    assert "gas_de_coqueria" not in set(ben_original["fonte_id"])  # sinônimo de 2004 unificado


def test_registro_inclui_a_base(registro):
    assert registro.variavel("ben_petroleo").unidade == "10³ tep"
    assert "refinarias_de_petroleo" in registro.variavel("ben_petroleo").setores
    assert "petroleo_exportacao" in registro.variavel("anp_comercio_volume").setores
    assert registro.variavel("brent_historico").regioes == frozenset({"MUNDO"})


def test_slug():
    assert ben.slug("ÁLCOOL ETÍLICO ANIDRO E HIDRATADO") == "alcool_etilico_anidro_e_hidratado"
    assert ben.slug("  TRANSPORTES - TOTAL  ") == "transportes_total"


def _csv_anp(meses: list[str]) -> bytes:
    linhas = ["ANO;MÊS;PRODUTO;OPERAÇÃO COMERCIAL;IMPORTADO / EXPORTADO;DISPÊNDIO / RECEITA"]
    for m in meses:
        linhas.append(f"2024;{m};PETRÓLEO;EXPORTAÇÃO;1000,5;62898,11")
        linhas.append(f"2025;{m};PETRÓLEO;EXPORTAÇÃO;1000;62898,11")
    return ("﻿" + "\r\n".join(linhas)).encode("utf-8")


def test_anp_converte_para_mil_bbl_dia_e_preco_implicito():
    meses = ["JAN", "FEV", "MAR", "ABR", "MAI", "JUN", "JUL", "AGO", "SET", "OUT", "NOV", "DEZ"]
    mensal = anp.ler_csv(_csv_anp(meses))
    a = anp.anual(mensal)
    linha = a[a["ano"] == 2025].iloc[0]
    assert linha["operacao"] == "exportacao"
    assert linha["mil_bbl_dia"] == pytest.approx(12 * 1000 * anp.BBL_POR_M3 / 365 / 1000)
    assert linha["usd_por_bbl"] == pytest.approx(62898.11 / (1000 * anp.BBL_POR_M3))
    # 2024 é bissexto: divide por 366
    l24 = a[a["ano"] == 2024].iloc[0]
    assert l24["mil_bbl_dia"] == pytest.approx(12 * 1000.5 * anp.BBL_POR_M3 / 366 / 1000)


def test_anp_descarta_ano_incompleto():
    mensal = anp.ler_csv(_csv_anp(["JAN", "FEV"]))
    assert anp.anual(mensal).empty


def test_anp_no_barramento(registro):
    a = pd.read_parquet(RAIZ / "dados" / "base" / "anp" / "comercio_exterior_anual.parquet")
    b = anp.para_barramento(a)
    for var, grupo in b.groupby("variavel"):
        assert set(grupo["setor"]) <= registro.variavel(var).setores
    assert b["valor"].notna().all()


def test_ler_csv_aceita_bom_e_virgula_decimal():
    df = anp.ler_csv(io.BytesIO(_csv_anp(["JAN"])).getvalue())
    assert df["volume_m3"].iloc[0] == pytest.approx(1000.5)
    assert list(df.columns) == anp.COLUNAS


def test_registro_recusa_variavel_duplicada(tmp_path):
    for nome in ["dimensoes.yaml", "dimensoes_base.yaml"]:
        (tmp_path / nome).write_text("regioes: {BR: Brasil}\nsetores: {total: t}\n")
    spec = "variaveis:\n  x: {descricao: d, unidade: u, regioes: [BR], setores: [total]}\n"
    (tmp_path / "variaveis.yaml").write_text(spec)
    (tmp_path / "variaveis_extra.yaml").write_text(spec)
    with pytest.raises(ValueError, match="mais de um arquivo"):
        Registro.carregar(tmp_path)
