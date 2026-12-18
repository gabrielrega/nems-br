"""Execução passo a passo (câmera lenta) da rodada, para a interface.

`Execucao` guarda a rodada em andamento (o gerador de eventos do integrador) e anda até
o próximo ponto de parada: o próximo módulo, o fim da iteração, o fim do ano ou um ano
escolhido. Em cada parada num módulo, o evento traz o `Detalhe` do integrador: o que o
módulo leu (com a origem de cada valor), o que devolveu, o que foi para o barramento
depois da relaxação e o valor da iteração anterior.

As funções `ui_aba` e `servidor` montam a aba "Passo a passo" do Shiny; o resto do
arquivo não depende do Shiny e é testado em tests/test_passo.py.
"""

from __future__ import annotations

import asyncio
import time
import traceback
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

from shiny import reactive, render, ui

from interface.diagrama import CORES_TIPO, ROTULO_TIPO, svg_arcos
from interface.formato import num, pct, tabela_html
from nucleo.fluxo import Fluxo
from nucleo.integrador import Detalhe, Evento
from nucleo.registro import Registro
from nucleo.rodada import Rodada

MODOS = ("proximo", "iteracao", "ano", "pular")

# origem de um valor lido: classe CSS e rótulo
ORIGENS = {
    "adiante": "adiante",
    "retorno": "retorno ↻",
    "propria": "própria ↻",
    "ano": "ano anterior",
    "sem": "sem valor",
}
EXPLICA_ORIGEM = {
    "adiante": "gravado nesta iteração por um módulo que roda antes",
    "retorno": "ainda da iteração anterior: quem grava roda depois na ordem",
    "propria": "saída do próprio módulo na iteração anterior",
    "ano": "valor final de um ano anterior",
    "sem": "não havia valor no barramento; o módulo usou um padrão",
}


def classificar(leitura: tuple, ano: int, iteracao: int, modulo: str) -> str:
    """Origem de um valor lido: adiante, retorno, propria, ano ou sem."""
    _, _, _, a, _, it_o, mod_o = leitura
    if it_o is None:
        return "sem"
    if a < ano:
        return "ano"
    if it_o >= iteracao:
        return "adiante"
    return "propria" if mod_o == modulo else "retorno"


@dataclass
class Parada:
    """Onde a execução parou, com o que a tela precisa mostrar."""

    tipo: str  # "modulo", "iteracao", "ano" ou "fim"
    ano: int | None = None
    iteracao: int | None = None
    modulo: str | None = None
    indice: int | None = None
    total: int | None = None
    detalhe: Detalhe | None = None
    variacao: float | None = None
    variavel_mais_lenta: str | None = None
    convergiu: bool | None = None


@dataclass
class VariacaoModulo:
    """A maior variação das saídas brutas de um módulo numa iteração."""

    variacao: float
    variavel: str | None
    chave: tuple | None
    n_valores: int


@dataclass
class Execucao:
    rodada: Rodada
    fluxo: Fluxo
    filtro: set[str] = field(default_factory=set)  # vazio: para em todos
    pular_espelhos: bool = False
    parar_fim_iteracao: bool = True

    def __post_init__(self):
        self.modo = "proximo"
        self.alvo: int | None = None
        self.parada: Parada | None = None
        self.terminou = False
        self.erro: str | None = None
        self.pasta: Path | None = None
        self.chamadas = 0  # módulos rodados desde o início
        self.anos: dict[int, tuple[int, bool]] = {}  # ano -> (iterações, convergiu)
        self.iteracoes: dict[int, list[tuple[int, float | None, str | None]]] = {}
        self.por_modulo: dict[tuple[int, int], dict[str, VariacaoModulo]] = {}
        self._pisos: dict[str, float] = {}
        self.tolerancia = self.rodada.cfg_conv.tolerancia
        self.max_iteracoes = self.rodada.cfg_conv.max_iteracoes
        self._eventos = self.rodada.passos(detalhar=self._quer_detalhe)

    # --- critérios --------------------------------------------------------------
    def _para_no_modulo(self, modulo: str) -> bool:
        if self.filtro:
            return modulo in self.filtro
        if self.pular_espelhos:
            return self.fluxo.tipos.get(modulo) != "espelho"
        return True

    def _quer_detalhe(self, ano: int, iteracao: int, modulo: str) -> bool:
        if self.modo == "pular":
            return self.alvo is not None and ano >= self.alvo
        # andando devagar, detalha todos os módulos para o resumo da iteração
        return self.modo in ("proximo", "iteracao")

    def _para(self, ev: Evento) -> bool:
        if self.modo == "proximo":
            if ev.tipo == "modulo":
                return self._para_no_modulo(ev.modulo)
            return ev.tipo == "iteracao" and self.parar_fim_iteracao
        if self.modo == "iteracao":
            return ev.tipo == "iteracao"
        if self.modo == "ano":
            return ev.tipo == "ano"
        return (
            ev.tipo == "modulo"
            and self.alvo is not None
            and ev.ano >= self.alvo
            and self._para_no_modulo(ev.modulo)
        )

    # --- andar ------------------------------------------------------------------
    def avancar(self, modo: str, alvo: int | None = None) -> Iterator[Evento]:
        """Anda até a próxima parada do `modo`, devolvendo cada evento pelo caminho (para a
        interface animar e não travar). No fim, `self.parada` diz onde parou."""
        if modo not in MODOS:
            raise ValueError(f"modo desconhecido: {modo}")
        if self.terminou:
            return
        self.modo, self.alvo = modo, alvo
        while True:
            try:
                ev = next(self._eventos)
            except StopIteration:
                self.terminou = True
                self.pasta = getattr(self.rodada, "pasta", None)
                self.parada = Parada("fim")
                return
            self._anotar(ev)
            yield ev
            if self._para(ev):
                self.parada = self._parada(ev)
                return

    def _anotar(self, ev: Evento) -> None:
        if ev.tipo == "modulo":
            self.chamadas += 1
            if ev.detalhe is not None:
                self.por_modulo.setdefault((ev.ano, ev.iteracao), {})[ev.modulo] = (
                    self._variacao_modulo(ev.detalhe)
                )
        elif ev.tipo == "iteracao":
            self.iteracoes.setdefault(ev.ano, []).append(
                (ev.iteracao, ev.variacao, ev.variavel_mais_lenta)
            )
        elif ev.tipo == "ano":
            self.anos[ev.ano] = (ev.iteracao, bool(ev.status.convergiu))

    def _parada(self, ev: Evento) -> Parada:
        conv = None
        if ev.tipo == "iteracao" and ev.variacao is not None:
            conv = ev.variacao <= self.tolerancia
        if ev.tipo == "ano":
            conv = bool(ev.status.convergiu)
        return Parada(
            ev.tipo,
            ev.ano,
            ev.iteracao,
            ev.modulo,
            ev.indice,
            ev.total,
            ev.detalhe,
            ev.variacao,
            ev.variavel_mais_lenta,
            conv,
        )

    # --- medidas ----------------------------------------------------------------
    def piso(self, variavel: str) -> float:
        p = self._pisos.get(variavel)
        if p is None:
            p = self._pisos[variavel] = self.rodada.registro.variavel(variavel).piso
        return p

    def variacao(self, novo: float, anterior: float, variavel: str) -> float:
        return abs(novo - anterior) / max(abs(anterior), self.piso(variavel))

    def _variacao_modulo(self, det: Detalhe) -> VariacaoModulo:
        pior, var, chave = 0.0, None, None
        for v, r, s, a, x in det.bruto:
            ant = det.anterior.get((v, r, s, a))
            if ant is None:
                continue
            d = self.variacao(x, ant, v)
            if d > pior or var is None:
                pior, var, chave = d, v, (r, s, a)
        return VariacaoModulo(pior if var else float("nan"), var, chave, len(det.bruto))


# ------------------------------------------------------------------ apresentação
def rotulo_chave(regiao: str, setor: str, ano: int, ano_corrente: int | None) -> str:
    txt = regiao if setor == "total" else f"{regiao} · {setor}"
    return txt if ano == ano_corrente else f"{txt} ({ano})"


def _representante(chaves: list[tuple]) -> int:
    """Índice da chave que resume uma variável: BR/total, se houver; senão a primeira."""
    for k, c in enumerate(chaves):
        if c[0] == "BR" and c[1] == "total":
            return k
    return 0


def _var_tag(registro: Registro, nome: str) -> ui.Tag:
    var = registro.variaveis.get(nome)
    titulo = f"{var.descricao} — {var.unidade}" if var else nome
    return ui.tags.abbr(nome, title=titulo)


def _unidade(registro: Registro, nome: str) -> str:
    var = registro.variaveis.get(nome)
    return var.unidade if var else ""


def _origem_tag(classe: str, mod: str | None = None, it: int | None = None) -> ui.Tag:
    titulo = EXPLICA_ORIGEM[classe]
    if mod:
        titulo += f" (gravado por {mod}, iteração {it})"
    return ui.span(ORIGENS[classe], class_=f"orig {classe}", title=titulo)


def _mais(n: int) -> str:
    return f" (+{n})" if n else ""


def tabela_entrou(exe: Execucao, p: Parada, cada_chave: bool) -> ui.Tag:
    det, reg = p.detalhe, exe.rodada.registro
    if not det.leituras:
        tipo = exe.fluxo.tipos.get(p.modulo)
        return ui.p(
            "Não leu nada do barramento"
            + (": é um espelho, que grava uma trajetória pronta." if tipo == "espelho" else "."),
            class_="small text-muted",
        )
    # uma linha por chave distinta (a primeira consulta vale: é o valor que o módulo viu)
    vistas: dict[tuple, tuple] = {}
    for lei in det.leituras:
        vistas.setdefault(lei[:4], lei)
    por_var: dict[str, list[tuple]] = {}
    for lei in vistas.values():
        por_var.setdefault(lei[0], []).append(lei)
    linhas, classes = [], []
    for v, leis in por_var.items():
        grupo = leis if cada_chave else [leis[_representante([(x[1], x[2]) for x in leis])]]
        for k, lei in enumerate(grupo):
            _, r, s, a, x, it_o, mod_o = lei
            cl = classificar(lei, p.ano, p.iteracao, p.modulo)
            if cada_chave:
                origens = [_origem_tag(cl, mod_o, it_o)]
                de = mod_o or "—"
            else:  # resume a variável: todas as origens e quem gravou
                cls = list(
                    dict.fromkeys(classificar(x_, p.ano, p.iteracao, p.modulo) for x_ in leis)
                )
                origens = [_origem_tag(c) for c in cls]
                de = ", ".join(dict.fromkeys(x_[6] for x_ in leis if x_[6])) or "—"
            linhas.append(
                [
                    _var_tag(reg, v) if k == 0 else "",
                    rotulo_chave(r, s, a, p.ano) + ("" if cada_chave else _mais(len(leis) - 1)),
                    ui.span(num(x), title=_unidade(reg, v)),
                    de,
                    ui.span(*origens),
                ]
            )
            classes.append(None)
    return tabela_html(
        ["Variável", "Chave", "Valor lido", "Gravado por", "Passagem"], linhas, {2}, classes
    )


def tabela_saiu(exe: Execucao, p: Parada, cada_chave: bool) -> ui.Tag:
    det, reg = p.detalhe, exe.rodada.registro
    if not det.bruto:
        return ui.p("Não gravou nada.", class_="small text-muted")
    gravado = {(v, r, s, a): x for v, r, s, a, x in det.gravado}
    por_var: dict[str, list[tuple]] = {}
    for lin in det.bruto:
        por_var.setdefault(lin[0], []).append(lin)
    linhas, classes = [], []
    for v, lins in por_var.items():

        def var_de(lin: tuple) -> float | None:
            ant = det.anterior.get(lin[:4])
            return None if ant is None else exe.variacao(lin[4], ant, lin[0])

        if cada_chave:
            grupo = lins
        else:  # a chave que mais mudou; sem iteração anterior, BR/total
            com_var = [(var_de(x), x) for x in lins if var_de(x) is not None]
            if com_var:
                grupo = [max(com_var, key=lambda t: t[0])[1]]
            else:
                grupo = [lins[_representante([(x[1], x[2]) for x in lins])]]
        for k, lin in enumerate(grupo):
            _, r, s, a, x = lin
            chave = lin[:4]
            ant = det.anterior.get(chave)
            g = gravado.get(chave, x)
            lam = det.lambdas.get(chave)
            d = var_de(lin)
            cel_g = ui.span(num(g))
            if lam is not None:
                cel_g = ui.span(
                    num(g),
                    ui.span(f"λ={num(lam)}", class_="lambda"),
                    title="relaxado: λ·(saída) + (1 − λ)·(iteração anterior)",
                )
            if d is None:
                cel_d = ui.span("—", class_="text-muted")
            else:
                acima = d > exe.tolerancia
                cel_d = ui.span(
                    pct(d),
                    class_="var-acima" if acima else "var-abaixo",
                    title=("acima" if acima else "dentro")
                    + f" da tolerância ({pct(exe.tolerancia)})",
                )
            rot = rotulo_chave(r, s, a, p.ano)
            if not cada_chave and len(lins) > 1:
                rot += _mais(len(lins) - 1)
            linhas.append(
                [
                    _var_tag(reg, v) if k == 0 else "",
                    rot,
                    num(ant),
                    num(x),
                    cel_g,
                    cel_d,
                ]
            )
            classes.append(None)
    return tabela_html(
        ["Variável", "Chave", "Iteração anterior", "Saída do módulo", "Gravado", "Variação"],
        linhas,
        {2, 3, 4, 5},
        classes,
    )


def tabela_iteracao(exe: Execucao, p: Parada) -> ui.Tag:
    medidas = exe.por_modulo.get((p.ano, p.iteracao), {})
    linhas, classes = [], []
    for k, m in enumerate(exe.fluxo.modulos):
        vm = medidas.get(m)
        if vm is None:
            cel, onde, n = ui.span("—", class_="text-muted"), "", ""
        elif vm.variavel is None:
            cel, onde, n = ui.span("primeira", class_="text-muted"), "", str(vm.n_valores)
        else:
            acima = vm.variacao > exe.tolerancia
            cel = ui.span(pct(vm.variacao), class_="var-acima" if acima else "var-abaixo")
            r, s, a = vm.chave
            onde = ui.span(
                _var_tag(exe.rodada.registro, vm.variavel), " ", rotulo_chave(r, s, a, p.ano)
            )
            n = str(vm.n_valores)
        linhas.append([f"{k + 1}. {m}", n, cel, onde])
        classes.append(
            "lenta" if vm and vm.variavel == p.variavel_mais_lenta and p.variacao else None
        )
    return tabela_html(
        ["Módulo", "Valores gravados", "Maior variação", "Onde"], linhas, {1, 2}, classes, alta=True
    )


def tabela_barramento(exe: Execucao, p: Parada, so_tocadas: bool, cada_chave: bool) -> ui.Tag:
    bar = getattr(exe.rodada, "barramento", None)
    if bar is None or p.ano is None:
        return ui.p("O barramento ainda está vazio.", class_="small text-muted")
    reg = exe.rodada.registro
    registro = bar.registro_do_ano(p.ano)
    lidas = gravadas = set()
    if p.detalhe is not None:
        lidas = {lei[0] for lei in p.detalhe.leituras if lei[3] == p.ano}
        gravadas = {lin[0] for lin in p.detalhe.bruto}
    por_var: dict[str, list[tuple]] = {}
    for lin in registro:
        por_var.setdefault(lin[0], []).append(lin)
    ordem = {m: k for k, m in enumerate(exe.fluxo.modulos)}

    def posicao(item):
        v, lins = item
        return (min(ordem.get(x[5], 999) for x in lins), v)

    linhas, classes = [], []
    n_desta = n_velhas = 0
    for v, lins in sorted(por_var.items(), key=posicao):
        it_max = max(x[4] for x in lins)
        agora = p.tipo == "modulo" and v in gravadas
        desta = p.iteracao is not None and it_max >= p.iteracao
        n_desta += sum(x[4] >= (p.iteracao or 0) for x in lins)
        n_velhas += sum(x[4] < (p.iteracao or 0) for x in lins)
        if so_tocadas and v not in lidas | gravadas:
            continue
        if agora:
            situacao, cl = "gravada agora", "agora"
        elif desta:
            situacao, cl = "desta iteração", None
        else:
            situacao, cl = f"da iteração {it_max} (ainda não regravada)", "velha"
        neste = " e ".join(t for t, ok in (("leu", v in lidas), ("gravou", v in gravadas)) if ok)
        grupo = lins if cada_chave else [lins[_representante([(x[1], x[2]) for x in lins])]]
        for k, (_, r, s, x, it, mod) in enumerate(grupo):
            linhas.append(
                [
                    _var_tag(reg, v) if k == 0 else "",
                    rotulo_chave(r, s, p.ano, p.ano) + ("" if cada_chave else _mais(len(lins) - 1)),
                    ui.span(num(x), title=_unidade(reg, v)),
                    mod,
                    str(it),
                    situacao if k == 0 else "",
                    neste if k == 0 else "",
                ]
            )
            classes.append(cl)
    resumo = (
        f"O barramento tem {_plural(n_desta + n_velhas, 'valor', 'valores')} de {p.ano}: "
        f"{num(n_desta)} gravado{'' if n_desta == 1 else 's'} nesta iteração"
        + (
            f" e {n_velhas} ainda da anterior (de módulos que ainda não rodaram de novo)."
            if n_velhas
            else "."
        )
        if p.iteracao
        else ""
    )
    if not linhas:
        return ui.div(ui.p(resumo, class_="small"), ui.p("Nada a mostrar com este filtro."))
    return ui.div(
        ui.p(resumo, class_="small"),
        tabela_html(
            ["Variável", "Chave", "Valor", "Gravada por", "Iteração", "Situação", "Neste passo"],
            linhas,
            {2, 4},
            classes,
            alta=True,
        ),
    )


def _plural(n: int, um: str, varios: str) -> str:
    return f"{num(n)} {um if n == 1 else varios}"


def narrativa(exe: Execucao, p: Parada) -> list[str]:
    """Parágrafos (HTML) que explicam a parada."""
    if p.tipo == "fim":
        nome = exe.pasta.name if exe.pasta else "?"
        return [
            f"A rodada terminou e foi gravada em <code>rodadas/{escape(nome)}</code>. "
            "Ela já aparece nas abas Passagens, Resultados e Convergência."
        ]
    if p.tipo == "ano":
        n, ok = exe.anos[p.ano]
        prox = p.ano + 1 if p.ano + 1 in exe.rodada.anos else None
        return [
            f"<b>{p.ano}</b> terminou em {_plural(n, 'iteração', 'iterações')}"
            + (" e convergiu." if ok else ", <b>sem convergir</b>.")
            + " Os valores finais do ano ficam no barramento e são o “ano anterior” de "
            + (f"{prox}." if prox else "quem vier depois.")
        ]
    if p.tipo == "iteracao":
        tol = pct(exe.tolerancia)
        if p.variacao is None:
            return [
                f"Fim da iteração 1 de <b>{p.ano}</b>: todos os módulos rodaram uma vez.",
                "Ainda não há iteração anterior para comparar, então o integrador sempre faz "
                "uma segunda passada. Nela, quem leu valores de retorno ↻ ou usou um valor "
                "padrão recebe o que foi gravado nesta iteração.",
            ]
        txt = (
            f"Fim da iteração {p.iteracao} de <b>{p.ano}</b>. O integrador compara a saída "
            "bruta de cada módulo (antes da relaxação) com o valor do fim da iteração "
            f"anterior. A maior variação foi <b>{pct(p.variacao)}</b>, em "
            f"<code>{escape(p.variavel_mais_lenta or '?')}</code>; a tolerância é {tol}."
        )
        if p.convergiu:
            prox = p.ano + 1 if p.ano + 1 in exe.rodada.anos else None
            fim = f"a rodada passa para {prox}" if prox else "a rodada termina"
            txt += f" Como ficou abaixo, o ano convergiu e {fim}."
        elif p.iteracao >= exe.max_iteracoes:
            txt += f" Chegou ao limite de {exe.max_iteracoes} iterações sem convergir."
        else:
            txt += " Como ficou acima, o integrador roda mais uma iteração."
        return [txt]

    det = p.detalhe
    tipo = exe.fluxo.tipos.get(p.modulo, "")
    partes = [
        f"<b>{escape(p.modulo)}</b> ({escape(ROTULO_TIPO.get(tipo, tipo))}) é o módulo "
        f"{p.indice + 1} de {p.total} e acabou de rodar para <b>{p.ano}</b>, iteração "
        f"{p.iteracao}."
    ]
    if det is None:
        return partes + ["(Este passo rodou sem o detalhe das leituras.)"]
    vistas = {lei[:4]: lei for lei in reversed(det.leituras)}
    if vistas:
        cont: dict[str, int] = {}
        for lei in vistas.values():
            c = classificar(lei, p.ano, p.iteracao, p.modulo)
            cont[c] = cont.get(c, 0) + 1
        textos = {
            "adiante": "gravados antes dele nesta iteração (adiante)",
            "retorno": "de módulos que rodam depois dele, por isso ainda da iteração "
            "anterior (retorno ↻)",
            "propria": "saídas dele mesmo na iteração anterior",
            "ano": "de anos anteriores",
            "sem": "que ainda não existiam no barramento, e o módulo usou um valor padrão",
        }
        itens = [f"{num(cont[c])} {t}" for c, t in textos.items() if cont.get(c)]
        n_vars = len({k[0] for k in vistas})
        partes.append(
            f"Leu {_plural(len(vistas), 'valor', 'valores')} de "
            f"{_plural(n_vars, 'variável', 'variáveis')}: " + "; ".join(itens) + "."
        )
    else:
        partes.append(
            "Não leu nada do barramento"
            + (": é um espelho, que grava uma trajetória pronta." if tipo == "espelho" else ".")
        )
    vm = exe._variacao_modulo(det)
    n_vars = len({lin[0] for lin in det.bruto})
    txt = (
        f"Gravou {_plural(len(det.bruto), 'valor', 'valores')} em "
        f"{_plural(n_vars, 'variável', 'variáveis')}."
    )
    if vm.variavel is not None:
        r, s, a = vm.chave
        txt += (
            f" Em relação à iteração anterior, a maior mudança foi de <b>{pct(vm.variacao)}</b>"
            f", em <code>{escape(vm.variavel)}</code> ({escape(rotulo_chave(r, s, a, p.ano))})."
        )
    elif p.iteracao == 1 and det.bruto:
        txt += " Como é a primeira iteração do ano, não há valor anterior para comparar."
    partes.append(txt)
    if det.lambdas:
        lams = sorted(set(det.lambdas.values()))
        vars_ = sorted({k[0] for k in det.lambdas})
        partes.append(
            f"{_plural(len(det.lambdas), 'valor', 'valores')} de "
            + ", ".join(f"<code>{escape(v)}</code>" for v in vars_)
            + " passou pela relaxação: o barramento recebeu λ·(saída nova) + (1 − λ)·(valor "
            f"anterior), com λ = {', '.join(num(x) for x in lams)}, para o laço não oscilar."
        )
    if p.indice + 1 < p.total:
        prox = exe.fluxo.modulos[p.indice + 1]
        partes.append(f"Próximo módulo: {escape(prox)}.")
    else:
        partes.append(
            "É o último módulo da ordem: a seguir o integrador compara esta iteração com a "
            "anterior."
        )
    return partes


# ------------------------------------------------------------------------- Shiny
CSS = """
.nems-narrativa { background: #f6f8fa; border-left: 3px solid #2f6fde; padding: 8px 12px;
  margin: 6px 0 4px; font-size: .9rem; }
.nems-narrativa p { margin: 0 0 .35rem; }
.nems-narrativa p:last-child { margin-bottom: 0; }
.nems-passo-topo { font-size: 1.05rem; margin-bottom: 4px; }
.nems-passo-topo .contador { color: #57606a; font-size: .85rem; margin-left: 8px; }
.orig { display: inline-block; padding: 0 5px; margin: 0 2px 1px 0; border-radius: 3px;
  font-size: .74rem; white-space: nowrap; cursor: help; }
.orig.adiante { background: #ddf4ff; color: #0a3069; }
.orig.retorno { background: #fff1e5; color: #953800; }
.orig.propria { background: #fbefff; color: #6e40c9; }
.orig.ano { background: #eaeef2; color: #57606a; }
.orig.sem { background: #ffebe9; color: #a40e26; }
.nems-tabela.alta { max-height: 560px; }
.nems-tabela tr.agora td { background: #fff8c5; }
.nems-tabela tr.velha td { color: #8c959f; }
.nems-tabela tr.lenta td { background: #ffebe9; }
.var-acima { color: #a40e26; font-weight: 600; }
.var-abaixo { color: #1a7f37; }
.lambda { font-size: .7rem; color: #6e40c9; margin-left: 4px; }
.nems-controles .btn { width: 100%; margin-bottom: 6px; text-align: left; }
"""


def ui_aba() -> ui.NavPanel:
    return ui.nav_panel(
        "Passo a passo",
        ui.layout_sidebar(
            ui.sidebar(
                ui.input_select("s_config", "Configuração", choices=[]),
                ui.input_select("s_brent", "Cenário de Brent", choices=[]),
                ui.accordion(
                    ui.accordion_panel(
                        "Outras entradas (fase 4)",
                        ui.input_select(
                            "s_hidrologia",
                            "Hidrologia",
                            choices={
                                "mlt": "MLT",
                                "2025": "Observada em 2025",
                                "0.8": "Seca: 80% da MLT",
                                "1.2": "Úmida: 120% da MLT",
                            },
                        ),
                        ui.input_numeric("s_pib_delta", "PIB além do PDE (p.p./ano)", 0, step=0.5),
                    ),
                    open=False,
                ),
                ui.input_action_button("s_iniciar", "Iniciar / reiniciar", class_="btn-primary"),
                ui.hr(),
                ui.div(
                    ui.input_action_button("s_proximo", "▶  Próximo passo"),
                    ui.input_action_button("s_iteracao", "⏭  Até o fim da iteração"),
                    ui.input_action_button("s_ano", "⏭  Até o fim do ano"),
                    ui.input_action_button("s_tocar", "▶▶  Reproduzir"),
                    class_="nems-controles",
                ),
                ui.input_slider("s_velocidade", "Segundos por passo", 0.2, 5, 1.5, step=0.1),
                ui.layout_columns(
                    ui.input_numeric("s_alvo", "Pular para o ano", 2030),
                    ui.input_action_button("s_pular", "Pular", style="margin-top:32px"),
                    col_widths=(7, 5),
                ),
                ui.hr(),
                ui.h6("Onde parar"),
                ui.input_selectize(
                    "s_filtro", "Só nestes módulos (vazio: todos)", choices=[], multiple=True
                ),
                ui.input_checkbox("s_pular_espelhos", "Não parar nos espelhos", False),
                ui.input_checkbox("s_fim_iter", "Parar no fim de cada iteração", True),
                ui.hr(),
                ui.input_checkbox("s_chaves", "Mostrar cada região e setor", False),
                width=300,
            ),
            ui.card(
                ui.div(id="s-anos", class_="nems-anos"),
                ui.output_ui("s_cabecalho"),
            ),
            ui.layout_columns(
                ui.card(
                    ui.card_header("Módulos na ordem da rodada"),
                    ui.div(ui.output_ui("s_diagrama"), class_="nems-rolagem"),
                    ui.p(
                        ui.em(
                            "Amarelo: o módulo deste passo. Arcos que chegam nele: o que ele "
                            "recebeu (azul, adiante; laranja, retorno da iteração anterior)."
                        ),
                        class_="small text-muted",
                    ),
                ),
                ui.card(ui.output_ui("s_corpo")),
                col_widths=(5, 7),
            ),
            ui.card(
                ui.card_header("Como ficou o barramento"),
                ui.input_radio_buttons(
                    "s_reg",
                    None,
                    {
                        "tocadas": "Só o que este módulo leu ou gravou",
                        "todas": "Todas as variáveis do ano",
                    },
                    inline=True,
                ),
                ui.output_ui("s_registro"),
            ),
        ),
    )


def servidor(
    input,
    session,
    *,
    raiz: Path,
    fluxo_config: Callable[[str], Fluxo],
    ao_terminar: Callable[[Path], None],
) -> None:
    """Registra as saídas e reações da aba Passo a passo na sessão corrente."""
    atual: dict = {"exe": None, "ocupado": False}
    versao = reactive.value(0)
    tocando = reactive.value(False)
    enviar = session.send_custom_message

    @reactive.effect
    def _opcoes_filtro():
        cfg = input.s_config()
        if not cfg:
            return
        try:
            fluxo = fluxo_config(cfg)
        except Exception:
            return
        ui.update_selectize(
            "s_filtro",
            choices={m: f"{k + 1}. {m}" for k, m in enumerate(fluxo.modulos)},
            selected=[],
        )

    @render.ui
    def s_diagrama():
        cfg = input.s_config()
        if not cfg:
            return None
        try:
            return ui.HTML(svg_arcos(fluxo_config(cfg), "s"))
        except Exception as e:
            return ui.div(f"Não deu para montar as passagens: {e}", class_="text-danger")

    def _configurar(exe: Execucao) -> None:
        exe.filtro = set(input.s_filtro() or [])
        exe.pular_espelhos = bool(input.s_pular_espelhos())
        exe.parar_fim_iteracao = bool(input.s_fim_iter())

    async def _destacar(exe: Execucao) -> None:
        p = exe.parada
        if p is None or p.tipo not in ("modulo", "iteracao"):
            return
        total = len(exe.fluxo.modulos)
        await enviar(
            "nems_passo",
            {
                "prefixo": "s",
                "ano": p.ano,
                "iteracao": p.iteracao,
                "modulo": p.modulo or "",
                "indice": p.indice if p.tipo == "modulo" else total,
                "total": total,
            },
        )

    async def _avancar(modo: str, alvo: int | None = None) -> None:
        exe: Execucao | None = atual["exe"]
        if exe is None:
            ui.notification_show("Clique em Iniciar primeiro.", type="warning")
            tocando.set(False)
            return
        if exe.terminou or exe.erro:
            tocando.set(False)
            return
        if atual["ocupado"]:
            return
        atual["ocupado"] = True
        _configurar(exe)
        inicio = ultimo = time.monotonic()
        aviso = False
        try:
            for ev in exe.avancar(modo, alvo):
                if ev.tipo == "ano":
                    await enviar(
                        "nems_ano",
                        {
                            "prefixo": "s",
                            "ano": ev.ano,
                            "iteracoes": ev.iteracao,
                            "convergiu": bool(ev.status.convergiu),
                        },
                    )
                agora = time.monotonic()
                if agora - ultimo > 0.08:  # anda depressa: anima e deixa o navegador respirar
                    ultimo = agora
                    if ev.tipo == "modulo":
                        await enviar(
                            "nems_passo",
                            {
                                "prefixo": "s",
                                "ano": ev.ano,
                                "iteracao": ev.iteracao,
                                "modulo": ev.modulo,
                                "indice": ev.indice,
                                "total": ev.total,
                            },
                        )
                    if agora - inicio > 0.6:
                        aviso = True
                        ui.notification_show(
                            f"Avançando… {ev.ano}, iteração {ev.iteracao}",
                            id="s_andando",
                            duration=None,
                            close_button=False,
                        )
                    await asyncio.sleep(0)
        except Exception as e:  # erro de um módulo: mostra e encerra a execução
            exe.erro = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        finally:
            atual["ocupado"] = False
            if aviso:
                ui.notification_remove("s_andando")
        if exe.erro or exe.terminou:
            tocando.set(False)
            texto = (
                f'<b style="color:#d1242f">A rodada falhou</b>: {escape(exe.erro)}'
                if exe.erro
                else "<b>Rodada concluída.</b>"
            )
            await enviar("nems_fim", {"prefixo": "s", "texto": texto})
            if exe.terminou and exe.pasta is not None:
                ao_terminar(exe.pasta)
        else:
            await _destacar(exe)
        versao.set(versao() + 1)

    @reactive.effect
    @reactive.event(input.s_iniciar)
    async def _iniciar():
        cfg, cen = input.s_config(), input.s_brent()
        if not cfg or not cen:
            ui.notification_show("Escolha a configuração e o cenário de Brent.", type="warning")
            return
        tocando.set(False)
        entradas = {
            "cenario_brent": cen,
            "hidrologia": input.s_hidrologia(),
            "pib_delta": float(input.s_pib_delta() or 0),
        }
        ui.notification_show("Preparando os módulos…", id="s_preparando", duration=None)
        try:
            rodada = Rodada(cfg, raiz, entradas)
            exe = Execucao(rodada, fluxo_config(cfg))
        except Exception as e:
            ui.notification_remove("s_preparando")
            ui.notification_show(f"Não deu para iniciar: {e}", type="error", duration=None)
            traceback.print_exc()
            return
        atual["exe"] = exe
        await enviar("nems_inicio", {"prefixo": "s", "anos": rodada.anos})
        try:
            await _avancar("proximo")
        finally:
            ui.notification_remove("s_preparando")

    @reactive.effect
    @reactive.event(input.s_proximo)
    async def _proximo():
        tocando.set(False)
        await _avancar("proximo")

    @reactive.effect
    @reactive.event(input.s_iteracao)
    async def _ate_iteracao():
        tocando.set(False)
        await _avancar("iteracao")

    @reactive.effect
    @reactive.event(input.s_ano)
    async def _ate_ano():
        tocando.set(False)
        await _avancar("ano")

    @reactive.effect
    @reactive.event(input.s_pular)
    async def _pular():
        tocando.set(False)
        try:
            alvo = int(input.s_alvo())
        except (TypeError, ValueError):
            return
        exe = atual["exe"]
        if exe is not None and exe.parada is not None and exe.parada.ano is not None:
            if alvo <= exe.parada.ano:
                ui.notification_show(
                    f"A execução já está em {exe.parada.ano}; para voltar, reinicie.",
                    type="warning",
                )
                return
        await _avancar("pular", alvo)

    @reactive.effect
    @reactive.event(input.s_tocar)
    def _alternar():
        tocando.set(not tocando())

    @reactive.effect
    def _rotulo_tocar():
        ui.update_action_button("s_tocar", label="⏸  Pausar" if tocando() else "▶▶  Reproduzir")

    @reactive.effect
    async def _tocar():
        if not tocando():
            return
        reactive.invalidate_later(float(input.s_velocidade() or 1.5))
        with reactive.isolate():
            await _avancar("proximo")

    def _exe() -> Execucao | None:
        versao()
        return atual["exe"]

    @render.ui
    def s_cabecalho():
        exe = _exe()
        if exe is None:
            return ui.div(
                ui.p(
                    "A rodada anda um módulo por vez e para. Em cada parada você vê o que o "
                    "módulo leu do barramento (e de quem veio cada valor), o que ele "
                    "devolveu, o que foi gravado depois da relaxação e como ficou o "
                    "barramento. No fim de cada iteração, o integrador mostra a conta da "
                    "convergência."
                ),
                ui.p("Escolha a configuração e o cenário e clique em Iniciar."),
                class_="nems-narrativa",
            )
        if exe.erro:
            return ui.div(
                ui.p(
                    ui.HTML(
                        f'<b style="color:#d1242f">A rodada parou com erro</b>: {escape(exe.erro)}'
                    )
                ),
                class_="nems-narrativa",
            )
        p = exe.parada
        if p is None:
            return ui.p("Preparando…")
        if p.tipo == "modulo":
            topo = f"{p.ano} · iteração {p.iteracao} · módulo {p.indice + 1} de {p.total}: "
            nome = ui.tags.b(p.modulo)
        elif p.tipo == "iteracao":
            topo, nome = f"{p.ano} · fim da iteração {p.iteracao}", ""
        elif p.tipo == "ano":
            topo, nome = f"{p.ano} · fim do ano", ""
        else:
            topo, nome = "Fim da rodada", ""
        return ui.div(
            ui.div(
                topo,
                nome,
                ui.span(f"{num(exe.chamadas)} módulos rodados desde o início", class_="contador"),
                class_="nems-passo-topo",
            ),
            ui.div(*[ui.p(ui.HTML(t)) for t in narrativa(exe, p)], class_="nems-narrativa"),
        )

    @render.ui
    def s_corpo():
        exe = _exe()
        cada = bool(input.s_chaves())
        if exe is None or exe.parada is None or exe.erro:
            return ui.p("Nada ainda.", class_="text-muted")
        p = exe.parada
        if p.tipo == "modulo" and p.detalhe is not None:
            preench, borda = CORES_TIPO.get(exe.fluxo.tipos.get(p.modulo, ""), ("#fff", "#999"))
            return ui.div(
                ui.h5(
                    p.modulo,
                    " ",
                    ui.span(
                        ROTULO_TIPO.get(exe.fluxo.tipos.get(p.modulo, ""), ""),
                        class_="badge",
                        style=f"background:{preench};color:#1f2328;border:1px solid {borda};"
                        "font-weight:normal",
                    ),
                ),
                ui.p(ui.em(exe.fluxo.descricoes.get(p.modulo, "")), class_="small text-muted"),
                ui.h6("O que entrou"),
                tabela_entrou(exe, p, cada),
                ui.h6("O que saiu"),
                tabela_saiu(exe, p, cada),
                ui.p(
                    "Variação: |saída − iteração anterior| / |iteração anterior|, a mesma "
                    "conta do integrador; em verde, dentro da tolerância "
                    f"({pct(exe.tolerancia)}).",
                    class_="small text-muted",
                ),
            )
        if p.tipo == "iteracao":
            hist = exe.iteracoes.get(p.ano, [])
            passadas = " · ".join(
                f"it. {it}: {pct(v) if v is not None else '—'}" for it, v, _ in hist
            )
            return ui.div(
                ui.h5(f"Iteração {p.iteracao} de {p.ano}"),
                ui.p(f"Maior variação por iteração neste ano: {passadas}", class_="small"),
                tabela_iteracao(exe, p),
            )
        if p.tipo == "ano":
            linhas = [
                [str(it), pct(v) if v is not None else "—", lenta or ""]
                for it, v, lenta in exe.iteracoes.get(p.ano, [])
            ]
            return ui.div(
                ui.h5(f"{p.ano}"),
                tabela_html(["Iteração", "Maior variação", "Variável mais lenta"], linhas, {1}),
            )
        if p.tipo == "fim":
            linhas = [
                [str(a), str(n), "sim" if ok else "NÃO"] for a, (n, ok) in sorted(exe.anos.items())
            ]
            return tabela_html(["Ano", "Iterações", "Convergiu"], linhas, {1}, alta=True)
        return ui.p("Este passo rodou sem detalhe.", class_="text-muted")

    @render.ui
    def s_registro():
        exe = _exe()
        if exe is None or exe.parada is None or exe.parada.tipo == "fim":
            return ui.p("—", class_="text-muted")
        so_tocadas = input.s_reg() == "tocadas" and exe.parada.tipo == "modulo"
        return tabela_barramento(exe, exe.parada, so_tocadas, bool(input.s_chaves()))
