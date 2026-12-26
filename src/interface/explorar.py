"""Explorar: qualquer variável do modelo, por região e detalhe, em um ou vários cenários."""

from __future__ import annotations

import re

import pandas as pd
from shiny import reactive, render, ui

from interface import catalogo
from interface.formato import casas as _f
from interface.graficos import CORES, grafico, serie
from interface.tela import RAIZ, Tela
from nucleo.registro import Registro

MAX_SERIES = 8
VARIAVEL_PADRAO = ("eletricidade_geracao", "comercio_volume", "transporte_volume", "brent")
SETORES_PADRAO = {
    "comercio_volume": [
        "oleo_diesel_importacao",
        "gasolina_a_importacao",
        "petroleo_exportacao",
        "petroleo_importacao",
    ],
    "eletricidade_geracao": ["hidro", "eolica", "solar", "termica"],
    "demanda_final_fonte": ["eletricidade", "gas_natural", "glp", "lenha"],
    "gas_preco": ["suprimento", "industrial", "residencial", "gnl"],
    "gas_oferta": ["nacional", "gasoduto", "gnl"],
}
_TEMA_PREFIXO = {
    "Economia e preços internacionais": (
        "brent cambio pib_ participacao_pib populacao atividade habitantes iem_ paridade pivo_ "
        "comercio_"
    ),
    "Petróleo e reservas": "producao_petroleo reservas ep_ petroleo_",
    "Refino e derivados": "refino_ derivados_",
    "Gás": "gas_ producao_gas",
    "Eletricidade": "eletricidade_ geracao_distribuida renovaveis_ solar_ bagaco",
    "Transporte e etanol": (
        "transporte_ frota vendas_ consumo_especifico etanol_ fracao_ participacao_etanol mistura_ "
        "preco_etanol preco_consumidor preco_diesel"
    ),
    "Consumo de energia": "demanda_ preco_energia",
    "Emissões, carbono e hidrogênio": "emissoes co2_ captura_ carbono_ preco_carbono hidrogenio_",
}
MODOS = {
    "nivel": "Valores",
    "indice": "Primeiro ano = 100",
    "dif": "Diferença para a base (%)",
}


def tema_de(variavel: str) -> str:
    melhor, tam = "Outras", 0
    for tema, prefixos in _TEMA_PREFIXO.items():
        for p in prefixos.split():
            if variavel.startswith(p) and len(p) > tam:
                melhor, tam = tema, len(p)
    return melhor


def rotulo_setor(setor: str, descricao: str, variavel: str = "") -> str:
    """Tira da descrição do registro o que é marca de origem ('BEN: ', 'ANP: ...')."""
    if setor == "carvao" and not variavel.startswith("eletricidade"):
        return "Carvão mineral"
    if setor == "outros":
        return "Outros"
    txt = re.sub(r"^(BEN|ANP|PIB|Indústria|WEPS[^:]*|WHAM[^:]*): ", "", descricao)
    txt = txt.replace("(exportacao)", "(exportação)").replace("(importacao)", "(importação)")
    txt = re.sub(r"\bGlp\b", "GLP", txt)
    if txt.isupper() and len(txt) > 4:
        txt = txt.capitalize()
    return txt[:1].upper() + txt[1:]


def rotulo_regiao(regiao: str, descricao: str) -> str:
    return {"BR": "Brasil", "MUNDO": "Mundo"}.get(
        regiao, descricao.replace("Subsistema ", "SIN: ").replace("WEPS: ", "")
    )


def _casas(valores: pd.Series) -> int:
    m = valores.abs().max()
    return 0 if m >= 1000 else 1 if m >= 20 else 2 if m >= 1 else 3


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel(
        "Explorar",
        ui.div(
            ui.div(
                ui.input_selectize(
                    "e_var",
                    "Variável",
                    choices=[],
                    options={"placeholder": "Escreva para procurar, como gás ou tarifa"},
                ),
                ui.input_selectize("e_setores", "Detalhe", choices=[], multiple=True),
                ui.input_selectize("e_regioes", "Região", choices=[], multiple=True),
                ui.input_radio_buttons("e_modo", "Mostrar", MODOS),
                ui.hr(),
                ui.download_button(
                    "e_csv", "Baixar tudo em CSV", class_="btn-default w-100", icon=None
                ),
                ui.p(
                    "Todas as variáveis dos cenários na tela, uma linha por valor.",
                    class_="n-ajuda",
                ),
                class_="folha",
            ),
            ui.div(ui.output_ui("e_graficos")),
            class_="explorar",
        ),
    )


def servidor(input, output, session, tela: Tela, registro) -> None:
    reg: Registro = registro()

    @reactive.calc
    def _tudo() -> pd.DataFrame:
        partes = [catalogo.estado(RAIZ, c.id).assign(rodada=c.id) for c in tela.escolhidos()]
        return pd.concat(partes, ignore_index=True) if partes else pd.DataFrame()

    @reactive.effect
    def _variaveis():
        df = _tudo()
        if df.empty:
            return
        grupos: dict[str, dict[str, str]] = {t: {} for t in (*_TEMA_PREFIXO, "Outras")}
        nomes = sorted(df["variavel"].unique())
        for n in nomes:
            v = reg.variaveis.get(n)
            # o nome do código entra para quem procura por ele
            grupos[tema_de(n)][n] = f"{v.descricao} [{n}]" if v else n
        with reactive.isolate():
            atual = input.e_var()
        if atual not in nomes:
            atual = next((n for n in VARIAVEL_PADRAO if n in nomes), nomes[0])
        ui.update_selectize("e_var", choices={t: g for t, g in grupos.items() if g}, selected=atual)

    @reactive.effect
    def _detalhes():
        df, var = _tudo(), input.e_var()
        if df.empty or not var:
            return
        sel = df[df["variavel"] == var]
        setores, regioes = list(sel["setor"].unique()), list(sel["regiao"].unique())
        with reactive.isolate():
            s_at = [s for s in input.e_setores() or () if s in setores]
            r_at = [r for r in input.e_regioes() or () if r in regioes]
        if not s_at or set(input.e_setores() or ()) - set(setores):
            s_at = (
                [s for s in SETORES_PADRAO.get(var, []) if s in setores]
                or (["total"] if "total" in setores else [])
                or setores[:4]
            )
        if not r_at:
            r_at = ["BR"] if "BR" in regioes else regioes[:1]
        ui.update_selectize(
            "e_setores",
            choices={s: rotulo_setor(s, reg.setores.get(s, s), var) for s in setores},
            selected=s_at,
        )
        ui.update_selectize(
            "e_regioes",
            choices={r: rotulo_regiao(r, reg.regioes.get(r, r)) for r in regioes},
            selected=r_at,
        )

    @render.ui
    def e_graficos():
        df, var = _tudo(), input.e_var()
        if df.empty:
            return ui.p("Rode um cenário para ver os resultados aqui.", class_="folha sec")
        if not var:
            return None
        esc, modo = tela.escolhidos(), input.e_modo()
        setores, regioes = input.e_setores() or (), input.e_regioes() or ()
        sel = df[df["variavel"] == var]
        sel = sel[sel["setor"].isin(setores) & sel["regiao"].isin(regioes)]
        if sel.empty:
            return ui.p("Escolha ao menos um detalhe e uma região.", class_="folha sec")
        if modo == "dif" and len(esc) < 2:
            return ui.p(
                "Para ver a diferença, escolha em Comparar com, no alto da página, outro cenário.",
                class_="folha sec",
            )
        v = reg.variaveis.get(var)
        titulo, unidade = (v.descricao, v.unidade) if v else (var, "")
        anos = sorted(sel["ano"].unique())
        chaves = [(r, s) for r in regioes for s in setores]
        series = {
            k: g.set_index("ano")["valor"] for k, g in sel.groupby(["rodada", "regiao", "setor"])
        }
        chaves = [k for k in chaves if any((c.id, *k) in series for c in esc)]
        cortou, chaves = len(chaves) - MAX_SERIES, chaves[:MAX_SERIES]

        def nome(k):
            r, s = k
            partes = (
                [rotulo_setor(s, reg.setores.get(s, s), var)]
                if len(setores) > 1 or s != "total"
                else []
            )
            if len(regioes) > 1 or not partes:
                partes.append(rotulo_regiao(r, reg.regioes.get(r, r)))
            return ", ".join(partes)

        def transformar(c, k):
            s = series.get((c.id, *k))
            if s is None:
                return None
            if modo == "indice":
                b = s.sort_index().iloc[0]
                return s / b * 100 if abs(b) > 1e-12 else None
            if modo == "dif":
                b = series.get((esc[0].id, *k))
                if b is None:
                    return None
                b = b.where(b.abs() > 1e-9)
                return (s / b - 1) * 100
            return s

        if modo != "nivel":
            unidade = {"indice": f"{anos[0]} = 100", "dif": f"% sobre {esc[0].titulo}"}[modo]
        cen = esc[1:] if modo == "dif" else esc
        todos = {(c.id, k): transformar(c, k) for c in cen for k in chaves}
        vals = [s for s in todos.values() if s is not None]
        casas = 1 if modo != "nivel" else _casas(pd.concat(vals)) if vals else 1
        partes = [ui.div(ui.h2(titulo), ui.span(unidade, class_="g-unidade"), class_="grupo-topo")]
        if len(cen) == 1:
            c = cen[0]
            linhas = [
                serie(nome(k), todos[(c.id, k)], anos, CORES[i])
                for i, k in enumerate(chaves)
                if todos[(c.id, k)] is not None
            ]
            partes.append(
                grafico(c.titulo, unidade, anos, linhas, casas=casas, altura=400, arquivo=titulo)
            )
        else:  # uma série por quadro, com uma linha por cenário
            quadros = []
            for k in chaves:
                linhas = [
                    serie(c.titulo, todos[(c.id, k)], anos, tela.cor(c.id))
                    for c in cen
                    if todos[(c.id, k)] is not None
                ]
                if linhas:
                    quadros.append(
                        grafico(
                            nome(k),
                            unidade,
                            anos,
                            linhas,
                            casas=casas,
                            altura=400 if len(chaves) == 1 else 220,
                            legenda=False,
                            ver_unidade=False,
                            arquivo=f"{titulo} {nome(k)}",
                        )
                    )
            partes.append(
                ui.div(
                    *[
                        ui.span(
                            ui.tags.i(style=f"background:{tela.cor(c.id)}"),
                            c.titulo,
                            class_="g-item",
                        )
                        for c in cen
                    ],
                    class_="g-legenda",
                    style="margin:8px 0",
                )
            )
            partes.append(ui.div(*quadros, class_="paineis"))
        if cortou > 0:
            partes.append(
                ui.p(
                    f"Mostrando as primeiras {MAX_SERIES} séries; faltam {_f(cortou, 0)}. "
                    "Tire detalhes ou regiões para ver as outras.",
                    class_="aviso",
                )
            )
        return ui.div(*partes, class_="folha")

    @render.download(filename="resultados_nems_br.csv")
    def e_csv():
        titulos = {c.id: c.titulo for c in tela.escolhidos()}
        df = _tudo()
        if df.empty:
            yield ""
            return
        un = {n: v.unidade for n, v in reg.variaveis.items()}
        df = df.assign(cenario=df["rodada"].map(titulos), unidade=df["variavel"].map(un))
        cols = ["cenario", "variavel", "regiao", "setor", "ano", "valor", "unidade"]
        yield "\ufeff" + df[cols].to_csv(index=False, sep=";", decimal=",")
