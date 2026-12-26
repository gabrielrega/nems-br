"""Por dentro do modelo: as passagens entre os módulos e a convergência de cada ano."""

from __future__ import annotations

import math
from functools import lru_cache

import pandas as pd
from shiny import reactive, render, ui

from interface import catalogo
from interface.diagrama import CORES_TIPO, ROTULO_TIPO, svg_arcos, svg_matriz
from interface.entradas import CONFIG_PADRAO, configs_por_grupo
from interface.formato import num as _num
from interface.formato import pct as _pct
from interface.formato import tabela_html as _tabela_html
from interface.graficos import CORES, grafico, serie
from interface.tela import RAIZ, Tela, pasta
from nucleo.contratos import Contrato
from nucleo.fluxo import Fluxo, variacao_por_iteracao
from nucleo.registro import Registro


@lru_cache(maxsize=32)
def registro_padrao() -> Registro:
    return Registro.carregar(RAIZ / "config")


@lru_cache(maxsize=32)
def _fluxo_config(cfg: str) -> Fluxo:
    return Fluxo.de_config(cfg, RAIZ)


def manifesto_de(rid: str) -> dict:
    return catalogo.manifesto(RAIZ, rid)


@lru_cache(maxsize=32)
def fluxo_rodada(rid: str) -> Fluxo:
    """A estrutura com que a rodada foi feita: os contratos gravados no manifesto ou, nas
    rodadas antigas, a configuração de mesmo nome."""
    man = manifesto_de(rid)
    contratos = [m.get("contrato") for m in man.get("modulos", [])]
    if contratos and all(contratos):
        reg = registro_padrao()
        return Fluxo.de_contratos([Contrato.carregar(RAIZ / c, reg) for c in contratos])
    return _fluxo_config(man.get("config") or f"config/rodadas/{man['nome']}.yaml")


# amarelo -> vermelho escuro (YlOrRd do ColorBrewer)
_ESCALA = ["#ffffcc", "#ffeda0", "#fed976", "#feb24c", "#fd8d3c", "#fc4e2a", "#e31a1c", "#b10026"]


def _mapa_calor(t: float) -> tuple[float, float, float]:
    x = min(max(t, 0.0), 1.0) * (len(_ESCALA) - 1)
    k = min(int(x), len(_ESCALA) - 2)
    a, b = ([int(c[i : i + 2], 16) / 255 for i in (1, 3, 5)] for c in _ESCALA[k : k + 2])
    return tuple(p + (q - p) * (x - k) for p, q in zip(a, b, strict=True))


def _valor_resumo(estado: pd.DataFrame | None, variavel: str, ano: int) -> str:
    if estado is None:
        return ""
    sel = estado[(estado["variavel"] == variavel) & (estado["ano"] == ano)]
    if sel.empty:
        return "—"
    if len(sel) == 1:
        return _num(sel["valor"].iloc[0])
    br = sel[(sel["regiao"] == "BR") & (sel["setor"] == "total")]
    if len(br) == 1:
        return f"{_num(br['valor'].iloc[0])} (BR)"
    return f"{len(sel)} séries"


def _cor_calor(v: float, tol: float) -> tuple[str, str]:
    """Cor de fundo e do texto de uma célula do mapa de propagação (escala log)."""
    if not v > 0:
        return "#ffffff", "#8c959f"
    piso = min(tol / 100, 1e-6)
    t = (math.log10(min(max(v, piso), 1.0)) - math.log10(piso)) / -math.log10(piso)
    r, g, b = _mapa_calor(t)
    luz = 0.299 * r + 0.587 * g + 0.114 * b
    return (
        f"#{int(r * 255):02x}{int(g * 255):02x}{int(b * 255):02x}",
        "#1f2328" if luz > 0.55 else "#ffffff",
    )


def _legenda_tipos() -> ui.Tag:
    return ui.div(
        *[
            ui.span(ui.tags.i(style=f"background:{f};border-color:{b}"), ROTULO_TIPO[t])
            for t, (f, b) in CORES_TIPO.items()
        ],
        class_="nems-legenda-tipos",
    )


def ui_passagens() -> ui.NavPanel:
    return ui.nav_panel(
        "Passagens",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_select("p_rodada", "Cenário", choices={"": "Só a estrutura"}),
                ui.panel_conditional(
                    "input.p_rodada === ''",
                    ui.input_select("p_config", "Modelo", choices=[]),
                ),
                ui.input_select("p_modulo", "Módulo em foco", choices=[]),
                ui.panel_conditional(
                    "input.p_rodada !== ''",
                    ui.input_numeric("p_ano", "Ano (valores e iterações)", 2030),
                ),
                ui.input_radio_buttons(
                    "p_vista",
                    "Vista",
                    {"arcos": "Diagrama de arcos", "matriz": "Matriz (quem grava × quem lê)"},
                ),
                ui.p(
                    "Passe o mouse num módulo para ver as passagens dele; clique para pôr em foco. "
                    "Passe o mouse num arco para ver as variáveis.",
                    class_="small text-muted",
                ),
                width=300,
            ),
            ui.layout_columns(
                ui.card(
                    ui.card_header("Passagens entre módulos"),
                    _legenda_tipos(),
                    ui.div(ui.output_ui("p_desenho"), class_="nems-rolagem"),
                ),
                ui.card(
                    ui.card_header("Módulo em foco"),
                    ui.output_ui("p_detalhe"),
                    ui.h6("Recebe"),
                    ui.output_ui("p_recebe"),
                    ui.h6("Entrega"),
                    ui.output_ui("p_entrega"),
                ),
                col_widths=(7, 5),
            ),
            ui.panel_conditional(
                "input.p_rodada !== ''",
                ui.card(
                    ui.card_header("Como uma mudança atravessa os módulos dentro do ano"),
                    ui.p(
                        "Cada célula é a maior variação relativa das saídas do módulo entre uma "
                        "iteração e a anterior. Uma mudança que entra por uma passagem de retorno "
                        "aparece descendo pela ordem da rodada e diminuindo até ficar abaixo da "
                        "tolerância.",
                        class_="small text-muted",
                    ),
                    ui.div(ui.output_ui("p_propagacao"), class_="nems-calor nems-rolagem"),
                ),
            ),
        ),
    )


def tabela_convergencia(conv: pd.DataFrame) -> list[list[str]]:
    return [
        [
            str(c.ano),
            str(c.iteracoes),
            "sim" if c.convergiu else "NÃO",
            _pct(c.variacao_max),
            c.variavel_mais_lenta,
        ]
        for c in conv.itertuples()
    ]


def ui_convergencia() -> ui.NavPanel:
    return ui.nav_panel(
        "Convergência",
        ui.div(
            ui.div(
                ui.input_select("c_rodada", "Cenário", choices=[]),
                ui.input_numeric("c_ano", "Ano para ver as iterações", 2030),
                ui.p(
                    "O modelo repete cada ano até os módulos concordarem entre si. Muitas "
                    "iterações, ou um ano que não convergiu, pedem cuidado com o resultado.",
                    class_="n-ajuda",
                ),
                class_="folha",
            ),
            ui.div(
                ui.div(ui.output_ui("c_grafico"), class_="folha"),
                ui.div(ui.output_ui("c_iteracoes"), class_="folha"),
                ui.div(ui.output_ui("c_tabela"), class_="folha"),
                class_="pilha",
            ),
            class_="explorar",
            style="margin-top:18px",
        ),
    )


def servidor(input, output, session, tela: Tela) -> None:
    @reactive.effect
    def _escolhas():
        """As listas de cenário destas abas seguem a base do Painel."""
        titulos = tela.titulos()
        esc = tela.escolhidos()
        base = esc[0].id if esc else None
        ui.update_select("s_rodada", choices=titulos, selected=base)
        ui.update_select("c_rodada", choices=titulos, selected=base)
        ui.update_select("p_rodada", choices={"": "Só a estrutura", **titulos}, selected=base or "")

    @reactive.effect
    def _configs():
        ui.update_select("p_config", choices=configs_por_grupo(RAIZ), selected=CONFIG_PADRAO)

    # --- Passagens -----------------------------------------------------------
    @reactive.calc
    def _p_fluxo() -> Fluxo | None:
        rid, cfg = input.p_rodada(), input.p_config()
        try:
            if rid:
                return fluxo_rodada(rid)
            return _fluxo_config(cfg) if cfg else None
        except Exception as e:
            ui.notification_show(f"Não deu para montar as passagens: {e}", type="error")
            return None

    @reactive.calc
    def _p_dados():
        """Estado final e histórico da rodada escolhida (ou None sem rodada)."""
        rid = input.p_rodada()
        if not rid:
            return None
        return (
            catalogo.estado(RAIZ, rid),
            pd.read_parquet(pasta(rid) / "historico.parquet"),
            pd.read_parquet(pasta(rid) / "convergencia.parquet"),
            manifesto_de(rid),
        )

    @reactive.effect
    def _p_modulos():
        fluxo = _p_fluxo()
        if fluxo is None:
            return
        with reactive.isolate():
            atual = input.p_modulo()
        laco = fluxo.lacos[0] if fluxo.lacos else fluxo.modulos
        padrao = atual if atual in fluxo.modulos else ("refino" if "refino" in laco else laco[0])
        ui.update_select(
            "p_modulo",
            choices={m: f"{k + 1}. {m}" for k, m in enumerate(fluxo.modulos)},
            selected=padrao,
        )

    @reactive.effect
    def _p_ano_padrao():
        dados = _p_dados()
        if dados is None:
            return
        conv = dados[2]
        # abre no ano que mais iterou: é onde a propagação pelas passagens aparece melhor
        ano = int(conv.sort_values(["iteracoes", "ano"], ascending=[False, True])["ano"].iloc[0])
        ui.update_numeric(
            "p_ano", value=ano, min=int(conv["ano"].min()), max=int(conv["ano"].max())
        )

    @reactive.effect
    @reactive.event(input.p_clique)
    def _p_clique():
        ui.update_select("p_modulo", selected=input.p_clique())

    @reactive.effect
    @reactive.event(input.pm_clique)
    def _pm_clique():
        ui.update_select("p_modulo", selected=input.pm_clique())

    def _foco(fluxo: Fluxo) -> str | None:
        m = input.p_modulo()
        return m if m in fluxo.modulos else None

    @render.ui
    def p_desenho():
        fluxo = _p_fluxo()
        if fluxo is None:
            return ui.p("Escolha uma rodada ou uma configuração.")
        if not fluxo.passagens:
            return ui.p("Esta configuração não tem passagens entre módulos.")
        foco = _foco(fluxo)
        if input.p_vista() == "matriz":
            return ui.HTML(svg_matriz(fluxo, "pm", foco))
        return ui.HTML(svg_arcos(fluxo, "p", foco))

    def _ano() -> int | None:
        try:
            return int(input.p_ano())
        except (TypeError, ValueError):
            return None

    @render.ui
    def p_detalhe():
        fluxo = _p_fluxo()
        if fluxo is None:
            return None
        m = _foco(fluxo)
        if m is None:
            return ui.p("Escolha um módulo.")
        ent, sai = fluxo.entradas(m), fluxo.saidas(m)
        k = fluxo.modulos.index(m)
        n_ret = sum(p.tipo == "retorno" for p in ent)
        laco = fluxo.laco_de(m)
        preench, borda = CORES_TIPO.get(fluxo.tipos[m], ("#fff", "#999"))
        partes = [
            ui.h5(
                f"{k + 1}. {m} ",
                ui.span(
                    ROTULO_TIPO.get(fluxo.tipos[m], fluxo.tipos[m]),
                    class_="badge",
                    style=f"background:{preench};color:#1f2328;border:1px solid {borda};"
                    "font-weight:normal",
                ),
            ),
            ui.p(
                f"Roda na posição {k + 1} de {len(fluxo.modulos)}. Recebe "
                f"{len(ent)} variáve{'l' if len(ent) == 1 else 'is'} de "
                f"{len({p.de for p in ent})} módulo(s)"
                + (f", {n_ret} por retorno (da iteração anterior)" if n_ret else "")
                + f", e entrega {len(fluxo.grava[m])} variáve"
                + ("l" if len(fluxo.grava[m]) == 1 else "is")
                + f" a {len({p.para for p in sai})} módulo(s). "
                + (
                    f"Está no laço de {len(fluxo.lacos[laco])} módulos que itera a cada ano."
                    if laco is not None
                    else "Não está em laço: o que entrega não depende do que vem depois."
                ),
            ),
            ui.p(ui.em(fluxo.descricoes[m]), class_="small text-muted"),
            ui.p(
                "Passe o mouse no nome de uma variável para ver a descrição e a unidade.",
                class_="small text-muted",
            ),
        ]
        if fluxo.exogenas.get(m):
            partes.append(
                ui.p(
                    "Lê sem fornecedor nesta rodada: " + ", ".join(fluxo.exogenas[m]),
                    class_="text-danger small",
                )
            )
        return ui.div(*partes)

    def _rotulo_var(nome: str) -> tuple[str, str]:
        var = registro_padrao().variaveis.get(nome)
        return (var.descricao, var.unidade) if var else ("", "")

    def _valor(estado: pd.DataFrame, nome: str, ano: int) -> ui.Tag:
        un = _rotulo_var(nome)[1]
        return ui.span(_valor_resumo(estado, nome, ano), title=un or None)

    def _var(nome: str) -> ui.Tag:
        desc, un = _rotulo_var(nome)
        return ui.tags.abbr(nome, title=f"{desc} — {un}" if desc else nome)

    @render.ui
    def p_recebe():
        fluxo = _p_fluxo()
        m = _foco(fluxo) if fluxo is not None else None
        if m is None:
            return None
        dados, ano = _p_dados(), _ano()
        estado = dados[0] if dados and ano is not None else None
        linhas = []
        for p in fluxo.entradas(m):
            de = (
                ui.tags.abbr(
                    f"{p.de}*",
                    title=f"também gravada por {', '.join(p.sobrescreve)}; "
                    f"vale a gravação de {p.de}, a última antes deste módulo",
                )
                if p.sobrescreve
                else p.de
            )
            passagem = (
                "adiante"
                if p.tipo == "adiante"
                else ui.span("retorno ↻", class_="retorno", title="valor da iteração anterior")
            )
            lin = [_var(p.variavel), de, passagem]
            if estado is not None:
                lin.append(_valor(estado, p.variavel, ano))
            linhas.append(lin)
        if not linhas:
            return ui.p("Não lê nada do barramento.", class_="small text-muted")
        cols = ["Variável", "De", "Passagem"] + ([f"Valor em {ano}"] if estado is not None else [])
        return _tabela_html(cols, linhas, {3} if estado is not None else set())

    @render.ui
    def p_entrega():
        fluxo = _p_fluxo()
        m = _foco(fluxo) if fluxo is not None else None
        if m is None:
            return None
        dados, ano = _p_dados(), _ano()
        estado = dados[0] if dados and ano is not None else None
        linhas = []
        for v in fluxo.grava[m]:
            para = []
            for p in fluxo.saidas(m):
                if p.variavel == v:
                    para.append(
                        ui.span(f"{p.para} ↻", class_="retorno", title="lê na iteração seguinte")
                        if p.tipo == "retorno"
                        else ui.span(p.para)
                    )
            para = [x for k, item in enumerate(para) for x in ((", ",) if k else ()) + (item,)]
            lin = [
                _var(v),
                ui.span(*para) if para else ui.span("— saída final", class_="text-muted"),
            ]
            if estado is not None:
                lin.append(_valor(estado, v, ano))
            linhas.append(lin)
        cols = ["Variável", "Para"] + ([f"Valor em {ano}"] if estado is not None else [])
        return _tabela_html(cols, linhas, {2} if estado is not None else set())

    @render.ui
    def p_propagacao():
        dados, fluxo, ano = _p_dados(), _p_fluxo(), _ano()
        if dados is None or fluxo is None or ano is None:
            return None
        _, hist, conv, man = dados
        tab = variacao_por_iteracao(hist, ano, registro_padrao())
        if tab.empty or tab.shape[1] < 2:
            return ui.p(f"Sem iterações para {ano}.")
        tab = tab.reindex(fluxo.modulos).drop(columns=[1], errors="ignore")
        tol = float(man.get("convergencia", {}).get("tolerancia", 1e-3))
        foco = _foco(fluxo)
        linha = conv[conv["ano"] == ano]
        resumo = ""
        if not linha.empty:
            r = linha.iloc[0]
            resumo = f"{ano}: {int(r['iteracoes'])} iterações" + (
                "" if r["convergiu"] else " — não convergiu"
            )
        cab = ui.tags.tr(
            ui.tags.th("módulo (ordem da rodada)", class_="mod"),
            *[ui.tags.th(f"{c} vs {c - 1}", class_="c") for c in tab.columns],
        )
        corpo = []
        for k, (m, valores) in enumerate(tab.iterrows()):
            celulas = []
            for c, v in valores.items():
                fundo, texto = _cor_calor(v, tol)
                rot = "" if not v > 0 else (_pct(min(v, 99.99)) if v >= tol else "·")
                celulas.append(
                    ui.tags.td(
                        rot,
                        class_="c",
                        style=f"background:{fundo};color:{texto}",
                        title=f"{m}, iteração {c} vs {c - 1}: "
                        + ("sem mudança" if not v > 0 else _pct(v)),
                    )
                )
            corpo.append(
                ui.tags.tr(
                    ui.tags.th(f"{k + 1}. {m}", class_="mod"),
                    *celulas,
                    class_="foco" if m == foco else None,
                )
            )
        escala = [1, 0.1, 0.01, tol, tol / 10, tol / 100]
        legenda = ui.div(
            "escala: ",
            *[
                ui.span(
                    _pct(v),
                    style="padding:1px 6px;margin-right:2px;border-radius:3px;"
                    f"background:{_cor_calor(v, tol)[0]};color:{_cor_calor(v, tol)[1]}",
                )
                for v in sorted(set(escala), reverse=True)
            ],
            f" · tolerância {_pct(tol)} · “·” abaixo da tolerância · branco: não mudou",
            class_="small text-muted",
            style="margin-top:6px",
        )
        return ui.div(
            ui.p(ui.strong(resumo)) if resumo else None,
            ui.tags.table(ui.tags.thead(cab), ui.tags.tbody(*corpo)),
            legenda,
        )

    # --- Convergência --------------------------------------------------------
    @reactive.calc
    def _conv():
        rid = input.c_rodada()
        if not rid:
            return None
        return (
            pd.read_parquet(pasta(rid) / "convergencia.parquet"),
            pd.read_parquet(pasta(rid) / "historico.parquet"),
        )

    @reactive.effect
    def _c_ano_padrao():
        dados = _conv()
        if dados is None:
            return
        conv = dados[0]
        ano = int(conv.sort_values(["iteracoes", "ano"], ascending=[False, True])["ano"].iloc[0])
        ui.update_numeric(
            "c_ano", value=ano, min=int(conv["ano"].min()), max=int(conv["ano"].max())
        )

    @render.ui
    def c_grafico():
        dados = _conv()
        if dados is None:
            return ui.p("Nenhum cenário rodado ainda.", class_="sec")
        conv = dados[0]
        falhas = [str(a) for a in conv.loc[~conv["convergiu"], "ano"]]
        barras = serie("Iterações", conv.set_index("ano")["iteracoes"], conv["ano"], CORES[0])
        barras["cores"] = [CORES[0] if ok else CORES[7] for ok in conv["convergiu"]]
        return grafico(
            "Iterações até convergir",
            "por ano",
            conv["ano"].tolist(),
            [barras],
            tipo="barras",
            casas=0,
            altura=200,
            marca_ano=False,
            nota=f"Em vermelho, não convergiu: {', '.join(falhas)}."
            if falhas
            else "Todos os anos convergiram.",
        )

    @render.ui
    def c_iteracoes():
        dados = _conv()
        if dados is None:
            return None
        ano = int(input.c_ano() or 0)
        h = dados[1]
        h = h[(h["ano"] == ano) & (h["iteracao"] > 0)]
        if h.empty:
            return ui.p(f"Sem iterações para {ano}.", class_="sec")
        its = sorted(h["iteracao"].unique())
        tab = h.pivot_table(
            index="iteracao",
            columns=["variavel", "regiao", "setor"],
            values="valor",
            aggfunc="last",
        ).ffill()
        fim = tab.iloc[-1].abs()
        # perto de zero a variação relativa não diz nada: fica quem pesa ao menos 1% da variável
        tab = tab.loc[:, fim > 0.01 * fim.groupby(level="variavel").transform("max")]
        desvio = (tab / tab.iloc[-1] - 1) * 100
        piores = desvio.iloc[1:].abs().max().sort_values(ascending=False).index[:6]
        linhas = [
            serie(
                f"{v}, {r}" + ("" if s == "total" else f", {s}"), desvio[(v, r, s)], its, CORES[k]
            )
            for k, (v, r, s) in enumerate(piores)
        ]
        return grafico(
            f"As séries que mais demoraram a assentar em {ano}",
            "% de diferença para o valor final",
            its,
            linhas,
            casas=2,
            altura=260,
            marca_ano=False,
            eixo_x="iteração",
        )

    @render.ui
    def c_tabela():
        dados = _conv()
        if dados is None:
            return None
        return _tabela_html(
            ["Ano", "Iterações", "Convergiu", "Maior variação final", "Variável mais lenta"],
            tabela_convergencia(dados[0]),
            {1, 3},
            alta=True,
        )
