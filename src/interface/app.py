"""Interface do NEMS-BR em Shiny for Python (fase 4: demandas, preços e eletricidade).

Camada fina sobre o núcleo: lê e grava arquivos no repositório (cenários de Brent e
pastas de rodada) e dispara rodadas pelo integrador. Não contém lógica de modelo.

A aba Passagens mostra o que cada módulo recebe e entrega (derivado dos contratos e da
ordem da rodada), a aba Rodar acompanha a rodada módulo a módulo e a aba Passo a passo
executa a rodada em câmera lenta, parando em cada módulo.

Rodar:  nems interface      (ou: shiny run src/interface/app.py)
"""

from __future__ import annotations

import asyncio
import math
import os
import sys
import textwrap
import time
import traceback
from functools import lru_cache
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import colormaps  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "legend.fontsize": 8})
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from shiny import App, reactive, render, ui  # noqa: E402

from interface import passo  # noqa: E402
from interface.diagrama import (  # noqa: E402
    CORES_TIPO,
    CSS,
    JS,
    ROTULO_TIPO,
    svg_arcos,
    svg_matriz,
)
from interface.formato import num as _num  # noqa: E402
from interface.formato import pct as _pct  # noqa: E402
from interface.formato import tabela_html as _tabela_html  # noqa: E402
from nemsbr.entradas import brent  # noqa: E402
from nucleo.contratos import Contrato  # noqa: E402
from nucleo.fluxo import Fluxo, variacao_por_iteracao  # noqa: E402
from nucleo.registro import Registro  # noqa: E402
from nucleo.rodada import Rodada  # noqa: E402

NO_NAVEGADOR = sys.platform == "emscripten"  # versão on-line (Shinylive / GitHub Pages)


def _achar_raiz() -> Path:
    if "NEMS_RAIZ" in os.environ:
        return Path(os.environ["NEMS_RAIZ"])
    aqui = Path(__file__).resolve().parent
    if (aqui / "config").exists():  # pacote do Shinylive: tudo ao lado do app.py
        return aqui
    return aqui.parents[1]


RAIZ = _achar_raiz()
_MAPA_CALOR = colormaps["YlOrRd"]
AVISO_SINTETICO = (
    "Cenários sintéticos, gerados por código para testar o sistema. Não são projeção de preço."
)
AVISO_ONLINE = (
    "Versão on-line: o modelo roda no seu navegador. Cenários salvos e rodadas ficam só "
    "nesta aba e somem ao recarregar a página."
)


def _rodadas() -> list[str]:
    pasta = RAIZ / "rodadas"
    if not pasta.exists():
        return []
    return sorted(
        (p.name for p in pasta.iterdir() if (p / "manifesto.yaml").exists()), reverse=True
    )


CONFIG_PADRAO = "config/rodadas/fase4.yaml"


def _filtrar(sel: pd.DataFrame, setores, regioes) -> pd.DataFrame:
    if setores:
        sel = sel[sel["setor"].isin(list(setores))]
    if regioes:
        sel = sel[sel["regiao"].isin(list(regioes))]
    return sel


VARIAVEIS_PADRAO = [
    "comercio_volume",
    "transporte_volume",
    "comercio_valor",
    "iem_preco_petroleo",
    "brent",
]
MAX_SETORES_PADRAO = 4
SETORES_PADRAO = {
    "comercio_volume": [
        "oleo_diesel_importacao",
        "gasolina_a_importacao",
        "petroleo_exportacao",
        "petroleo_importacao",
    ],
    "refino_producao": ["oleo_diesel", "gasolina_a", "querosene_de_aviacao", "glp"],
    "eletricidade_geracao": ["hidro", "termica", "eolica", "solar"],
    "demanda_final_fonte": ["eletricidade", "gas_natural", "glp", "lenha"],
    "gas_preco": ["suprimento", "industrial", "residencial", "gnl"],
    "gas_oferta": ["nacional", "gasoduto", "gnl"],
    "eletricidade_tarifa": ["residencial", "comercial", "industrial", "rural"],
    "eletricidade_custo": ["existente", "variavel", "capacidade_nova", "total"],
}


def _configs() -> list[str]:
    """As rodadas do WEPS só aparecem com o pacote do IEO2023 importado (build/weps), que não
    vai para a versão on-line."""
    tem_weps = (RAIZ / "build" / "weps" / "barramento_ieo2023_r.parquet").exists()
    return sorted(
        str(p.relative_to(RAIZ))
        for p in (RAIZ / "config" / "rodadas").glob("*.yaml")
        if tem_weps or not p.name.startswith("weps")
    )


def _rotulos() -> dict[str, str]:
    reg = Registro.carregar(RAIZ / "config")
    return {n: f"{v.descricao} ({v.unidade})" for n, v in reg.variaveis.items()}


def _rotulo_rodada(rid: str) -> str:
    """'20261215-140233-621830_mvp_fase1' -> '14:02:33 mvp_fase1'."""
    partes = rid.split("_", 1)
    carimbo = partes[0].split("-")
    if len(carimbo) >= 2 and len(carimbo[1]) == 6:
        h = carimbo[1]
        return f"{h[:2]}:{h[2:4]}:{h[4:]} {partes[1] if len(partes) > 1 else ''}".strip()
    return rid


def _estilo(ax, titulo: str, unidade: str = "") -> None:
    ax.set_title(textwrap.fill(titulo, 60), loc="left", fontsize=10)
    ax.set_ylabel(unidade)
    ax.grid(alpha=0.3)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)


def _tabela_convergencia(conv: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Ano": conv["ano"],
            "Iterações": conv["iteracoes"],
            "Convergiu": conv["convergiu"].map({True: "sim", False: "NÃO"}),
            "Maior variação final (%)": (conv["variacao_max"] * 100).round(4),
            "Variável mais lenta": conv["variavel_mais_lenta"],
        }
    )


@lru_cache(maxsize=32)
def _registro() -> Registro:
    return Registro.carregar(RAIZ / "config")


@lru_cache(maxsize=32)
def _fluxo_config(cfg: str) -> Fluxo:
    return Fluxo.de_config(cfg, RAIZ)


def _manifesto(rid: str) -> dict:
    return yaml.safe_load((RAIZ / "rodadas" / rid / "manifesto.yaml").read_text(encoding="utf-8"))


@lru_cache(maxsize=32)
def _fluxo_rodada(rid: str) -> Fluxo:
    """A estrutura com que a rodada foi feita: os contratos gravados no manifesto ou, nas
    rodadas antigas, a configuração de mesmo nome."""
    man = _manifesto(rid)
    contratos = [m.get("contrato") for m in man.get("modulos", [])]
    if contratos and all(contratos):
        reg = _registro()
        return Fluxo.de_contratos([Contrato.carregar(RAIZ / c, reg) for c in contratos])
    return _fluxo_config(man.get("config") or f"config/rodadas/{man['nome']}.yaml")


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
    r, g, b, _ = _MAPA_CALOR(t)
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


# --------------------------------------------------------------------------- UI
aba_brent = ui.nav_panel(
    "Cenários de Brent",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_select("brent_existente", "Abrir cenário salvo", choices=[]),
            ui.input_action_button("brent_abrir", "Abrir"),
            ui.hr(),
            ui.h6("Gerar cenário sintético"),
            ui.input_numeric("b_inicio", "Ano inicial", 2025),
            ui.input_numeric("b_fim", "Ano final", 2050),
            ui.input_numeric("b_nivel", "Nível inicial (USD/bbl)", 70),
            ui.input_numeric("b_lp", "Nível de longo prazo (USD/bbl)", 70),
            ui.input_slider("b_vel", "Velocidade de ajuste", 0, 1, 0.3, step=0.05),
            ui.input_slider("b_vol", "Volatilidade anual", 0, 0.5, 0.15, step=0.01),
            ui.input_numeric("b_semente", "Semente", 1),
            ui.input_action_button("brent_gerar", "Gerar prévia", class_="btn-primary"),
            ui.hr(),
            ui.input_text("brent_nome", "Nome para salvar", "meu_cenario"),
            ui.input_action_button("brent_salvar", "Salvar cenário", class_="btn-success"),
            width=300,
        ),
        ui.div(AVISO_ONLINE, class_="alert alert-info") if NO_NAVEGADOR else None,
        ui.p(ui.em(AVISO_SINTETICO)),
        ui.output_text("brent_status"),
        ui.output_plot("brent_grafico", height="320px"),
        ui.p("Os valores da tabela podem ser editados antes de salvar (duplo clique na célula)."),
        ui.output_data_frame("brent_tabela"),
    ),
)

aba_rodar = ui.nav_panel(
    "Rodar",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_select("r_config", "Configuração", choices=[]),
            ui.input_select("r_brent", "Cenário de Brent", choices=[]),
            ui.input_select(
                "r_hidrologia",
                "Hidrologia (fase 4)",
                choices={
                    "mlt": "MLT (média de longo termo)",
                    "2025": "Observada em 2025",
                    "0.8": "Seca: 80% da MLT",
                    "1.2": "Úmida: 120% da MLT",
                },
                selected="mlt",
            ),
            ui.input_numeric(
                "r_pib_delta", "Crescimento do PIB além do PDE (p.p. ao ano, fase 4)", 0, step=0.5
            ),
            ui.input_action_button("r_rodar", "Rodar", class_="btn-primary"),
            width=300,
        ),
        ui.layout_columns(
            ui.card(
                ui.card_header("Acompanhamento da rodada"),
                ui.div(
                    "Escolha a configuração e o cenário e clique em Rodar. Durante a rodada, o "
                    "módulo que está rodando fica em amarelo e as passagens que ele recebe se "
                    "movem.",
                    id="r-status",
                    class_="nems-status",
                ),
                ui.div(id="r-anos", class_="nems-anos"),
                ui.div(ui.output_ui("r_diagrama"), class_="nems-rolagem"),
                ui.p(
                    ui.em("Clique num módulo para ver as passagens dele na aba Passagens."),
                    class_="small text-muted",
                ),
            ),
            ui.card(
                ui.card_header("Resultado"),
                ui.output_ui("r_resumo"),
                ui.output_data_frame("r_convergencia"),
            ),
            col_widths=(7, 5),
        ),
    ),
)

aba_passagens = ui.nav_panel(
    "Passagens",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_select("p_rodada", "Rodada", choices={"": "— só a estrutura —"}),
            ui.panel_conditional(
                "input.p_rodada === ''",
                ui.input_select("p_config", "Configuração", choices=[]),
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

aba_resultados = ui.nav_panel(
    "Resultados",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_selectize(
                "res_rodadas", "Rodadas (compare várias)", choices=[], multiple=True
            ),
            ui.input_select("res_variavel", "Variável", choices=[]),
            ui.input_selectize("res_regioes", "Regiões", choices=[], multiple=True),
            ui.input_selectize("res_setores", "Setores", choices=[], multiple=True),
            width=320,
        ),
        ui.output_plot("res_grafico", height="480px"),
        ui.output_data_frame("res_tabela"),
    ),
)

aba_convergencia = ui.nav_panel(
    "Convergência",
    ui.layout_sidebar(
        ui.sidebar(
            ui.input_select("c_rodada", "Rodada", choices=[]),
            ui.input_numeric("c_ano", "Ano para ver as iterações", 2030),
            width=300,
        ),
        ui.output_plot("c_grafico", height="300px"),
        ui.output_plot("c_iteracoes", height="300px"),
        ui.output_data_frame("c_tabela"),
    ),
)

app_ui = ui.page_navbar(
    aba_brent,
    aba_rodar,
    passo.ui_aba(),
    aba_passagens,
    aba_resultados,
    aba_convergencia,
    title="NEMS-BR · fase 4",
    id="abas",
    header=ui.head_content(ui.tags.style(CSS + passo.CSS), ui.tags.script(JS)),
)


# ----------------------------------------------------------------------- servidor
def server(input, output, session):
    previa = reactive.value(None)  # (DataFrame, ParametrosBrent | None, origem)
    versao = reactive.value(0)  # muda quando cenários ou rodadas são gravados
    nova_rodada = reactive.value(None)  # id da rodada recém-terminada, para abrir em Passagens

    @reactive.effect
    def _atualizar_listas():
        versao()
        cenarios = brent.listar(RAIZ)
        rodadas = _rodadas()
        configs = _configs()
        with reactive.isolate():
            atuais = {
                "brent_existente": input.brent_existente(),
                "r_brent": input.r_brent(),
                "r_config": input.r_config(),
                "s_brent": input.s_brent(),
                "s_config": input.s_config(),
                "res_rodadas": list(input.res_rodadas() or []),
                "p_rodada": input.p_rodada(),
                "p_config": input.p_config(),
                "nova": nova_rodada(),
            }

        def manter(atual, opcoes, padrao=None):
            return atual if atual in opcoes else (padrao or (opcoes[0] if opcoes else None))

        ui.update_select(
            "brent_existente",
            choices=cenarios,
            selected=manter(atuais["brent_existente"], cenarios),
        )
        ui.update_select(
            "r_brent",
            choices=cenarios,
            selected=manter(
                atuais["r_brent"], cenarios, "referencia" if "referencia" in cenarios else None
            ),
        )
        ui.update_select(
            "r_config",
            choices=configs,
            selected=manter(
                atuais["r_config"], configs, CONFIG_PADRAO if CONFIG_PADRAO in configs else None
            ),
        )
        ui.update_select(
            "s_brent",
            choices=cenarios,
            selected=manter(
                atuais["s_brent"], cenarios, "referencia" if "referencia" in cenarios else None
            ),
        )
        ui.update_select(
            "s_config",
            choices=configs,
            selected=manter(
                atuais["s_config"], configs, CONFIG_PADRAO if CONFIG_PADRAO in configs else None
            ),
        )
        manter_rod = [r for r in atuais["res_rodadas"] if r in rodadas]
        ui.update_selectize(
            "res_rodadas",
            choices=rodadas,
            selected=rodadas[:1] + [r for r in manter_rod if r not in rodadas[:1]],
        )
        ui.update_select("c_rodada", choices=rodadas, selected=rodadas[0] if rodadas else None)
        p_sel = atuais["nova"] or atuais["p_rodada"]
        ui.update_select(
            "p_rodada",
            choices={"": "— só a estrutura —", **{r: _rotulo_rodada(r) for r in rodadas}},
            selected=p_sel if p_sel in rodadas else (rodadas[0] if rodadas else ""),
        )
        ui.update_select(
            "p_config",
            choices=configs,
            selected=manter(
                atuais["p_config"], configs, CONFIG_PADRAO if CONFIG_PADRAO in configs else None
            ),
        )

    # --- Brent ---------------------------------------------------------------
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
            previa.set((brent.gerar(p), p, "prévia não salva"))
        except (ValueError, TypeError) as e:
            ui.notification_show(f"Parâmetros inválidos: {e}", type="error")

    @reactive.effect
    @reactive.event(input.brent_abrir)
    def _abrir():
        nome = input.brent_existente()
        if nome:
            serie, meta = brent.carregar(nome, RAIZ)
            p = meta.get("parametros")
            previa.set((serie, brent.ParametrosBrent(**p) if p else None, f"cenário '{nome}'"))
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

    @render.plot
    def brent_grafico():
        fig, ax = plt.subplots(figsize=(9, 3.2), layout="tight")
        versao()
        for nome in brent.listar(RAIZ):
            s, _ = brent.carregar(nome, RAIZ)
            ax.plot(s["ano"], s["valor"], color="0.75", lw=1)
            ax.annotate(nome, (s["ano"].iloc[-1], s["valor"].iloc[-1]), fontsize=8, color="0.5")
        serie = _serie_editada() if previa() is not None else None
        if serie is not None:
            ax.plot(serie["ano"], serie["valor"], lw=2.2, color="#1f6feb", label=previa()[2])
            ax.legend(frameon=False, loc="upper left")
        _estilo(ax, "Brent, média anual", "USD/bbl")
        return fig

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
            caminho = brent.salvar(input.brent_nome(), serie, params, RAIZ, editado=editado)
        except ValueError as e:
            ui.notification_show(str(e), type="error")
            return
        ui.notification_show(f"Cenário salvo em {caminho.relative_to(RAIZ)}", type="message")
        versao.set(versao() + 1)

    # --- Passo a passo ---------------------------------------------------------
    def _passo_terminou(pasta: Path) -> None:
        nova_rodada.set(pasta.name)
        versao.set(versao() + 1)

    passo.servidor(
        input, session, raiz=RAIZ, fluxo_config=_fluxo_config, ao_terminar=_passo_terminou
    )

    # --- Rodar ---------------------------------------------------------------
    ultima = reactive.value(None)

    @render.ui
    def r_diagrama():
        cfg = input.r_config()
        if not cfg:
            return None
        try:
            return ui.HTML(svg_arcos(_fluxo_config(cfg), "r"))
        except Exception as e:  # contrato quebrado: mostra o erro em vez do desenho
            return ui.div(f"Não deu para montar as passagens: {e}", class_="text-danger")

    @reactive.effect
    @reactive.event(input.r_rodar)
    async def _rodar():
        cfg, cen = input.r_config(), input.r_brent()
        if not cfg or not cen:
            ui.notification_show("Escolha a configuração e o cenário de Brent.", type="warning")
            return
        entradas = {
            "cenario_brent": cen,
            "hidrologia": input.r_hidrologia(),
            "pib_delta": float(input.r_pib_delta() or 0),
        }
        inicio = time.monotonic()
        try:
            rodada = Rodada(cfg, RAIZ, entradas)
            fluxo = _fluxo_config(cfg)
        except Exception as e:
            ui.notification_show(f"A rodada falhou: {e}", type="error", duration=None)
            traceback.print_exc()
            return
        recebe = {}
        for m in fluxo.modulos:
            de = {}
            for p in fluxo.entradas(m):
                de.setdefault(p.de, p.tipo)
            recebe[m] = ", ".join(f"{k}{' ↻' if t == 'retorno' else ''}" for k, t in de.items())

        enviar = session.send_custom_message
        await enviar("nems_inicio", {"prefixo": "r", "anos": rodada.anos})
        n_anos, feitos, ultimo, var_ant = len(rodada.anos), 0, 0.0, None
        status = []
        try:
            with ui.Progress(min=0, max=n_anos) as prog:
                prog.set(0, message="Rodando o modelo…", detail=f"0 de {n_anos} anos")
                for ev in rodada.passos():
                    if ev.tipo == "modulo":
                        agora = time.monotonic()
                        if agora - ultimo < 0.06:  # não inunda o navegador de mensagens
                            continue
                        ultimo = agora
                        await enviar(
                            "nems_passo",
                            {
                                "prefixo": "r",
                                "ano": ev.ano,
                                "iteracao": ev.iteracao,
                                "modulo": ev.modulo,
                                "indice": ev.indice,
                                "total": ev.total,
                                "recebe": recebe.get(ev.modulo, ""),
                                "variacao": _pct(var_ant) if var_ant is not None else None,
                            },
                        )
                        await asyncio.sleep(0)
                    elif ev.tipo == "iteracao":
                        var_ant = ev.variacao
                    elif ev.tipo == "ano":
                        feitos, var_ant = feitos + 1, None
                        status.append(ev.status)
                        await enviar(
                            "nems_ano",
                            {
                                "prefixo": "r",
                                "ano": ev.ano,
                                "iteracoes": ev.iteracao,
                                "convergiu": bool(ev.status.convergiu),
                            },
                        )
                        prog.set(feitos, detail=f"{feitos} de {n_anos} anos")
                        await asyncio.sleep(0)
            pasta = rodada.pasta
        except Exception as e:  # mostra o erro do núcleo na interface
            await enviar(
                "nems_fim",
                {
                    "prefixo": "r",
                    "texto": f'<b style="color:#d1242f">A rodada falhou</b>: {escape(str(e))}',
                },
            )
            ui.notification_show(f"A rodada falhou: {e}", type="error", duration=None)
            traceback.print_exc()
            return
        nao = [s.ano for s in status if not s.convergiu]
        media = sum(s.iteracoes for s in status) / max(len(status), 1)
        texto = (
            f"<b>Concluída</b> em {time.monotonic() - inicio:.0f} s: {n_anos} anos, "
            f"{media:.1f} iterações por ano em média · "
            + (
                "todos os anos convergiram."
                if not nao
                else f'<b style="color:#d1242f">não convergiram: {", ".join(map(str, nao))}</b>'
            )
        )
        await enviar("nems_fim", {"prefixo": "r", "texto": texto})
        ultima.set(pasta)
        nova_rodada.set(pasta.name)
        versao.set(versao() + 1)

    @reactive.effect
    @reactive.event(input.r_ver_passagens)
    def _ver_passagens():
        pasta = ultima()
        if pasta is not None:
            ui.update_select("p_rodada", selected=pasta.name)
        ui.update_navset("abas", selected="Passagens")

    @reactive.effect
    @reactive.event(input.r_clique)
    def _clique_rodar():
        if input.r_config() and input.r_config() != input.p_config():
            ui.update_select("p_config", selected=input.r_config())
        ui.update_select("p_modulo", selected=input.r_clique())
        ui.update_navset("abas", selected="Passagens")

    @render.ui
    def r_resumo():
        pasta = ultima()
        if pasta is None:
            return ui.p("Escolha a configuração e o cenário e clique em Rodar.")
        man = yaml.safe_load((pasta / "manifesto.yaml").read_text(encoding="utf-8"))
        ok = man["convergencia"]["todos_os_anos_convergiram"]
        return ui.div(
            ui.h5("Convergiu em todos os anos" if ok else "Algum ano NÃO convergiu"),
            ui.p(
                f"Rodada {man['id']} · anos {man['anos'][0]}–{man['anos'][1]} · "
                f"Brent: {man['entradas'].get('cenario_brent')}"
            ),
            ui.input_action_button(
                "r_ver_passagens", "Ver as passagens desta rodada", class_="btn-outline-primary"
            ),
        )

    @render.data_frame
    def r_convergencia():
        pasta = ultima()
        if pasta is None:
            return None
        return render.DataGrid(
            _tabela_convergencia(pd.read_parquet(pasta / "convergencia.parquet"))
        )

    # --- Passagens -----------------------------------------------------------
    @reactive.calc
    def _p_fluxo() -> Fluxo | None:
        rid, cfg = input.p_rodada(), input.p_config()
        try:
            if rid:
                return _fluxo_rodada(rid)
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
        pasta = RAIZ / "rodadas" / rid
        return (
            pd.read_parquet(pasta / "estado.parquet"),
            pd.read_parquet(pasta / "historico.parquet"),
            pd.read_parquet(pasta / "convergencia.parquet"),
            _manifesto(rid),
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
        var = _registro().variaveis.get(nome)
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
        tab = variacao_por_iteracao(hist, ano, _registro())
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

    # --- Resultados ----------------------------------------------------------
    @reactive.calc
    def _estados() -> pd.DataFrame:
        versao()
        partes = []
        for rid in input.res_rodadas() or []:
            df = pd.read_parquet(RAIZ / "rodadas" / rid / "estado.parquet")
            partes.append(df.assign(rodada=rid))
        return pd.concat(partes) if partes else pd.DataFrame()

    @reactive.effect
    def _variaveis():
        df = _estados()
        if df.empty:
            return
        rot = _rotulos()
        nomes = sorted(df["variavel"].unique())
        with reactive.isolate():
            atual = input.res_variavel()
        padrao = (
            atual if atual in nomes else next((n for n in VARIAVEIS_PADRAO if n in nomes), None)
        )
        ui.update_select("res_variavel", choices={n: rot.get(n, n) for n in nomes}, selected=padrao)

    @reactive.effect
    def _setores():
        df, var = _estados(), input.res_variavel()
        if df.empty or not var:
            return
        sel = df[df["variavel"] == var]
        setores = sorted(sel["setor"].unique())
        saldos = [s for s in setores if s.startswith("saldo_")]
        preferidos = [x for x in SETORES_PADRAO.get(var, []) if x in setores]
        ui.update_selectize(
            "res_setores",
            choices=setores,
            selected=preferidos or saldos or setores[:MAX_SETORES_PADRAO],
        )
        regioes = sorted(sel["regiao"].unique(), key=lambda r: (r != "BR", r))
        ui.update_selectize(
            "res_regioes", choices=regioes, selected=["BR"] if "BR" in regioes else regioes[:1]
        )

    @render.plot
    def res_grafico():
        df, var = _estados(), input.res_variavel()
        fig, ax = plt.subplots(figsize=(9, 4.6), layout="tight")
        if df.empty or not var:
            ax.text(
                0.5, 0.5, "Escolha uma rodada e uma variável", ha="center", transform=ax.transAxes
            )
            ax.axis("off")
            return fig
        sel = _filtrar(df[df["variavel"] == var], input.res_setores(), input.res_regioes())
        varias_rodadas = sel["rodada"].nunique() > 1
        varias_regioes = sel["regiao"].nunique() > 1
        for (rid, reg, setor), g in sel.groupby(["rodada", "regiao", "setor"]):
            partes = ([_rotulo_rodada(rid)] if varias_rodadas else []) + (
                [f"{reg}/{setor}"] if varias_regioes else [setor]
            )
            ax.plot(g["ano"], g["valor"], marker="o", ms=3, label=" · ".join(partes))
        _estilo(ax, _rotulos().get(var, var))
        ax.legend(frameon=False, fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5))
        return fig

    @render.data_frame
    def res_tabela():
        df, var = _estados(), input.res_variavel()
        if df.empty or not var:
            return None
        sel = _filtrar(df[df["variavel"] == var], input.res_setores(), input.res_regioes())
        tab = sel.pivot_table(index="ano", columns=["rodada", "regiao", "setor"], values="valor")
        tab.columns = [" · ".join(map(str, c)) for c in tab.columns]
        return render.DataGrid(tab.reset_index().round(3))

    # --- Convergência --------------------------------------------------------
    @reactive.calc
    def _conv():
        rid = input.c_rodada()
        if not rid:
            return None
        pasta = RAIZ / "rodadas" / rid
        return pd.read_parquet(pasta / "convergencia.parquet"), pd.read_parquet(
            pasta / "historico.parquet"
        )

    @render.plot
    def c_grafico():
        fig, ax = plt.subplots(figsize=(9, 3), layout="tight")
        dados = _conv()
        if dados is None:
            ax.axis("off")
            return fig
        conv = dados[0]
        cores = ["#1f6feb" if c else "#d1242f" for c in conv["convergiu"]]
        ax.bar(conv["ano"], conv["iteracoes"], color=cores)
        ax.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        _estilo(ax, "Iterações até convergir (vermelho = não convergiu)", "iterações")
        return fig

    @render.plot
    def c_iteracoes():
        fig, ax = plt.subplots(figsize=(9, 3), layout="tight")
        dados = _conv()
        if dados is None:
            ax.axis("off")
            return fig
        hist = dados[1]
        ano = int(input.c_ano() or 0)
        h = hist[(hist["ano"] == ano) & (hist["iteracao"] > 0)]
        if h.empty:
            ax.text(0.5, 0.5, f"Sem dados para {ano}", ha="center", transform=ax.transAxes)
            ax.axis("off")
            return fig
        for (v, r, s), g in h.groupby(["variavel", "regiao", "setor"]):
            base = g["valor"].iloc[-1] or 1.0
            desvio = (g["valor"] / base - 1) * 100
            ax.plot(g["iteracao"], desvio, marker="o", ms=3, label=f"{v} {r}/{s}")
        ax.axhline(0, color="0.4", lw=0.8)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel("iteração")
        _estilo(ax, f"Iterações em {ano}: desvio em relação ao valor final", "desvio (%)")
        ax.legend(frameon=False, loc="center left", bbox_to_anchor=(1.01, 0.5))
        return fig

    @render.data_frame
    def c_tabela():
        dados = _conv()
        return None if dados is None else render.DataGrid(_tabela_convergencia(dados[0]))


app = App(app_ui, server)
