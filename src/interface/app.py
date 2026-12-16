"""Interface do NEMS-BR em Shiny for Python (fase 4: demandas, preços e eletricidade).

Camada fina sobre o núcleo: lê e grava arquivos no repositório (cenários de Brent e
pastas de rodada) e dispara rodadas pelo integrador. Não contém lógica de modelo.

Rodar:  nems interface      (ou: shiny run src/interface/app.py)
"""

from __future__ import annotations

import os
import sys
import textwrap
import traceback
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402

plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "legend.fontsize": 8})
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from shiny import App, reactive, render, ui  # noqa: E402

from nemsbr.entradas import brent  # noqa: E402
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
        ui.output_ui("r_resumo"),
        ui.output_data_frame("r_convergencia"),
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
    aba_resultados,
    aba_convergencia,
    title="NEMS-BR · fase 4",
    id="abas",
)


# ----------------------------------------------------------------------- servidor
def server(input, output, session):
    previa = reactive.value(None)  # (DataFrame, ParametrosBrent | None, origem)
    versao = reactive.value(0)  # muda quando cenários ou rodadas são gravados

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
                "res_rodadas": list(input.res_rodadas() or []),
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
        manter_rod = [r for r in atuais["res_rodadas"] if r in rodadas]
        ui.update_selectize(
            "res_rodadas",
            choices=rodadas,
            selected=rodadas[:1] + [r for r in manter_rod if r not in rodadas[:1]],
        )
        ui.update_select("c_rodada", choices=rodadas, selected=rodadas[0] if rodadas else None)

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

    # --- Rodar ---------------------------------------------------------------
    ultima = reactive.value(None)

    @reactive.effect
    @reactive.event(input.r_rodar)
    def _rodar():
        cfg, cen = input.r_config(), input.r_brent()
        if not cfg or not cen:
            ui.notification_show("Escolha a configuração e o cenário de Brent.", type="warning")
            return
        try:
            with ui.Progress() as prog:
                prog.set(message="Rodando o modelo…")
                entradas = {
                    "cenario_brent": cen,
                    "hidrologia": input.r_hidrologia(),
                    "pib_delta": float(input.r_pib_delta() or 0),
                }
                pasta = Rodada(cfg, RAIZ, entradas).executar()
        except Exception as e:  # mostra o erro do núcleo na interface
            ui.notification_show(f"A rodada falhou: {e}", type="error", duration=None)
            traceback.print_exc()
            return
        ultima.set(pasta)
        versao.set(versao() + 1)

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
        )

    @render.data_frame
    def r_convergencia():
        pasta = ultima()
        if pasta is None:
            return None
        return render.DataGrid(
            _tabela_convergencia(pd.read_parquet(pasta / "convergencia.parquet"))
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
