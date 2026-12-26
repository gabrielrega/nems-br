"""Interface do NEMS-BR em Shiny for Python.

Roda no computador do usuário e não executa o modelo: cada cenário é um `nems rodar` num
processo separado do Python (nucleo/execucao.py), e as abas só leem as pastas de rodada.

- Painel (painel.py): indicadores-chave, comparação com uma base e gráficos por tema.
- Novo cenário (novo.py): entradas por tema, comparações prontas, fila e acompanhamento.
- Cenários (lista.py): o que já foi rodado.
- Explorar (explorar.py): qualquer variável do barramento.
- Preço do Brent (brent_aba.py): cenários sintéticos de preço.
- Por dentro do modelo: Passo a passo (passo.py), Passagens e Convergência (bastidores.py).

O que as abas compartilham (escolha de cenários, cores, atualização) está em tela.py.

Abrir:  nems interface      (ou: shiny run src/interface/app.py)
"""

from __future__ import annotations

from pathlib import Path

from shiny import App, ui

from interface import bastidores, brent_aba, explorar, lista, novo, painel, passo
from interface.diagrama import CSS, JS
from interface.tela import RAIZ, Tela

ESTATICO = Path(__file__).resolve().parent / "estatico"


def _versao(nome: str) -> str:
    """Evita que o navegador use uma cópia velha depois de uma atualização."""
    return f"{nome}?v={(ESTATICO / nome).stat().st_mtime_ns // 10**9}"


app_ui = ui.page_navbar(
    painel.ui_aba(),
    novo.ui_aba(),
    lista.ui_aba(),
    explorar.ui_aba(),
    brent_aba.ui_aba(),
    ui.nav_menu(
        "Por dentro do modelo",
        passo.ui_aba(),
        bastidores.ui_passagens(),
        bastidores.ui_convergencia(),
    ),
    title="NEMS-BR",
    window_title="NEMS-BR",
    id="abas",
    lang="pt-BR",
    header=[
        ui.head_content(
            ui.tags.meta(name="viewport", content="width=device-width, initial-scale=1"),
            ui.tags.link(rel="icon", href="icone.svg", type="image/svg+xml"),
            ui.tags.style(CSS + passo.CSS),
            ui.tags.script(JS),
            ui.tags.link(rel="stylesheet", href=_versao("nems.css")),
            ui.tags.script(src=_versao("nems.js")),
        ),
        painel.ui_escolha(),
    ],
)


def server(input, output, session):
    tela = Tela(input, session)
    painel.servidor(input, output, session, tela)
    novo.servidor(input, output, session, tela)
    lista.servidor(input, output, session, tela)
    explorar.servidor(input, output, session, tela, bastidores.registro_padrao)
    brent_aba.servidor(input, output, session, tela)
    passo.servidor(
        input,
        session,
        raiz=RAIZ,
        registro=bastidores.registro_padrao,
        fluxo_rodada=bastidores.fluxo_rodada,
        manifesto=bastidores.manifesto_de,
    )
    bastidores.servidor(input, output, session, tela)


app = App(app_ui, server, static_assets=ESTATICO)
