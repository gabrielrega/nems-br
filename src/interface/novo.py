"""Novo cenário: escolher o que muda, ver o resumo e rodar; ou pedir uma comparação pronta."""

from __future__ import annotations

import shlex
from html import escape
from pathlib import Path

from shiny import reactive, render, ui

from interface import catalogo
from interface.catalogo import Cenario
from interface.entradas import (
    COMPARACOES,
    CONFIG_PADRAO,
    DESCRICOES,
    ENTRADAS,
    TEMAS,
    Entrada,
    configs_por_grupo,
    ler_config,
    mudancas,
    nome_automatico,
    normalizar,
    opcoes,
    padroes,
    texto_mudanca,
)
from interface.fila import Item
from interface.tela import FILA, MAX_COMPARADOS, RAIZ, Tela, pasta, versao_atual
from nucleo import execucao


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel(
        "Novo cenário",
        ui.div(
            ui.div(
                ui.div(
                    ui.input_select("r_config", "Modelo", choices=[]),
                    ui.output_ui("r_descricao"),
                    class_="n-topo",
                ),
                ui.output_ui("r_campos"),
                class_="folha",
            ),
            ui.div(
                ui.div(ui.output_ui("r_lote")),
                ui.div(
                    ui.h3("Seu cenário"),
                    ui.output_ui("r_resumo"),
                    ui.input_text("r_titulo", "Nome (opcional)", placeholder="O que ele muda"),
                    ui.input_action_button("r_rodar", "Rodar cenário", class_="btn-primary"),
                    ui.output_ui("r_rodape"),
                    class_="folha resumo",
                ),
                ui.output_ui("r_prontas"),
                class_="pilha",
            ),
            class_="novo",
        ),
    )


def _tempo(s: float) -> str:
    return f"{s:.0f} s" if s < 90 else f"{s / 60:.0f} min"


def _campo(chave: str, padrao: str, valor: str) -> ui.Tag:
    e = ENTRADAS.get(chave) or Entrada(chave, "outras", chave, chave)
    ops = opcoes(RAIZ, chave, padrao)
    iid = f"n_{chave}"
    ajuda = e.ajuda
    if ops:
        if valor not in ops:
            ops = {
                valor: ", ".join([casas_livres(valor), *([e.numero] if e.numero else [])]),
                **ops,
            }
        rot = e.rotulo
        if e.numero:  # lista com número livre
            ctl = ui.input_selectize(
                iid, rot, choices=ops, selected=valor, options={"create": True, "persist": False}
            )
            ajuda = (ajuda + " " if ajuda else "") + f"Aceita um número ({e.numero})."
        else:
            ctl = ui.input_select(iid, rot, choices=ops, selected=valor)
    elif e.numero:
        ctl = ui.input_numeric(iid, f"{e.rotulo} ({e.numero})", _num(valor), step=e.passo)
    else:
        ctl = ui.input_text(iid, e.rotulo, valor)
    return ui.div(
        ctl, ui.p(ajuda, class_="n-ajuda") if ajuda else None, class_="n-campo", data_chave=chave
    )


def _num(v: str) -> float | int:
    x = float(v)
    return int(x) if x.is_integer() else x


def casas_livres(v: str) -> str:
    return v.replace(".", ",")


def servidor(input, output, session, tela: Tela) -> None:
    lote = reactive.value([])  # os Itens do último pedido desta sessão
    pulso = reactive.value(0)
    externa = reactive.value(None)  # rodada em andamento, venha de onde vier

    @reactive.effect
    def _configs():
        grupos = configs_por_grupo(RAIZ)
        ui.update_select("r_config", choices=grupos, selected=CONFIG_PADRAO)

    @reactive.effect
    def _partida():
        p = tela.partida()
        if p is not None:
            ui.update_select("r_config", selected=p[0])

    @render.ui
    def r_descricao():
        cfg = input.r_config()
        if not cfg:
            return None
        c = ler_config(RAIZ, cfg)
        texto = " ".join(str(c.get("descricao", "")).split())
        frase = DESCRICOES.get(Path(cfg).stem) or texto.split(". ")[0].rstrip(".") + "."
        anos = c["anos"]
        inicio = str(anos["inicio"]).format(**(c.get("entradas") or {}))
        return ui.p(
            f"De {inicio} a {anos['fim']}, {len(c['modulos'])} módulos. ",
            ui.span(frase, title=texto),
            class_="sec peq",
        )

    @render.ui
    def r_campos():
        cfg = input.r_config()
        if not cfg:
            return None
        base = padroes(RAIZ, cfg)
        if not base:
            return ui.p("Este modelo não tem opções: é só rodar.", class_="sec")
        tela.versao()  # um Brent novo entra na lista
        p = tela.partida()
        if p is not None and p[0] == cfg:
            valores = {**base, **p[1]}
        else:
            with reactive.isolate():
                valores = {**base, **{k: v for k, v in _lidos(base).items() if v is not None}}
        temas: dict[str, list] = {t: [] for t in TEMAS}
        ordem = list(ENTRADAS)
        for k in sorted(base, key=lambda k: ordem.index(k) if k in ordem else 99):
            e = ENTRADAS.get(k)
            temas[e.tema if e else "outras"].append(_campo(k, base[k], normalizar(valores[k])))
        return ui.div(
            *[
                ui.div(ui.h3(TEMAS[t]), ui.div(*cs, class_="n-campos"), class_="n-tema")
                for t, cs in temas.items()
                if cs
            ]
        )

    def _lidos(base: dict) -> dict[str, str | None]:
        """O que está nos campos; None nos que o navegador ainda não mandou."""
        out = {}
        for k in base:
            campo = input[f"n_{k}"]
            v = campo() if campo.is_set() else None
            out[k] = None if v in (None, "") else normalizar(str(v).strip().replace(",", "."))
        return out

    @reactive.calc
    def _entradas() -> dict[str, str]:
        cfg = input.r_config()
        if not cfg:
            return {}
        base = padroes(RAIZ, cfg)
        return {k: base[k] if v is None else v for k, v in _lidos(base).items()}

    @reactive.calc
    def _mudou() -> dict[str, str]:
        cfg = input.r_config()
        return mudancas(_entradas(), padroes(RAIZ, cfg)) if cfg else {}

    @reactive.effect
    async def _realce():
        await session.send_custom_message("nems_mudou", list(_mudou()))

    @reactive.calc
    def _igual() -> Cenario | None:
        cfg = input.r_config()
        return catalogo.procurar(tela.cenarios(), cfg, _entradas(), versao_atual()) if cfg else None

    @render.ui
    def r_resumo():
        mud = _mudou()
        if not mud:
            return ui.p(
                "Tudo no padrão: este é o cenário de referência. Mude um campo ao lado para criar "
                "outro.",
                class_="sec peq",
                style="margin:6px 0 12px",
            )
        return ui.div(
            ui.tags.ul(*[ui.tags.li(_maiuscula(texto_mudanca(k, v))) for k, v in mud.items()]),
            ui.tags.button(
                "Voltar tudo ao padrão",
                class_="liga",
                style="margin:-6px 0 10px -7px",
                **{"data-acao": "padrao"},
            ),
        )

    @reactive.effect
    def _sugestao():
        cfg = input.r_config()
        if cfg:
            ui.update_text("r_titulo", placeholder=nome_automatico(RAIZ, cfg, _entradas()))

    @render.ui
    def r_rodape():
        cfg = input.r_config()
        if not cfg:
            return None
        igual = _igual()
        dur = catalogo.duracao_tipica(tela.cenarios(), cfg)
        cmd = f"nems rodar {cfg}" + "".join(
            f" --entrada {shlex.quote(f'{k}={v}')}" for k, v in _mudou().items()
        )
        return ui.div(
            ui.p(
                f"Já rodado como “{igual.titulo}”. ",
                ui.tags.button(
                    "Ver no Painel", class_="liga", **{"data-acao": "ver", "data-valor": igual.id}
                ),
                class_="aviso",
            )
            if igual
            else None,
            ui.p(
                f"Costuma levar {_tempo(dur)} neste computador. " if dur else "",
                "Pode fechar a página: a rodada continua.",
                class_="n-ajuda",
                style="margin-top:8px",
            ),
            ui.tags.details(
                ui.tags.summary("Rodar pelo terminal", class_="peq"),
                ui.HTML(f'<pre class="comando">{escape(cmd)}</pre>'),
                style="margin-top:8px",
            ),
        )

    @render.ui
    def r_prontas():
        if input.r_config() != CONFIG_PADRAO:
            return None
        return ui.div(
            ui.h3("Comparações prontas"),
            ui.p(
                "Rodam a referência e duas variações de uma entrada só e abrem as três no Painel. "
                "O que já foi rodado é aproveitado.",
                class_="sec peq",
                style="margin:4px 0 0",
            ),
            ui.div(
                *[
                    ui.tags.button(
                        c.titulo,
                        ui.tags.small(ENTRADAS[c.entrada].rotulo),
                        type="button",
                        **{"data-acao": "comparacao", "data-valor": c.chave},
                    )
                    for c in COMPARACOES
                ],
                class_="prontas",
            ),
            class_="folha",
        )

    # --- pedidos ------------------------------------------------------------------
    def _pedir(cfg: str, pedidos: list[tuple[dict, str]], aproveitar: bool) -> None:
        with reactive.isolate():
            prontos, base = tela.cenarios(), padroes(RAIZ, cfg)
        versao = versao_atual()
        itens = []
        for ent, titulo in pedidos:
            cheio = {**base, **ent}
            igual = catalogo.procurar(prontos, cfg, cheio, versao) if aproveitar else None
            it = Item(cfg, mudancas(cheio, base), titulo)
            if igual:
                it.id, it.pronto = igual.id, True
            itens.append(it)
        lote.set(itens)
        FILA.adicionar([i for i in itens if not i.pronto])
        tela.avisar()

    @reactive.effect
    @reactive.event(input.r_rodar)
    def _rodar():
        cfg = input.r_config()
        if not cfg:
            return
        for k, v in _entradas().items():
            e = ENTRADAS.get(k)
            if e and e.numero and v not in opcoes(RAIZ, k, ""):
                try:
                    float(v)
                except ValueError:
                    ui.notification_show(
                        f"{e.rotulo}: use uma opção da lista ou um número, e não “{v}”.",
                        type="error",
                    )
                    return
        _pedir(cfg, [(_entradas(), input.r_titulo().strip())], aproveitar=False)
        ui.update_text("r_titulo", value="")

    @reactive.effect
    @reactive.event(input.acao)
    def _acao():
        nome, valor = input.acao()["nome"], input.acao()["valor"]
        if nome == "padrao":
            tela.partida.set((input.r_config(), {}, object()))
        elif nome == "rodar_referencia":
            ui.update_navset("abas", selected="Novo cenário")
            _pedir(CONFIG_PADRAO, [({}, "")], aproveitar=True)
        elif nome == "comparacao":
            c = next(x for x in COMPARACOES if x.chave == valor)
            _pedir(CONFIG_PADRAO, [({c.entrada: v}, "") for v in c.valores], aproveitar=True)
        elif nome == "cancelar":
            execucao.cancelar(pasta(valor))
            pulso.set(pulso() + 1)
        elif nome == "esvaziar":
            FILA.esvaziar()
            pulso.set(pulso() + 1)
        elif nome == "ver_lote":
            ids = [i for i in valor.split(",") if i]
            tela.abrir(ids[0], ids[1 : MAX_COMPARADOS + 1])

    # --- acompanhamento -------------------------------------------------------------
    vistos: dict = {"lista": [c.id for c in catalogo.listar(RAIZ)]}

    @reactive.effect
    def _novas():
        """Percebe rodadas que terminaram, daqui, do terminal ou de outra janela."""
        reactive.invalidate_later(1.5)
        fora = execucao.em_curso(RAIZ)
        externa.set(fora.name if fora is not None else None)
        try:
            lista = sorted(
                p.name for p in (RAIZ / "rodadas").iterdir() if (p / "manifesto.yaml").exists()
            )
        except OSError:
            lista = []
        if set(lista) != set(vistos["lista"]):
            vistos["lista"] = lista
            tela.avisar()

    def _item(titulo: str, dados: dict | None, item: Item | None) -> tuple[ui.Tag, str]:
        """Uma linha do acompanhamento e a situação dela."""
        if item is not None and item.pronto:
            return ui.div(ui.div(titulo, ui.span("já rodado", class_="sec"), class_="linha")), "ok"
        if item is not None and (item.erro or item.retirado):
            txt = item.erro or "retirado da fila"
            return (
                ui.div(ui.div(titulo, ui.span(txt, class_="texto-erro"), class_="linha")),
                "falhou",
            )
        if dados is None:
            return ui.div(ui.div(titulo, ui.span("na fila", class_="sec"), class_="linha")), "ativo"
        sit, anos = dados["situacao"], dados.get("anos") or []
        if sit in execucao.ATIVAS:
            feitos = len(dados["feitos"])
            pct = 100 * feitos / len(anos) if anos else 0
            onde = f"{dados['ano']} de {anos[-1]}" if dados.get("ano") else "abrindo o modelo"
            return (
                ui.div(
                    ui.div(
                        ui.tags.b(titulo),
                        ui.tags.button(
                            "Cancelar",
                            class_="liga",
                            **{"data-acao": "cancelar", "data-valor": dados["id"]},
                        ),
                        class_="linha",
                    ),
                    ui.div(
                        ui.div(style=f"width:{pct:.0f}%"),
                        class_="barra",
                        role="progressbar",
                        aria_valuenow=f"{pct:.0f}",
                        aria_valuemin="0",
                        aria_valuemax="100",
                        aria_label=titulo,
                    ),
                    ui.span(onde, class_="sec peq"),
                    class_="lote-item",
                ),
                "ativo",
            )
        if sit == "concluida":
            nao = [str(a) for a, _, ok in dados["feitos"] if not ok]
            txt = f"pronto em {_tempo(dados.get('segundos') or 0)}"
            aviso = (
                ui.p(
                    f"Não convergiu em {', '.join(nao)}: trate esses anos com cuidado.",
                    class_="aviso",
                )
                if nao
                else None
            )
            return (
                ui.div(ui.div(titulo, ui.span(txt, class_="sec"), class_="linha"), aviso),
                "ok",
            )
        if sit == "cancelada":
            return ui.div(ui.div(titulo, ui.span("cancelado", class_="sec"), class_="linha")), "fim"
        log = execucao.ler_log(pasta(dados["id"]))
        return (
            ui.div(
                ui.div(titulo, ui.span("falhou", class_="texto-erro"), class_="linha"),
                ui.p(dados.get("erro") or "", class_="texto-erro peq"),
                ui.tags.details(
                    ui.tags.summary("Ver o registro do erro", class_="peq"),
                    ui.tags.pre(log, class_="comando"),
                )
                if log
                else None,
            ),
            "falhou",
        )

    @render.ui
    def r_lote():
        pulso()
        itens, linhas, sits = lote(), [], []
        ids = {i.id for i in itens if i.id}
        fora = pasta(externa()) if externa() else None
        for i in itens:
            titulo = i.titulo or nome_automatico(RAIZ, i.config, i.entradas)
            dados = execucao.acompanhar(pasta(i.id)) if i.id and not i.pronto else None
            tag, s = _item(titulo, dados, i)
            linhas.append(tag)
            sits.append(s)
        if fora is not None and fora.name not in ids:
            dados = execucao.andamento(fora)
            if dados and dados["situacao"] in execucao.ATIVAS:
                titulo = execucao.ler_rotulo(fora).get("titulo") or nome_automatico(
                    RAIZ, dados["config"] or CONFIG_PADRAO, dados["entradas"]
                )
                tag, s = _item(titulo, dados, None)
                linhas.append(tag)
                sits.append(s)
        if not linhas:
            return None
        ativo = "ativo" in sits
        if ativo:
            reactive.invalidate_later(0.6)
        prontos = [
            i.id for i, s in zip(itens, sits, strict=False) if s == "ok" and i.id is not None
        ]
        botoes = []
        if prontos and not ativo:
            botoes.append(
                ui.tags.button(
                    "Ver no Painel"
                    if len(prontos) == 1
                    else f"Comparar os {len(prontos)} no Painel",
                    class_="btn btn-primary",
                    **{"data-acao": "ver_lote", "data-valor": ",".join(prontos)},
                )
            )
        if len(FILA.espera) > 0:
            botoes.append(
                ui.tags.button(
                    "Esvaziar a fila", class_="btn btn-default", **{"data-acao": "esvaziar"}
                )
            )
        return ui.div(
            ui.h3(
                "Rodando" if ativo else "Última rodada" if len(linhas) == 1 else "Últimas rodadas"
            ),
            ui.div(*linhas, class_="lote", style="margin:8px 0 10px"),
            ui.div(*botoes, class_="botoes") if botoes else None,
            class_="folha",
            aria_live="polite",
        )


def _maiuscula(t: str) -> str:
    return t[:1].upper() + t[1:]
