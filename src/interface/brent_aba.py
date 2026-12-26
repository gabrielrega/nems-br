"""Preço do Brent: gerar, editar e salvar os cenários de preço usados pelas rodadas."""

from __future__ import annotations

import pandas as pd
from shiny import reactive, render, ui

from interface.entradas import rotulo_brent
from interface.graficos import COR_OUTROS, CORES, grafico, serie
from interface.tela import RAIZ, Tela
from nemsbr.entradas import brent

AVISO_SINTETICO = (
    "Cenários sintéticos, gerados por código para testar o sistema. Não são projeção de preço."
)


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel(
        "Preço do Brent",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_select("brent_existente", "Abrir cenário salvo", choices=[]),
                ui.input_action_button("brent_abrir", "Abrir"),
                ui.hr(),
                ui.h6("Gerar cenário sintético"),
                ui.input_numeric("b_inicio", "Ano inicial", 2025),
                ui.input_numeric("b_fim", "Ano final", 2050),
                ui.input_numeric("b_nivel", "Nível inicial (US$/barril)", 70),
                ui.input_numeric("b_lp", "Nível de longo prazo (US$/barril)", 70),
                ui.input_slider("b_vel", "Velocidade de ajuste", 0, 1, 0.3, step=0.05),
                ui.input_slider("b_vol", "Volatilidade anual", 0, 0.5, 0.15, step=0.01),
                ui.input_numeric("b_semente", "Semente", 1),
                ui.input_action_button("brent_gerar", "Gerar prévia"),
                ui.hr(),
                ui.input_text("brent_nome", "Nome para salvar", "meu_cenario"),
                ui.input_action_button("brent_salvar", "Salvar cenário", class_="btn-primary"),
                width=300,
            ),
            ui.p(ui.em(AVISO_SINTETICO)),
            ui.output_text("brent_status"),
            ui.output_ui("brent_grafico"),
            ui.p(
                "Os valores da tabela podem ser editados antes de salvar (duplo clique na célula)."
            ),
            ui.output_data_frame("brent_tabela"),
        ),
    )


def servidor(input, output, session, tela: Tela) -> None:
    previa = reactive.value(None)  # (DataFrame, ParametrosBrent | None, origem)

    # --- Brent ---------------------------------------------------------------
    @reactive.effect
    def _lista():
        tela.versao()
        nomes = brent.listar(RAIZ)
        with reactive.isolate():
            atual = input.brent_existente()
        padrao = "referencia" if "referencia" in nomes else (nomes[0] if nomes else None)
        ui.update_select(
            "brent_existente",
            choices={n: rotulo_brent(n) for n in nomes},
            selected=atual if atual in nomes else padrao,
        )

    @reactive.effect
    @reactive.event(input.brent_gerar)
    def _gerar():
        try:
            p = brent.ParametrosBrent(
                inicio=int(input.b_inicio()),
                fim=int(input.b_fim()),
                nivel_inicial=float(input.b_nivel()),
                nivel_longo_prazo=float(input.b_lp()),
                velocidade=float(input.b_vel()),
                volatilidade=float(input.b_vol()),
                semente=int(input.b_semente()),
            )
            previa.set((brent.gerar(p), p, "Prévia não salva"))
        except (ValueError, TypeError) as e:
            ui.notification_show(f"Parâmetros inválidos: {e}", type="error")

    @reactive.effect
    @reactive.event(input.brent_abrir)
    def _abrir():
        nome = input.brent_existente()
        if nome:
            serie, meta = brent.carregar(nome, RAIZ)
            p = meta.get("parametros")
            previa.set(
                (
                    serie,
                    brent.ParametrosBrent(**p) if p else None,
                    f"{rotulo_brent(nome)}, em edição",
                )
            )
            ui.update_text("brent_nome", value=nome)

    @render.text
    def brent_status():
        atual = previa()
        return (
            "Gere uma prévia ou abra um cenário salvo."
            if atual is None
            else f"Mostrando: {atual[2]}"
        )

    @render.data_frame
    def brent_tabela():
        atual = previa()
        if atual is None:
            return None
        return render.DataGrid(atual[0][["ano", "valor"]], editable=True, height="300px")

    @brent_tabela.set_patch_fn
    def _validar_edicao(*, patch):
        valor = float(patch["value"])
        if patch["column_index"] != 1:
            raise ValueError("Só a coluna de valor pode ser editada.")
        if valor <= 0:
            raise ValueError("O preço precisa ser positivo.")
        return valor

    def _serie_editada() -> pd.DataFrame | None:
        atual = previa()
        if atual is None:
            return None
        serie = atual[0].copy()
        try:
            editada = brent_tabela.data_patched()
        except Exception:  # a tabela ainda não foi desenhada
            return serie
        if editada is not None and len(editada) == len(serie):
            serie["valor"] = editada["valor"].astype(float).to_numpy()
        return serie

    @render.ui
    def brent_grafico():
        tela.versao()
        cores = {"alto": CORES[1], "referencia": CORES[2], "baixo": CORES[3]}
        series, anos = [], set()
        for nome in brent.listar(RAIZ):
            s, _ = brent.carregar(nome, RAIZ)
            series.append((rotulo_brent(nome), s, cores.get(nome, COR_OUTROS)))
            anos |= set(s["ano"])
        atual = _serie_editada() if previa() is not None else None
        if atual is not None:
            series.insert(0, (previa()[2], atual, CORES[0]))
            anos |= set(atual["ano"])
        anos = sorted(anos)
        return grafico(
            "Brent, média anual",
            "US$ por barril",
            anos,
            [serie(n, s.set_index("ano")["valor"], anos, c) for n, s, c in series],
            casas=1,
            altura=300,
            marca_ano=False,
        )

    @reactive.effect
    @reactive.event(input.brent_salvar)
    def _salvar():
        serie = _serie_editada()
        if serie is None:
            ui.notification_show("Nada para salvar: gere ou abra um cenário.", type="warning")
            return
        _, params, _ = previa()
        editado = len(brent_tabela.cell_patches()) > 0
        try:
            brent.salvar(input.brent_nome(), serie, params, RAIZ, editado=editado)
        except ValueError as e:
            ui.notification_show(str(e), type="error")
            return
        ui.notification_show(
            "Cenário salvo. Ele já aparece em Preço do Brent, na aba Novo cenário.", type="message"
        )
        tela.avisar()
