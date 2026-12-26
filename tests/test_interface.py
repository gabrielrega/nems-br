"""Interface: entradas, catálogo, indicadores, fila e a montagem das telas."""

import json
import subprocess
import sys
import time

import pandas as pd
import pytest
import yaml
from conftest import RAIZ, montar_raiz

from interface import catalogo
from interface.entradas import (
    COMPARACOES,
    CONFIG_PADRAO,
    ENTRADAS,
    configs_por_grupo,
    mudancas,
    nome_automatico,
    normalizar,
    opcoes,
    padroes,
)
from interface.explorar import rotulo_setor, tema_de
from interface.fila import Fila, Item
from interface.formato import casas
from interface.graficos import grafico, serie
from interface.indicadores import (
    GRAFICOS,
    HISTORICO,
    INDICADORES,
    TEMAS,
    Dados,
    Medida,
    diferenca,
    fonte_observado,
)
from nucleo import Registro, execucao
from nucleo.rodada import Rodada

MVP = "config/rodadas/mvp_fase1.yaml"


# --- entradas -----------------------------------------------------------------------
def test_todas_as_entradas_do_modelo_completo_estao_cadastradas():
    base = padroes(RAIZ, CONFIG_PADRAO)
    assert set(base) <= set(ENTRADAS)
    for k, v in base.items():
        ops = opcoes(RAIZ, k, v)
        assert v in ops if ops else ENTRADAS[k].numero, k


def test_o_modelo_aceita_todas_as_opcoes_da_tela():
    base = padroes(RAIZ, CONFIG_PADRAO)
    for k, v in base.items():
        for op in opcoes(RAIZ, k, v):
            Rodada(CONFIG_PADRAO, RAIZ, {k: op})  # os módulos validam a entrada ao nascer


def test_comparacoes_prontas_usam_opcoes_que_existem():
    base = padroes(RAIZ, CONFIG_PADRAO)
    for c in COMPARACOES:
        assert c.valores[0] == base[c.entrada]
        assert set(c.valores) <= set(opcoes(RAIZ, c.entrada, base[c.entrada]))


def test_nome_automatico_diz_o_que_muda():
    base = padroes(RAIZ, CONFIG_PADRAO)
    nome = lambda **e: nome_automatico(RAIZ, CONFIG_PADRAO, {**base, **e})  # noqa: E731
    assert nome() == "Referência"
    assert nome(pib_delta="0.0") == "Referência"  # 0 e 0.0 são o mesmo
    assert nome(cenario_carbono="aie_nze") == "Carbono AIE NZE"
    assert nome(cenario_carbono="50") == "Carbono US$ 50/t"
    assert nome(cenario_brent="alto", pib_delta="1") == "Brent alto, PIB +1 p.p. ao ano"
    assert nome(pib_delta="-0.5") == "PIB −0,5 p.p. ao ano"
    assert mudancas({**base, "hidrologia": "0.8"}, base) == {"hidrologia": "0.8"}
    assert normalizar(1) == normalizar("1.0") == "1"


def test_configs_do_weps_so_com_o_pacote(raiz_tmp):
    todas = [c for g in configs_por_grupo(raiz_tmp).values() for c in g]
    assert CONFIG_PADRAO == todas[0] and not any("weps" in c for c in todas)
    assert len(todas) == len(
        [p for p in (RAIZ / "config/rodadas").glob("*.yaml") if "weps" not in p.stem]
    )


# --- indicadores --------------------------------------------------------------------
def test_medidas_usam_series_do_registro():
    reg = Registro.carregar(RAIZ / "config")
    medidas = [i.medida for i in INDICADORES] + [m for g in GRAFICOS for _, m in g.partes]
    for m in medidas:
        for v, s in (*m.termos, *m.sobre):
            assert s in reg.variaveis[v].setores, (v, s)
    assert {i.tema for i in INDICADORES} <= set(TEMAS)
    assert {g.tema for g in GRAFICOS} == set(TEMAS)
    assert len({g.id for g in GRAFICOS}) == len(GRAFICOS)
    assert all(len(g.partes) <= 8 for g in GRAFICOS)  # tem de caber nas cores


def test_medir_soma_divide_e_ignora_regioes():
    linhas = [("a", "BR", "x", 1.0), ("a", "BR", "y", 3.0), ("a", "NE", "x", 99.0)]
    df = pd.DataFrame(
        [(v, r, s, ano, val * k) for k, ano in ((1, 2030), (2, 2031)) for v, r, s, val in linhas],
        columns=["variavel", "regiao", "setor", "ano", "valor"],
    )
    d = Dados(df)
    total = (("a", "x"), ("a", "y"))
    assert d.medir(Medida(total, 10)).to_dict() == {2030: 40.0, 2031: 80.0}
    assert d.medir(Medida((("a", "x"),), 100, total)).to_dict() == {2030: 25.0, 2031: 25.0}
    assert d.medir(Medida((("a", "x"), ("b", "x")))) is None  # falta uma parte: não mostra


def test_diferenca():
    assert diferenca(110, 100, "Mt") == (pytest.approx(10), "%")
    assert diferenca(30, 25, "%") == (5, "p.p.")
    assert diferenca(7, 0, "mil b/d") == (7, "abs")
    assert diferenca(-5, 10, "US$") == (-15, "abs")  # trocou de sinal: % engana


# --- observado -------------------------------------------------------------------------
def test_historico_esta_em_dia_com_as_bases():
    """O arquivo do Painel é o que o script monta hoje."""
    sys.path.insert(0, str(RAIZ / "scripts"))
    from montar_historico import montar

    gravado = pd.read_parquet(RAIZ / HISTORICO)
    pd.testing.assert_frame_equal(gravado, montar(), check_exact=False, rtol=1e-9)
    assert not gravado.duplicated(["variavel", "setor", "ano"]).any()
    assert gravado["ano"].min() == 2010 and gravado["ano"].max() == 2025


def test_historico_fecha_e_cobre_o_painel():
    d = Dados(pd.read_parquet(RAIZ / HISTORICO))
    for i in INDICADORES:
        assert pd.notna(d.medir(i.medida).get(2025)), i.id
        assert fonte_observado([i.medida]), i.id
    sem = {"g_nova", "g_gas_preco", "g_captura", "g_carbono"}
    for g in GRAFICOS:
        partes = [d.medir(m) for _, m in g.partes]
        assert (any(p is None for p in partes)) == (g.id in sem), g.id
    # contas que têm de fechar, e o total de emissões que a EPE publica no BEN 2026
    setores = next(g for g in GRAFICOS if g.id == "g_setores")
    consumo = next(i for i in INDICADORES if i.id == "consumo")
    soma = sum(d.medir(m) for _, m in setores.partes)
    pd.testing.assert_series_equal(soma, d.medir(consumo.medida), check_names=False)
    emissoes = d.medir(Medida((("emissoes", "total"),)))
    for ano, epe in {2010: 377.5, 2024: 429.5, 2025: 442.3}.items():
        assert emissoes[ano] == pytest.approx(epe, rel=0.015)


def test_teste_retroativo_na_mesma_base_do_observado():
    linhas = [("pib_indice", "BR", 2010, 1.0), ("pib_indice", "BR", 2025, 1.25)]
    linhas += [("brent", "MUNDO", 2010, 80.0), ("brent", "MUNDO", 2025, 69.0)]
    df = pd.DataFrame(linhas, columns=["variavel", "regiao", "ano", "valor"]).assign(setor="total")
    d = Dados(df, pd.Series({2010: 1.5, 2025: 1.0}))
    assert d.medir(Medida((("pib_indice", "total"),))).to_dict() == {2010: 0.8, 2025: 1.0}
    assert d.medir(Medida((("brent", "total"),))).to_dict() == {2010: 120.0, 2025: 69.0}


# --- textos e gráficos -----------------------------------------------------------------
def test_formatos_e_rotulos():
    assert casas(1234.56, 1) == "1.234,6" and casas(-0.04, 1) == "0,0"
    assert casas(-2, 0) == "−2" and casas(None) == casas(float("nan")) == "–"
    assert rotulo_setor("x", "ANP: Glp (importacao)") == "GLP (importação)"
    assert rotulo_setor("carvao", "Termelétrica a carvão", "demanda_industrial") == "Carvão mineral"
    assert tema_de("preco_carbono").startswith("Emissões")
    assert tema_de("preco_etanol").startswith("Transporte")


def test_grafico_leva_lacuna_como_nulo():
    s = serie("a", pd.Series({2030: 1.5, 2032: float("inf")}), [2030, 2031, 2032], "#000")
    assert s["v"] == [1.5, None, None]
    tag = grafico('Título "x"', "un", [2030, 2031, 2032], [s])
    assert json.loads(tag.attrs["data-spec"])["series"][0]["v"] == [1.5, None, None]


# --- catálogo e fila --------------------------------------------------------------------
@pytest.fixture(scope="module")
def raiz_fila(tmp_path_factory):
    """Dois cenários pedidos de uma vez, um com nome."""
    raiz = montar_raiz(tmp_path_factory.mktemp("raiz"))
    fila = Fila(raiz, intervalo=0.05)
    itens = [Item(MVP, {}, ""), Item(MVP, {"cenario_brent": "referencia"}, "Com nome")]
    fila.adicionar(itens)
    fim = time.monotonic() + 90
    while time.monotonic() < fim:
        prontos = [i.id and execucao.acompanhar(raiz / "rodadas" / i.id) for i in itens]
        if all(d and d["situacao"] not in execucao.ATIVAS for d in prontos):
            break
        time.sleep(0.05)
    assert [d["situacao"] for d in prontos] == ["concluida"] * 2
    assert not fila.espera
    return raiz, itens


def test_fila_roda_na_ordem_e_uma_por_vez(raiz_fila):
    raiz, (a, b) = raiz_fila
    da, db = (execucao.andamento(raiz / "rodadas" / i.id) for i in (a, b))
    assert da["fim"] <= db["inicio"]


def test_catalogo_nomeia_arquiva_e_acha_igual(raiz_fila):
    raiz, (a, b) = raiz_fila
    lista = catalogo.listar(raiz)
    assert [c.id for c in lista] == [b.id, a.id]  # do mais novo ao mais velho
    assert [c.titulo for c in lista] == ["Com nome", "Fase 1: comércio exterior, referência"]
    assert all(c.convergiu and not c.mudou and c.segundos is not None for c in lista)
    catalogo.gravar_rotulo(raiz / "rodadas" / b.id, titulo=None, arquivado=True)
    lista = catalogo.listar(raiz)
    assert lista[0].arquivado and lista[0].titulo != lista[1].titulo  # repetido ganha a data
    achado = catalogo.procurar(lista, MVP, {"cenario_brent": "referencia"}, None)
    assert achado and achado.id == a.id  # o arquivado não conta
    assert catalogo.procurar(lista, MVP, {"cenario_brent": "alto"}, None) is None
    assert catalogo.procurar(lista, MVP, {"cenario_brent": "referencia"}, "outro") is None
    man = yaml.safe_load((raiz / "rodadas" / a.id / "manifesto.yaml").read_text("utf-8"))
    assert "titulo" not in man  # o nome não entra nos resultados


def test_versao_do_modelo_ignora_a_interface(tmp_path):
    def git(*a):
        cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *a]
        return subprocess.run(cmd, cwd=tmp_path, check=True, capture_output=True, text=True).stdout

    def mudar(arq: str, texto: str) -> str | None:
        p = tmp_path / arq
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding="utf-8")
        git("add", "-A")
        git("commit", "-q", "-m", arq)
        return catalogo.versao_modelo(tmp_path, git("rev-parse", "HEAD").strip())

    git("init", "-q")
    base = mudar("src/nemsbr/m.py", "1")
    for arq in (
        "src/interface/app.py",
        "docs/a.md",
        "dados/base/painel/historico.parquet",
        "dados/base/aneel/README.md",
        "src/nucleo/cli.py",
    ):
        assert mudar(arq, "x") == base, arq
    vistas = {base}
    for arq in ("src/nemsbr/m.py", "dados/base/b.csv", "contratos/c.yaml", "src/nucleo/rodada.py"):
        vistas.add(mudar(arq, "2"))
    assert len(vistas) == 5  # cada uma destas muda o modelo
    assert catalogo.versao_modelo(tmp_path, "0" * 40) == "0" * 40  # commit fora do clone
    assert catalogo.versao_modelo(tmp_path, None) is None


def test_esvaziar_a_fila(tmp_path):
    fila = Fila(tmp_path)
    item = Item(MVP, {}, "")
    fila.espera.append(item)
    fila.esvaziar()
    assert item.retirado and not fila.espera


def test_a_tela_monta():
    from interface.app import app, app_ui

    html = str(app_ui)
    for aba in ("Painel", "Novo cenário", "Cenários", "Explorar", "Passo a passo", "Convergência"):
        assert aba in html
    assert app is not None
