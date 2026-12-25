"""Fronteira do Brasil entre o NEMS-BR e o WEPS (config/fronteira_brasil.yaml).

O teste das parcelas mexe nos dados da América do Sul e Central e vê o que muda no Brasil. Precisa
do pacote público do WEPS e é pulado sem ele; a conferência da tabela não precisa.
"""

import types
from pathlib import Path

import pandas as pd
import pytest
import yaml

from weps import fronteira, restart, wham_dados

RAIZ = Path(__file__).resolve().parents[1]
RESTART = RAIZ / "build/weps/ieo2023/Inputs/Restart_final_R.hdf5"
FRONTEIRA = fronteira.ler(RAIZ)
com_pacote = pytest.mark.skipif(not RESTART.exists(), reason="pacote do WEPS não importado")
VIZINHAS = {"CSA", "sup_CSA_VEN", "sup_CSA_nOPEC", "ref_CSA", "dem_CSA"}


def _variaveis() -> dict[str, dict]:
    out = {}
    for arq in (RAIZ / "config").glob("variaveis_*.yaml"):
        out |= yaml.safe_load(arq.read_text("utf-8"))["variaveis"]
    return out


def test_toda_variavel_mundial_tem_definicao():
    """Variável nova da trilha WEPS tem de entrar na tabela."""
    variaveis = _variaveis()
    na_tabela = {v for i in FRONTEIRA["itens"].values() for v in i["variaveis_weps"]}
    na_tabela |= set(FRONTEIRA["fora"])
    assert {v for v in variaveis if v.startswith("weps_")} == na_tabela
    for nome, i in FRONTEIRA["itens"].items():
        assert i["definicao"] and i["tratamento"] and i["unidade"], nome
        assert i["ligacao"] in ("igual", "diferenca", "separado", "sem_modulo"), nome
        if i["ligacao"] in ("igual", "diferenca"):
            assert i["nems"] and i["weps"], nome
        for t in [*i.get("nems", []), *i.get("weps", [])]:
            assert t["variavel"] in variaveis, nome


def test_brasil_e_regiao_propria_nas_variaveis():
    for nome, v in _variaveis().items():
        regioes = v.get("regioes") or []
        if nome.startswith("weps_") and any(str(r).startswith("CSA") for r in regioes):
            assert "BRZ" in regioes, nome


def test_reconhece_uma_parcela():
    anos = range(2022, 2051)
    csa = pd.Series([100 + (a % 7) * 3 for a in anos], index=anos, dtype=float)
    assert fronteira.sai_de_parcela(csa * 0.4, csa)
    propria = csa * 0.4 + pd.Series([a % 5 for a in anos], index=anos)
    assert not fronteira.sai_de_parcela(propria, csa)
    constante = pd.Series(1.0, index=anos)
    assert not fronteira.sai_de_parcela(constante * 0.4, constante)


@com_pacote
def test_parcelas_no_ieo2023():
    assert fronteira.parcelas_no_restart(RESTART) == set(FRONTEIRA["parcelas"]["restart"])


@com_pacote
def test_restart_responde_a_todos_os_itens():
    eia = fronteira.da_eia(FRONTEIRA, RESTART)
    assert set(eia) == {k for k, i in FRONTEIRA["itens"].items() if "eia" in i}
    assert eia["petroleo_producao"][2026] == pytest.approx(3.449, abs=0.01)


def _so_do_brasil(chave) -> bool:
    partes = chave if isinstance(chave, tuple) else (chave,)
    return any("BRZ" in str(p) for p in partes)


@com_pacote
def test_parcelas_no_wham(monkeypatch):
    """Aumenta em 10% os dados dos vizinhos; no Brasil, só muda o que está na lista."""
    antes = wham_dados.carregar(RAIZ)
    mapa = wham_dados.ler_tabela(
        RAIZ / "build/weps/ieo2023/Source/models/WHAM/data/other/region_map.txt"
    )
    paises = set(mapa[mapa.r1.isin(VIZINHAS)].n1) - {"BRA"}
    original = wham_dados.ler_tabela

    def ler_tabela(arquivo):
        t = original(arquivo)
        # tarifas da chegada e da saída valem para a rota inteira, e não são parcela
        if arquivo.name in ("lique_cost.txt", "regas_cost.txt"):
            return t
        col = t.columns[-1]
        if not pd.api.types.is_numeric_dtype(t[col]):
            return t
        textos = t.astype(str)
        vizinho = textos.isin(VIZINHAS | paises).any(axis=1)
        brasil = textos.isin({"BRA", "sup_BRZ", "dem_BRZ", "ref_BRZ"}).any(axis=1)
        return t.assign(**{col: t[col].where(~(vizinho & ~brasil), t[col] * 1.1)})

    def read_excel(arquivo, *a, **k):
        t = pd.read_excel(arquivo, *a, **k)
        if "expansion_volume" in t:
            maior = t.expansion_volume * 1.1
            t = t.assign(expansion_volume=t.expansion_volume.where(t.r_f != "CSA", maior))
        return t

    falso = types.SimpleNamespace(**{k: getattr(pd, k) for k in dir(pd) if k[0] != "_"})
    falso.read_excel = read_excel
    monkeypatch.setattr(wham_dados, "ler_tabela", ler_tabela)
    monkeypatch.setattr(wham_dados, "pd", falso)
    depois = wham_dados.carregar(RAIZ)

    mudou = set()
    for nome, v in vars(antes).items():
        if not isinstance(v, dict):
            continue
        w = getattr(depois, nome)
        for k in v:
            if _so_do_brasil(k) and v[k] != w[k]:
                mudou.add("frete_vizinhos" if nome == "arcos" else nome)
        for k, x in v.items():  # tabelas de tabelas, como as perdas
            if isinstance(x, dict) and any(_so_do_brasil(j) and x[j] != w[k][j] for j in x):
                mudou.add(nome)
    assert antes.capacidade_unidade != depois.capacidade_unidade
    assert mudou == set(FRONTEIRA["parcelas"]["wham"])


@com_pacote
def test_parcelas_nos_edificios(monkeypatch):
    original = pd.HDFStore

    class Mexido(original):
        def __getitem__(self, k):
            x = super().__getitem__(k)
            if "mg" in k and "CSA" in x.index:  # muda a participação do comércio
                x = x.copy()
                x.loc["CSA"] *= 1.1 if k.endswith("cm") else 1.0
            elif "CSA" in x.index:
                x = x.copy()
                x.loc["CSA"] *= 1.1
            return x

    achadas = set()
    for sec in restart.SETORES_EDIFICIOS:
        antes = restart.historico_edificios(RESTART, sec, 2021)
        with monkeypatch.context() as m:
            m.setattr(restart.pd, "HDFStore", Mexido)
            depois = restart.historico_edificios(RESTART, sec, 2021)
        achadas |= {f for f in antes if antes[f]["BRZ"] != depois[f]["BRZ"]}
    assert achadas == set(FRONTEIRA["parcelas"]["edificios"])
