"""O PDE é comparação, e não alvo: nenhum número dele entra no resultado da fase 5.

`dados/parametros/origem_pde.yaml` (scripts/auditar_pde.py) lista os números que vêm do PDE entre os
arquivos que a fase 5 lê. Eles estão ali porque as fases 1 a 4 usam os mesmos arquivos. O teste os
estraga e confere que a rodada não muda."""

import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

from nucleo.rodada import Rodada

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from auditar_pde import CALIBRACOES, arquivos  # noqa: E402

RODADA = "config/rodadas/fase5.yaml"
ORIGEM = yaml.safe_load((RAIZ / "dados/parametros/origem_pde.yaml").read_text("utf-8"))
# scripts que não podem abrir o PDE, nem para comparar
LIMPOS = (
    "calibrar_cambio",
    "calibrar_carbono",
    "calibrar_emissoes",
    "calibrar_etanol",
    "calibrar_expansao",
    "calibrar_gas_fase5",
    "calibrar_macro",
    "calibrar_refino_fase5",
    "calibrar_reservas",
    "calibrar_volta_pib",
    "contratadas",
    "custos_fontes",
    "potencia",
)


def _copia(pasta):
    for nome in ("config", "contratos", "dados"):
        shutil.copytree(RAIZ / nome, pasta / nome)
    return pasta


def _rodar(raiz):
    pasta = Rodada(RODADA, raiz).executar(raiz / "saidas")
    e = pd.read_parquet(pasta / "estado.parquet")
    return e.set_index(["variavel", "regiao", "setor", "ano"]).valor.sort_index()


def _estragar_yaml(caminho: Path, chaves: list[str]) -> None:
    d = yaml.safe_load(caminho.read_text("utf-8"))
    for i, chave in enumerate(chaves):
        x, partes = d, chave.split("/")
        for j, p in enumerate(partes):
            k = int(p) if isinstance(x, list) or (p.isdigit() and int(p) in x) else p
            if j == len(partes) - 1:
                x[k] = 2.0 * x[k] + 1 + i  # longe do valor certo
            else:
                x = x[k]
    caminho.write_text(yaml.safe_dump(d, allow_unicode=True, sort_keys=False), "utf-8")


def _estragar_espelho(caminho: Path, chaves: list[str]) -> None:
    d = pd.read_parquet(caminho)
    nomes = d.variavel + "/" + d.regiao + "/" + d.setor + "/" + d.ano.astype(str)
    assert nomes.isin(chaves).sum() == len(chaves)
    d.loc[nomes.isin(chaves), "valor"] = d.valor * 2 + 1
    d.to_parquet(caminho, index=False)


def test_numeros_do_pde_nao_mudam_a_fase5(tmp_path_factory):
    raiz = _copia(tmp_path_factory.mktemp("pde"))
    antes = _rodar(raiz)
    assert ORIGEM
    for nome, chaves in ORIGEM.items():
        if nome.endswith(".parquet"):
            _estragar_espelho(raiz / nome, chaves)
        else:
            _estragar_yaml(raiz / nome, chaves)
    depois = _rodar(raiz)
    assert antes.index.equals(depois.index)
    antes, depois = (x.drop("pib_referencia") for x in (antes, depois))  # só no cenário alto
    difere = (antes - depois).abs() > 1e-6 * antes.abs() + 1e-9
    assert not difere.any(), sorted({k[0] for k in antes.index[difere]})


def test_lista_do_pde_esta_em_dia():
    """Arquivo novo na fase 5 com nome que a lista não conhece pede uma nova auditoria."""
    lidos = arquivos(RAIZ / RODADA)
    assert set(ORIGEM) <= set(lidos)
    texto = "\n".join((RAIZ / f"scripts/{s}.py").read_text("utf-8") for s in CALIBRACOES)
    # precos_referencia vem da própria rodada; o IEM, da EIA e do câmbio
    fora = {
        "precos_referencia_fase5.parquet",
        "pivo_macro_fase5.parquet",
        "iem_br.yaml",
        "iem_eia_aeo2025.yaml",
        "hidrogenio_ccs.yaml",  # escrito à mão, com as fontes no arquivo
    }
    for nome in lidos:
        arq = Path(nome).name
        if arq in fora or arq.startswith(("gas_", "potencia_hidro_")):
            continue
        assert arq in texto, f"{arq}: ponha quem o gera em CALIBRACOES e rode auditar_pde.py"


@pytest.mark.parametrize("script", LIMPOS)
def test_calibracao_nao_abre_o_pde(script):
    texto = (RAIZ / f"scripts/{script}.py").read_text("utf-8")
    for fonte in ("pde2035", "pde_relatorio", "pde_cadernos", "pde_edicoes", "_figura("):
        assert fonte not in texto, fonte


def test_padrao_da_rodada_nao_escolhe_cenario_do_pde():
    e = yaml.safe_load((RAIZ / RODADA).read_text("utf-8"))["entradas"]
    assert e["cenario_pib"] != "alto"
    assert e["ferrovia"] != "pde"
