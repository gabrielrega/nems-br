"""Cenários: tudo o que já foi rodado, com nome, o que muda e o que dá para fazer com cada um."""

from __future__ import annotations

from shiny import reactive, render, ui

from interface import catalogo
from interface.entradas import texto_mudanca
from interface.tela import MAX_COMPARADOS, Tela, pasta, versao_atual


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel(
        "Cenários",
        ui.div(
            ui.div(ui.h2("Cenários rodados"), ui.output_ui("l_resumo")),
            ui.input_checkbox("l_arquivados", "Mostrar arquivados", False),
            class_="cabeca",
        ),
        ui.div(ui.output_ui("l_tabela"), class_="folha rola"),
    )


def _botao(texto: str, acao: str, rid: str) -> ui.Tag:
    return ui.tags.button(
        texto, type="button", class_="liga", **{"data-acao": acao, "data-valor": rid}
    )


def servidor(input, output, session, tela: Tela) -> None:
    renomeando: dict = {"id": None}

    @render.ui
    def l_resumo():
        n = len(tela.visiveis())
        return ui.p(f"{n} cenário{'' if n == 1 else 's'} neste computador.") if n else None

    @render.ui
    def l_tabela():
        itens = [c for c in tela.cenarios() if input.l_arquivados() or not c.arquivado]
        if not itens:
            return ui.p("Nenhum cenário ainda. Monte o primeiro em Novo cenário.", class_="sec")
        atual = versao_atual()
        na_tela = {c.id for c in tela.escolhidos()}
        linhas = []
        for c in itens:
            muda = ", ".join(texto_mudanca(k, v) for k, v in c.mudou.items())
            estado = [
                ui.div("Convergiu" if c.convergiu else "Não convergiu em todos os anos"),
            ]
            if c.commit and c.versao and atual and c.versao != atual:
                estado.append(
                    ui.div("Versão anterior do modelo", class_="sec peq", title=c.commit[:10])
                )
            linhas.append(
                ui.tags.tr(
                    ui.tags.td(c.titulo, ui.tags.small(c.modelo), class_="nome"),
                    ui.tags.td(muda[:1].upper() + muda[1:] if muda else "Nada: tudo no padrão"),
                    ui.tags.td(
                        c.quando,
                        ui.div(f"{c.segundos:.0f} s", class_="sec peq") if c.segundos else None,
                    ),
                    ui.tags.td(*estado, class_=None if c.convergiu else "texto-erro"),
                    ui.tags.td(
                        ui.div(
                            _botao("Ver no Painel", "ver", c.id),
                            _botao("Comparar", "comparar", c.id) if c.id not in na_tela else None,
                            _botao("Criar a partir deste", "partir", c.id),
                            _botao("Renomear", "renomear", c.id),
                            _botao("Desarquivar" if c.arquivado else "Arquivar", "arquivar", c.id),
                            class_="acoes",
                        )
                    ),
                    class_="arquivado" if c.arquivado else None,
                )
            )
        cab = ["Nome", "O que muda", "Feito em", "Situação", ""]
        return ui.tags.table(
            ui.tags.thead(ui.tags.tr(*[ui.tags.th(x, scope="col") for x in cab])),
            ui.tags.tbody(*linhas),
            class_="lista",
        )

    @reactive.effect
    @reactive.event(input.acao)
    def _acao():
        nome, rid = input.acao()["nome"], input.acao()["valor"]
        if nome == "ir":
            ui.update_navset("abas", selected=rid)
            return
        if nome == "indicador":
            tela.indicador.set(rid)
            return
        c = next((x for x in tela.cenarios() if x.id == rid), None)
        if c is None:
            return
        if nome == "ver":
            tela.abrir(c.id, [])
        elif nome == "comparar":
            esc = [x.id for x in tela.escolhidos()]
            if len(esc) > MAX_COMPARADOS:
                ui.notification_show(
                    f"O Painel compara até {MAX_COMPARADOS} com a base. Tire um dos que estão lá.",
                    type="warning",
                )
                return
            tela.abrir(esc[0] if esc else c.id, [*esc[1:], c.id] if esc else [])
        elif nome == "partir":
            tela.partida.set((c.config, dict(c.entradas), object()))
            ui.update_navset("abas", selected="Novo cenário")
        elif nome == "arquivar":
            catalogo.gravar_rotulo(pasta(c.id), arquivado=not c.arquivado)
            tela.avisar()
        elif nome == "renomear":
            renomeando["id"] = c.id
            ui.modal_show(
                ui.modal(
                    ui.input_text("l_nome", "Nome", value=c.titulo),
                    ui.p("Deixe em branco para voltar ao nome automático.", class_="n-ajuda"),
                    title="Renomear cenário",
                    footer=ui.div(
                        ui.modal_button("Fechar"),
                        ui.input_action_button("l_salvar", "Salvar nome", class_="btn-primary"),
                        class_="botoes",
                    ),
                    easy_close=True,
                )
            )

    @reactive.effect
    @reactive.event(input.l_salvar)
    def _salvar():
        if renomeando["id"]:
            catalogo.gravar_rotulo(pasta(renomeando["id"]), titulo=input.l_nome().strip() or None)
            ui.modal_remove()
            tela.avisar()
