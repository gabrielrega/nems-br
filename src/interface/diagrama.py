"""Desenho das passagens entre módulos em SVG (sem dependências além do núcleo).

- `svg_arcos`: os módulos na ordem da rodada, de cima para baixo. As passagens adiante
  (o leitor recebe o valor desta iteração) são arcos à direita, descendo; as de retorno
  (o leitor recebe o valor da iteração anterior) são arcos à esquerda, subindo.
- `svg_matriz`: matriz de estrutura, linhas = quem grava, colunas = quem lê.

Os elementos levam atributos `data-*` que o JavaScript da interface usa para destacar um
módulo ao passar o mouse, ao clicar e durante a rodada ao vivo.
"""

from __future__ import annotations

import math
from html import escape

from nucleo.fluxo import Fluxo

COR_ADIANTE = "#2f6fde"
COR_RETORNO = "#e36209"
CORES_TIPO = {  # preenchimento, borda
    "espelho": ("#f0f1f3", "#8c959f"),
    "real": ("#efe9fb", "#8250df"),
    "nativo": ("#e6f4ea", "#1a7f37"),
}
ROTULO_TIPO = {
    "espelho": "espelho (trajetória de referência)",
    "real": "real (método da EIA)",
    "nativo": "nativo (próprio do NEMS-BR)",
}

LINHA = 27  # altura de cada módulo
CAIXA_L, CAIXA_A = 190, 20
TOPO = 46


def _esc(x: object) -> str:
    return escape(str(x), quote=True)


def _espessura(n: int) -> float:
    return min(1.2 + 0.7 * (n - 1), 5.5)


def _abertura(salto: int) -> float:
    return 16 + 8.5 * salto


def svg_arcos(fluxo: Fluxo, prefixo: str, foco: str | None = None) -> str:
    mods = fluxo.modulos
    lig = fluxo.ligacoes()
    pos = {m: k for k, m in enumerate(mods)}
    pares = zip(lig["de"], lig["para"], strict=True)
    maior = max((abs(pos[b] - pos[a]) for a, b in pares), default=1)
    margem = _abertura(maior) + 14
    x_esq = margem
    x_dir = x_esq + CAIXA_L
    largura = max(x_dir + margem, 520)
    altura = TOPO + LINHA * len(mods) + 10
    laco = {m for comp in fluxo.lacos for m in comp}
    vizinhos = {p.de for p in fluxo.entradas(foco)} | {p.para for p in fluxo.saidas(foco)}

    def y(m: str) -> float:
        return TOPO + LINHA * pos[m] + CAIXA_A / 2

    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="nems-fluxo{" focado" if foco else ""}" '
        f'id="{prefixo}-svg" '
        f'data-prefixo="{prefixo}" viewBox="0 0 {largura:.0f} {altura:.0f}" '
        f'width="{largura:.0f}" height="{altura:.0f}" role="img" '
        f'aria-label="Passagens entre módulos">',
        "<defs>",
    ]
    for nome, cor in (("ad", COR_ADIANTE), ("re", COR_RETORNO)):
        partes.append(
            f'<marker id="{prefixo}-seta-{nome}" viewBox="0 0 10 10" refX="9" refY="5" '
            f'markerUnits="userSpaceOnUse" markerWidth="8" markerHeight="8" '
            f'orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{cor}"/></marker>'
        )
    partes.append("</defs>")

    # legenda
    partes.append(
        f'<g class="legenda" font-size="11" fill="#1f2328">'
        f'<line x1="4" y1="12" x2="26" y2="12" stroke="{COR_ADIANTE}" stroke-width="2.5"/>'
        f'<text x="31" y="16">adiante (à direita): o leitor recebe o valor desta iteração</text>'
        f'<line x1="4" y1="29" x2="26" y2="29" stroke="{COR_RETORNO}" stroke-width="2.5"/>'
        f'<text x="31" y="33">retorno (à esquerda): o leitor recebe o valor da iteração '
        f"anterior · ↻ módulo no laço</text></g>"
    )

    # arcos (desenhados antes das caixas, que ficam por cima)
    partes.append('<g class="arcos" fill="none">')
    for de, para, tipo, n, variaveis in lig.itertuples(index=False, name=None):
        salto = abs(pos[para] - pos[de])
        dx = _abertura(salto)
        y0, y1 = y(de) + 3, y(para) - 3
        if tipo == "adiante":
            x, cx, cor, seta = x_dir, x_dir + dx, COR_ADIANTE, "ad"
        else:
            x, cx, cor, seta = x_esq, x_esq - dx, COR_RETORNO, "re"
        rotulo = f"{de} → {para} ({tipo}, {n} variáve{'l' if n == 1 else 'is'}): " + ", ".join(
            variaveis
        )
        ativo = " ativo" if foco in (de, para) else ""
        partes.append(
            f'<path class="arco {tipo}{ativo}" data-de="{_esc(de)}" data-para="{_esc(para)}" '
            f'd="M{x:.1f},{y0:.1f} C{cx:.1f},{y0:.1f} {cx:.1f},{y1:.1f} {x:.1f},{y1:.1f}" '
            f'stroke="{cor}" stroke-width="{_espessura(n):.1f}" '
            f'marker-end="url(#{prefixo}-seta-{seta})"><title>{_esc(rotulo)}</title></path>'
        )
    partes.append("</g>")

    # caixas
    partes.append('<g class="nos" font-size="11.5">')
    for k, m in enumerate(mods):
        preench, borda = CORES_TIPO.get(fluxo.tipos[m], ("#fff", "#999"))
        topo = TOPO + LINHA * k
        n_ent, n_sai = len(fluxo.entradas(m)), len(fluxo.saidas(m))
        dica = (
            f"{m} — {ROTULO_TIPO.get(fluxo.tipos[m], fluxo.tipos[m])}"
            f"{' · no laço' if m in laco else ''}\n"
            f"recebe {n_ent} · entrega {n_sai} passagens\n\n{fluxo.descricoes[m]}"
        )
        sel = " selecionado" if m == foco else (" vizinho" if m in vizinhos else "")
        partes.append(
            f'<g class="no{sel}" data-mod="{_esc(m)}" data-idx="{k}" '
            f'transform="translate({x_esq:.1f},{topo:.1f})" tabindex="0">'
            f"<title>{_esc(dica)}</title>"
            f'<rect class="caixa" width="{CAIXA_L}" height="{CAIXA_A}" rx="4" '
            f'fill="{preench}" stroke="{borda}"/>'
            f'<text x="7" y="14" fill="#6e7781" font-size="10">{k + 1}</text>'
            f'<text x="27" y="14.5" fill="#1f2328">{_esc(m)}</text>'
            + (
                f'<text x="{CAIXA_L - 7}" y="14.5" text-anchor="end" fill="{COR_RETORNO}" '
                f'font-size="12">↻</text>'
                if m in laco
                else ""
            )
            + "</g>"
        )
    partes.append("</g></svg>")
    return "".join(partes)


def svg_matriz(fluxo: Fluxo, prefixo: str, foco: str | None = None) -> str:
    mods = fluxo.modulos
    m = fluxo.matriz()
    lado = 19
    esq, topo = 150, 150
    n = len(mods)
    largura, altura = esq + lado * n + 90, topo + lado * n + 50
    maximo = max(int(m.to_numpy().max()), 1)
    partes = [
        f'<svg xmlns="http://www.w3.org/2000/svg" class="nems-matriz" id="{prefixo}-svg" '
        f'data-prefixo="{prefixo}" viewBox="0 0 {largura} {altura}" width="{largura}" '
        f'height="{altura}" font-size="10.5">'
    ]
    for k, nome in enumerate(mods):
        sel = ' font-weight="700"' if nome == foco else ""
        yk = topo + lado * k + lado / 2 + 4
        xk = esq + lado * k + lado / 2 + 4
        partes.append(
            f'<text class="rot" data-mod="{_esc(nome)}" x="{esq - 6}" y="{yk:.1f}" '
            f'text-anchor="end"{sel}>{_esc(nome)}</text>'
            f'<text class="rot" data-mod="{_esc(nome)}" transform="translate({xk:.1f},'
            f'{topo - 6}) rotate(-60)"{sel}>{_esc(nome)}</text>'
        )
    for i, de in enumerate(mods):
        for j, para in enumerate(mods):
            x0, y0 = esq + lado * j, topo + lado * i
            v = int(m.iloc[i, j])
            realce = foco in (de, para) and i != j
            if i == j:
                cor, op = "#d0d7de", 1.0
            elif v == 0:
                cor, op = ("#fff8c5" if realce else "#ffffff"), 1.0
            else:
                cor = COR_ADIANTE if j > i else COR_RETORNO
                op = 0.25 + 0.75 * math.sqrt(v / maximo)
            partes.append(
                f'<rect x="{x0}" y="{y0}" width="{lado - 1}" height="{lado - 1}" fill="{cor}" '
                f'fill-opacity="{op:.2f}" stroke="#eaeef2" stroke-width="0.6">'
            )
            if v and i != j:
                vs = [p.variavel for p in fluxo.passagens if p.de == de and p.para == para]
                tipo = "adiante" if j > i else "retorno"
                partes.append(f"<title>{_esc(f'{de} → {para} ({tipo}): ' + ', '.join(vs))}</title>")
            partes.append("</rect>")
            if v and i != j:
                partes.append(
                    f'<text x="{x0 + lado / 2 - 0.5}" y="{y0 + lado / 2 + 3.5}" '
                    f'text-anchor="middle" font-size="9.5" pointer-events="none" '
                    f'fill="{"#fff" if op > 0.6 else "#1f2328"}">{v}</text>'
                )
    yl = topo + lado * n + 20
    partes.append(
        f'<text x="{esq}" y="{yl}" fill="#57606a">linha = quem grava · coluna = quem lê · '
        f"número = variáveis passadas</text>"
        f'<text x="{esq}" y="{yl + 15}" fill="#57606a">'
        f'<tspan fill="{COR_ADIANTE}">■ adiante</tspan> (acima da diagonal) · '
        f'<tspan fill="{COR_RETORNO}">■ retorno</tspan> (abaixo: o laço itera por causa delas)'
        f"</text>"
    )
    partes.append("</svg>")
    return "".join(partes)


CSS = f"""
.nems-fluxo text, .nems-matriz text {{ font-family: system-ui, -apple-system, sans-serif; }}
.nems-fluxo .no {{ cursor: pointer; }}
.nems-fluxo, .nems-matriz {{ max-width: 100%; height: auto; }}
#r-svg {{ max-height: 74vh; width: auto; }}
.nems-fluxo .arco {{ opacity: .55; transition: opacity .15s; }}
.nems-fluxo.focado .arco {{ opacity: .08; }}
.nems-fluxo.focado .arco.ativo {{ opacity: .95; }}
.nems-fluxo.focado .no {{ opacity: .45; }}
.nems-fluxo.focado .no.vizinho, .nems-fluxo.focado .no.selecionado {{ opacity: 1; }}
.nems-fluxo .no.selecionado .caixa {{ stroke-width: 2.4; }}
.nems-fluxo .no.rodando .caixa {{ fill: #fff3b0; stroke: #bf8700; stroke-width: 2.6; }}
.nems-fluxo .no.feito .caixa {{ fill-opacity: .55; }}
.nems-fluxo.ao-vivo .arco {{ opacity: .15; }}
.nems-fluxo.ao-vivo .arco.chegando {{ opacity: 1; stroke-dasharray: 6 4;
  animation: nems-fluxo-anda .6s linear infinite; }}
@keyframes nems-fluxo-anda {{ to {{ stroke-dashoffset: -20; }} }}
.nems-matriz .rot {{ cursor: pointer; }}
.nems-status {{ font-variant-numeric: tabular-nums; min-height: 1.6em; }}
.nems-anos {{ display: flex; flex-wrap: wrap; gap: 3px; margin: 6px 0 10px; }}
.nems-anos span {{ min-width: 34px; padding: 0 3px; height: 22px; font-size: 10px;
  line-height: 22px; text-align: center; border-radius: 3px; background: #eaeef2; color: #57606a; }}
.nems-anos span.atual {{ background: #fff3b0; color: #6b4b00; outline: 1px solid #bf8700; }}
.nems-anos span.ok {{ background: {COR_ADIANTE}; color: #fff; }}
.nems-anos span.falhou {{ background: #d1242f; color: #fff; }}
.nems-legenda-tipos span {{ display: inline-block; margin-right: 12px; font-size: .85em; }}
.nems-legenda-tipos i {{ display: inline-block; width: 12px; height: 12px; border-radius: 3px;
  vertical-align: -1px; margin-right: 4px; border: 1px solid; }}
.nems-rolagem {{ overflow-x: auto; }}
.nems-tabela {{ max-height: 300px; overflow: auto; margin-bottom: .8rem; }}
.nems-tabela td:first-child {{ white-space: nowrap; }}
.nems-tabela table {{ font-size: .82rem; margin: 0; }}
.nems-tabela th {{ position: sticky; top: 0; background: #f6f8fa; font-weight: 600; }}
.nems-tabela td, .nems-tabela th {{ padding: 3px 6px; vertical-align: top; }}
.nems-tabela .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.nems-tabela abbr {{ text-decoration: none; border-bottom: 1px dotted #8c959f; cursor: help; }}
.nems-tabela .retorno {{ color: {COR_RETORNO}; }}
.nems-calor table {{ border-collapse: separate; border-spacing: 2px; font-size: .78rem; }}
.nems-calor td, .nems-calor th {{ padding: 2px 6px; white-space: nowrap; }}
.nems-calor td.c {{ min-width: 64px; text-align: center; border-radius: 3px;
  font-variant-numeric: tabular-nums; }}
.nems-calor tr.foco th {{ color: {COR_ADIANTE}; }}
.nems-calor tr.foco td.c {{ outline: 2px solid {COR_ADIANTE}; }}
.nems-calor th.mod {{ text-align: right; font-weight: normal; color: #1f2328; }}
"""

JS = """
(function () {
  function svgDe(prefixo) { return document.getElementById(prefixo + '-svg'); }

  function focar(svg, mod) {
    if (!svg) return;
    svg.classList.toggle('focado', !!mod);
    var viz = new Set();
    svg.querySelectorAll('.arco').forEach(function (a) {
      var liga = mod && (a.dataset.de === mod || a.dataset.para === mod);
      a.classList.toggle('ativo', !!liga);
      if (liga) { viz.add(a.dataset.de); viz.add(a.dataset.para); }
    });
    svg.querySelectorAll('.no').forEach(function (n) {
      n.classList.toggle('vizinho', viz.has(n.dataset.mod));
    });
  }

  function selecionado(svg) {
    var s = svg && svg.querySelector('.no.selecionado');
    return s ? s.dataset.mod : null;
  }

  document.addEventListener('mouseover', function (e) {
    var no = e.target.closest && e.target.closest('.nems-fluxo .no');
    if (!no) return;
    var svg = no.closest('svg');
    if (svg.classList.contains('ao-vivo')) return;
    focar(svg, no.dataset.mod);
  });
  document.addEventListener('mouseout', function (e) {
    var no = e.target.closest && e.target.closest('.nems-fluxo .no');
    if (!no) return;
    var svg = no.closest('svg');
    if (svg.classList.contains('ao-vivo')) return;
    focar(svg, selecionado(svg));
  });
  document.addEventListener('click', function (e) {
    var alvo = e.target.closest && e.target.closest('.nems-fluxo .no, .nems-matriz .rot');
    if (!alvo || !window.Shiny) return;
    var svg = alvo.closest('svg');
    if (svg.classList.contains('ao-vivo')) return;
    Shiny.setInputValue(svg.dataset.prefixo + '_clique', alvo.dataset.mod, {priority: 'event'});
  });

  // quando o Shiny redesenha um diagrama, reaplica o foco do módulo selecionado
  document.addEventListener('shiny:value', function () {
    setTimeout(function () {
      document.querySelectorAll('svg.nems-fluxo:not(.ao-vivo)').forEach(function (svg) {
        focar(svg, selecionado(svg));
      });
    }, 0);
  });

  // --- rodada ao vivo -------------------------------------------------------
  function registrar() {
    if (!window.Shiny || !Shiny.addCustomMessageHandler) { return setTimeout(registrar, 100); }

    Shiny.addCustomMessageHandler('nems_inicio', function (m) {
      var svg = svgDe(m.prefixo);
      if (svg) {
        svg.classList.add('ao-vivo');
        svg.querySelectorAll('.no').forEach(function (n) {
          n.classList.remove('rodando', 'feito');
        });
      }
      var anos = document.getElementById(m.prefixo + '-anos');
      if (anos) {
        anos.innerHTML = m.anos.map(function (a) {
          return '<span data-ano="' + a + '" title="' + a + '">' + a + '</span>';
        }).join('');
      }
      var st = document.getElementById(m.prefixo + '-status');
      if (st) st.textContent = 'Preparando os módulos…';
    });

    Shiny.addCustomMessageHandler('nems_passo', function (m) {
      var svg = svgDe(m.prefixo);
      if (svg) {
        svg.querySelectorAll('.no').forEach(function (n) {
          var k = +n.dataset.idx;
          n.classList.toggle('rodando', k === m.indice);
          n.classList.toggle('feito', k < m.indice);
        });
        svg.querySelectorAll('.arco').forEach(function (a) {
          a.classList.toggle('chegando', a.dataset.para === m.modulo);
        });
      }
      var anos = document.getElementById(m.prefixo + '-anos');
      if (anos) {
        anos.querySelectorAll('span.atual').forEach(function (s) { s.classList.remove('atual'); });
        var s = anos.querySelector('span[data-ano="' + m.ano + '"]');
        if (s) { s.classList.add('atual'); s.textContent = m.ano + ' ·' + m.iteracao; }
      }
      var st = document.getElementById(m.prefixo + '-status');
      if (st) {
        st.innerHTML = '<b>' + m.ano + '</b> · iteração ' + m.iteracao + ' · módulo ' +
          (m.indice + 1) + '/' + m.total + ': <b>' + m.modulo + '</b>' +
          (m.recebe ? ' <span style="color:#57606a">— recebe ' + m.recebe + '</span>' : '') +
          (m.variacao ? ' · variação na iteração anterior: ' + m.variacao : '');
      }
    });

    Shiny.addCustomMessageHandler('nems_ano', function (m) {
      var anos = document.getElementById(m.prefixo + '-anos');
      if (!anos) return;
      var s = anos.querySelector('span[data-ano="' + m.ano + '"]');
      if (!s) return;
      s.classList.remove('atual');
      s.classList.add(m.convergiu ? 'ok' : 'falhou');
      s.textContent = m.ano + ' ·' + m.iteracoes;
      s.title = m.ano + ': ' + m.iteracoes + ' iterações' + (m.convergiu ? '' : ' (não convergiu)');
    });

    Shiny.addCustomMessageHandler('nems_fim', function (m) {
      var svg = svgDe(m.prefixo);
      if (svg) {
        svg.classList.remove('ao-vivo');
        svg.querySelectorAll('.no').forEach(function (n) {
          n.classList.remove('rodando', 'feito');
        });
        svg.querySelectorAll('.arco').forEach(function (a) { a.classList.remove('chegando'); });
      }
      var st = document.getElementById(m.prefixo + '-status');
      if (st) st.innerHTML = m.texto;
    });
  }
  registrar();
})();
"""
