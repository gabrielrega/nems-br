"""Painel: os indicadores-chave de um cenário, a comparação com outros e os gráficos por tema."""

from __future__ import annotations

import csv
import io

import pandas as pd
from shiny import reactive, render, ui

from interface.formato import casas as _f
from interface.graficos import COR_OBSERVADO, COR_OUTROS, CORES, faisca, grafico, serie
from interface.indicadores import (
    ANO_BASE,
    GRAFICOS,
    INDICADORES,
    TEMAS,
    Grafico,
    Medida,
    diferenca,
    fonte_observado,
)
from interface.tela import MAX_COMPARADOS, Tela, diferencas, observado

ANO_INICIO = 2010  # primeiro ano do histórico
ABAS_COM_ESCOLHA = ("Painel", "Explorar")


def ui_escolha() -> ui.Tag:
    return ui.panel_conditional(
        "input.g_base && (" + " || ".join(f"input.abas === '{a}'" for a in ABAS_COM_ESCOLHA) + ")",
        ui.div(
            ui.input_select("g_base", "Cenário base", choices=[]),
            ui.input_selectize(
                "g_outros",
                f"Comparar com (até {MAX_COMPARADOS})",
                choices=[],
                multiple=True,
                options={
                    "maxItems": MAX_COMPARADOS,
                    "placeholder": "Escolha um ou mais cenários",
                    "plugins": ["remove_button"],
                },
            ),
            ui.input_slider("g_ano", "Ano em destaque", 2026, 2050, 2035, sep="", ticks=False),
            ui.div(ui.output_ui("g_diferencas"), class_="largo"),
            class_="escolha",
        ),
    )


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel("Painel", ui.output_ui("painel_tela"))


def _delta(valor: float, base: float, unidade: str, casas: int) -> ui.Tag:
    d, tipo = diferenca(valor, base, unidade)
    un = {"%": "%", "p.p.": " p.p.", "abs": ""}[tipo]
    n = casas if tipo == "abs" else 1
    if round(abs(d), n) == 0:
        return ui.span("igual", class_="delta")
    sinal = "+" if d > 0 else "−"
    return ui.span(f"{sinal}{_f(abs(d), n)}{un}", class_="delta muda")


def servidor(input, output, session, tela: Tela) -> None:
    @reactive.effect
    def _listas():
        tela.cenarios()
        tela.atualizar_escolha()

    @reactive.calc
    def _anos() -> list[int]:
        esc = tela.escolhidos()
        return list(range(min(c.anos[0] for c in esc), max(c.anos[1] for c in esc) + 1))

    tem_cenario = reactive.value(None)  # muda só quando a lista deixa de ser vazia, ou volta

    @reactive.effect
    def _tem():
        tem_cenario.set(bool(tela.visiveis()))

    def _obs(m: Medida) -> pd.Series | None:
        """O observado da medida, se existe e o usuário quer ver."""
        d = observado()
        s = d.medir(m) if d is not None and input.g_hist() else None
        return None if s is None or s.dropna().empty else s.dropna()

    def _eixo(obs: pd.Series | None) -> tuple[list[int], int | None]:
        """Os anos do gráfico e o último observado, quando a projeção vem depois dele."""
        anos = _anos()
        if obs is None:
            return anos, None
        ini = ANO_INICIO
        return list(range(min(ini, anos[0]), anos[-1] + 1)), (
            ANO_BASE if anos[0] > ANO_BASE else None
        )

    def _serie_obs(obs: pd.Series, anos: list[int]) -> dict:
        return {**serie("Observado", obs, anos, COR_OBSERVADO), "obs": True}

    @reactive.effect
    def _faixa_do_ano():
        if not tela.escolhidos():
            return
        anos = _anos()
        with reactive.isolate():
            atual = int(input.g_ano())
        alvo = atual if anos[0] <= atual <= anos[-1] else anos[-1]
        ui.update_slider("g_ano", min=anos[0], max=anos[-1], value=alvo)

    @reactive.effect
    @reactive.event(input.g_ano_clique)
    def _ano_clicado():
        ui.update_slider("g_ano", value=int(input.g_ano_clique()))

    @render.ui
    def g_diferencas():
        esc = tela.escolhidos()
        if len(esc) < 2:
            return None
        base, linhas = esc[0], []
        for c in esc[1:]:
            dif = diferencas(base, c)
            if ", ".join(dif).lower() == c.titulo.lower():
                continue  # o nome já diz tudo
            linhas.append(
                ui.tags.li(
                    ui.span(class_="ponto", style=f"background:{tela.cor(c.id)}"),
                    ui.span(
                        ui.tags.b(c.titulo),
                        " muda em relação à base: " + ", ".join(dif)
                        if dif
                        else " tem as mesmas entradas da base.",
                    ),
                )
            )
        partes = [ui.tags.ul(*linhas, class_="dif")] if linhas else []
        if len({c.versao for c in esc}) > 1:
            partes.append(
                ui.p(
                    "Estes cenários foram feitos com versões diferentes do modelo ou dos dados. "
                    "Parte da diferença pode vir daí, e não das entradas. Para uma comparação "
                    "limpa, rode-os de novo.",
                    class_="aviso",
                )
            )
        return ui.div(*partes) if partes else None

    @render.ui
    def painel_tela():
        if tem_cenario() is None:
            return None
        if not tem_cenario():
            return ui.div(
                ui.h2("Comece pela referência"),
                ui.p(
                    "Ainda não há nenhum cenário rodado neste computador. A referência usa os "
                    "valores padrão de todas as entradas e serve de base para comparar os outros. "
                    "Leva cerca de um minuto."
                ),
                ui.div(
                    ui.tags.button(
                        "Rodar a referência",
                        class_="btn btn-primary",
                        **{"data-acao": "rodar_referencia"},
                    ),
                    ui.tags.button(
                        "Montar outro cenário",
                        class_="btn btn-default",
                        **{"data-acao": "ir", "data-valor": "Novo cenário"},
                    ),
                    class_="botoes",
                ),
                class_="folha vazio",
            )
        return ui.div(
            ui.div(
                ui.div(
                    ui.div(
                        ui.h2("Indicadores"),
                        ui.div(
                            ui.input_checkbox("g_hist", "Mostrar o observado desde 2010", True),
                            ui.download_button(
                                "ind_csv", "Baixar CSV", class_="btn-sm btn-default", icon=None
                            ),
                            class_="controles",
                        ),
                        class_="tema-topo",
                        style="margin-top:0",
                    ),
                    ui.div(ui.output_ui("ind_tabela"), class_="rola"),
                    class_="folha",
                ),
                ui.div(ui.output_ui("ind_grafico"), class_="folha fixo"),
                class_="painel",
            ),
            ui.div(
                ui.h2("Por tema"),
                ui.div(
                    ui.input_radio_buttons("p_tema", None, TEMAS, selected="petroleo", inline=True),
                    class_="pilulas",
                ),
                class_="tema-topo",
            ),
            ui.output_ui("tema_graficos"),
        )

    @reactive.calc
    def _medidos() -> dict[str, dict[str, pd.Series]]:
        """indicador -> cenário -> série; só os que existem em algum cenário."""
        out: dict[str, dict[str, pd.Series]] = {}
        for c in tela.escolhidos():
            d = tela.dados(c.id)
            for ind in INDICADORES:
                s = d.medir(ind.medida)
                if s is not None:
                    out.setdefault(ind.id, {})[c.id] = s
        return out

    @render.ui
    def ind_tabela():
        esc = tela.escolhidos()
        if not esc:
            return None
        med, anos, ano = _medidos(), _anos(), int(input.g_ano())
        if not med:
            return ui.p(
                "Este modelo não calcula os indicadores do painel. Veja os resultados dele em "
                "Explorar.",
                class_="sec",
            )
        base, sel = esc[0], tela.indicador()
        a0 = min(ano, ANO_BASE)
        d_obs = observado()
        cab = [
            ui.tags.th("Indicador", scope="col"),
            ui.tags.th(f"{a0}", ui.br(), "observado", scope="col"),
        ]
        for k, c in enumerate(esc):
            cab.append(
                ui.tags.th(
                    ui.span(
                        ui.span(class_="ponto", style=f"background:{tela.cor(c.id)}"),
                        str(ano),
                        class_="ano",
                    ),
                    ui.br(),
                    "base" if k == 0 else c.titulo[:34] + ("…" if len(c.titulo) > 34 else ""),
                    scope="col",
                    title=c.titulo,
                )
            )
        cab.append(
            ui.tags.th(f"{ANO_INICIO if input.g_hist() else anos[0]} a {anos[-1]}", scope="col")
        )
        linhas = []
        for ind in INDICADORES:
            por = med.get(ind.id)
            if por is None:
                continue
            vb = por[base.id].get(ano) if base.id in por else None
            s_obs = d_obs.medir(ind.medida) if d_obs is not None else None
            v0 = s_obs.get(a0) if s_obs is not None else None
            obs = _obs(ind.medida)
            eixo, corte = _eixo(obs)
            fundo = [] if obs is None else [(COR_OBSERVADO, obs.reindex(eixo).tolist())]

            def curva(rid, por=por, eixo=eixo, corte=corte, obs=obs):
                s = por[rid]
                if corte and obs is not None and corte in obs.index:  # emenda no último observado
                    s = pd.concat([obs.loc[[corte]], s])
                return s.reindex(eixo).tolist()

            cel = [
                ui.tags.td(ind.nome, ui.span(ind.unidade, class_="un")),
                ui.tags.td(_f(v0, ind.casas)),
            ]
            for k, c in enumerate(esc):
                v = por[c.id].get(ano) if c.id in por else None
                extra = None
                if k and v is not None and vb is not None and pd.notna(v) and pd.notna(vb):
                    extra = _delta(v, vb, ind.unidade, ind.casas)
                cel.append(ui.tags.td(_f(v, ind.casas), extra))
            cel.append(
                ui.tags.td(
                    faisca([*fundo, *((tela.cor(c.id), curva(c.id)) for c in esc if c.id in por)])
                )
            )
            linhas.append(
                ui.tags.tr(
                    *cel,
                    class_="sel" if ind.id == sel else None,
                    tabindex="0",
                    **{
                        "data-acao": "indicador",
                        "data-valor": ind.id,
                        "aria-selected": "true" if ind.id == sel else "false",
                    },
                )
            )
        return ui.tags.table(ui.tags.thead(ui.tags.tr(*cab)), ui.tags.tbody(*linhas), class_="ind")

    @render.ui
    def ind_grafico():
        esc, med = tela.escolhidos(), _medidos()
        if not med:
            return None
        ind = next((i for i in INDICADORES if i.id == tela.indicador() and i.id in med), None)
        ind = ind or next(i for i in INDICADORES if i.id in med)
        por, obs = med[ind.id], _obs(ind.medida)
        anos, corte = _eixo(obs)
        partes = [ind.nota, fonte_observado([ind.medida]) if obs is not None else ""]
        dica = (
            "Clique numa linha da tabela para trocar o indicador, ou na projeção para trocar o ano."
        )
        return grafico(
            ind.nome,
            ind.unidade,
            anos,
            [
                *([] if obs is None else [_serie_obs(obs, anos)]),
                *(serie(c.titulo, por[c.id], anos, tela.cor(c.id)) for c in esc if c.id in por),
            ],
            casas=ind.casas,
            altura=330,
            nota=" ".join([*filter(None, partes), dica]),
            corte=corte,
        )

    @render.download(filename="indicadores.csv")
    def ind_csv():
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
        w.writerow(["cenario", "indicador", "unidade", "ano", "valor"])
        med = _medidos()
        d_obs = observado()
        for ind in INDICADORES:
            if ind.id not in med:
                continue
            s = d_obs.medir(ind.medida) if d_obs is not None else None
            for ano, v in s.dropna().items() if s is not None else ():
                num = f"{v:.6g}".replace(".", ",")
                w.writerow(["Observado", ind.nome, ind.unidade, ano, num])
            for c in tela.escolhidos():
                s = med.get(ind.id, {}).get(c.id)
                for ano, v in s.items() if s is not None else ():
                    w.writerow([c.titulo, ind.nome, ind.unidade, ano, f"{v:.6g}".replace(".", ",")])
        yield "\ufeff" + buf.getvalue()

    def _area(g: Grafico) -> ui.Tag | None:
        """Composição: um painel por cenário, na mesma escala."""
        paineis, topo = [], 0.0
        # o observado só entra com todas as partes, para o total não mudar de cobertura
        passado = {n: _obs(m) for n, m in g.partes}
        completo = all(s is not None for s in passado.values())
        anos, corte = _eixo(passado[g.partes[0][0]] if completo else None)
        for c in tela.escolhidos():
            d = tela.dados(c.id)
            partes = [(nome, d.medir(m)) for nome, m in g.partes]
            partes = [
                (n, pd.concat([passado[n].loc[: s.index.min() - 1], s]) if completo else s)
                for n, s in partes
                if s is not None
            ]
            if partes:
                topo = max(topo, float(pd.concat([s for _, s in partes], axis=1).sum(axis=1).max()))
                paineis.append((c, dict(partes)))
        nomes = [n for n, _ in g.partes]
        usadas = [
            n
            for n in nomes
            if any(p.get(n) is not None and (p[n].abs() > 1e-9).any() for _, p in paineis)
        ]
        if not usadas:
            return None
        cores = {}
        for n in nomes:  # a cor é da fonte, exista ela no cenário ou não
            cores[n] = COR_OUTROS if n == "Outros" else CORES[len(cores) % len(CORES)]
        varios = len(paineis) > 1
        nota = " ".join(
            filter(None, [g.nota, fonte_observado([m for _, m in g.partes]) if completo else ""])
        )
        figs = [
            grafico(
                c.titulo if varios else g.titulo,
                g.unidade,
                anos,
                [serie(n, p[n], anos, cores[n]) for n in usadas if n in p],
                tipo="areas",
                casas=g.casas,
                altura=220,
                ymax=topo,
                ver_unidade=not varios,
                legenda=not varios,
                nota="" if varios else nota,
                corte=corte,
                arquivo=f"{g.titulo} {c.titulo}",
            )
            for c, p in paineis
        ]
        if not varios:
            return ui.div(figs[0], class_="folha")
        return ui.div(
            ui.div(ui.h3(g.titulo), ui.span(g.unidade, class_="g-unidade"), class_="grupo-topo"),
            ui.div(
                *[
                    ui.span(ui.tags.i(style=f"background:{cores[n]}"), n, class_="g-item")
                    for n in usadas
                ],
                class_="g-legenda",
                style="margin:6px 0 8px",
            ),
            ui.div(*figs, class_="paineis"),
            ui.p(nota, class_="g-nota") if nota else None,
            class_="folha larga",
        )

    def _linhas(g: Grafico) -> ui.Tag | None:
        obs = _obs(g.partes[0][1])
        anos, corte = _eixo(obs)
        series = []
        for c in tela.escolhidos():
            s = tela.dados(c.id).medir(g.partes[0][1])
            if s is not None:
                series.append(serie(c.titulo, s, anos, tela.cor(c.id)))
        if not series:
            return None
        if obs is not None:
            series.insert(0, _serie_obs(obs, anos))
        fonte = fonte_observado([g.partes[0][1]]) if obs is not None else ""
        return ui.div(
            grafico(
                g.titulo,
                g.unidade,
                anos,
                series,
                casas=g.casas,
                altura=220,
                nota=" ".join(filter(None, [g.nota, fonte])),
                corte=corte,
            ),
            class_="folha",
        )

    @render.ui
    def tema_graficos():
        if not tela.escolhidos():
            return None
        cartoes = [
            (_area if len(g.partes) > 1 else _linhas)(g)
            for g in GRAFICOS
            if g.tema == input.p_tema()
        ]
        cartoes = [c for c in cartoes if c is not None]
        if not cartoes:
            return ui.p("Este modelo não calcula os resultados deste tema.", class_="folha sec")
        return ui.div(*cartoes, class_="grade")
