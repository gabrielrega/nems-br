/* Gráficos da interface do NEMS-BR. Cada <figure class="g" data-spec="..."> vira um SVG com
   leitura por mouse e teclado, tabela, CSV e PNG. Sem dependências. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var TINTA = '#16232b', SEC = '#56666e', GRADE = '#e3e9ea', EIXO = '#b9c5c8';
  var FONTE = '"IBM Plex Sans", system-ui, sans-serif';
  var anoMarcado = null;

  function el(nome, attrs, pai) {
    var e = document.createElementNS(NS, nome);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (pai) pai.appendChild(e);
    return e;
  }
  function fmt(v, casas) {
    if (v === null || v === undefined) return '–';
    return v.toLocaleString('pt-BR', { minimumFractionDigits: casas, maximumFractionDigits: casas })
      .replace('-', '−');
  }
  function escala(lo, hi, n) {
    if (hi === lo) { var f = Math.abs(hi) * 0.1 || 1; lo -= f; hi += f; }
    var bruto = (hi - lo) / n, p = Math.pow(10, Math.floor(Math.log10(bruto))), r = bruto / p;
    var passo = (r <= 1 ? 1 : r <= 2 ? 2 : r <= 2.5 ? 2.5 : r <= 5 ? 5 : 10) * p;
    var t = [], a = Math.floor(lo / passo + 1e-9) * passo, b = Math.ceil(hi / passo - 1e-9) * passo;
    for (var x = a; x <= b + passo / 2; x += passo) t.push(Math.abs(x) < passo / 1e6 ? 0 : x);
    var casas = Math.max(0, -Math.floor(Math.log10(passo) + 1e-9) + (r > 2 && r <= 2.5 ? 1 : 0));
    return { t: t, casas: Math.min(casas, 6) };
  }

  function acumulado(s) {
    var base = s.anos.map(function () { return 0; });
    return s.series.map(function (x) {
      var de = base.slice();
      base = base.map(function (b, k) { return b + (x.v[k] || 0); });
      return { de: de, ate: base.slice() };
    });
  }

  function desenhar(fig) {
    var area = fig.querySelector('.g-area');
    var L = area.clientWidth;
    if (L < 60) return;
    var s = fig._spec || (fig._spec = JSON.parse(fig.dataset.spec));
    fig._larg = L;
    var A = s.altura, empilha = s.tipo === 'areas', barras = s.tipo === 'barras';
    var pilha = empilha ? acumulado(s) : null;
    var todos = [];
    s.series.forEach(function (x, i) {
      (empilha ? pilha[i].ate : x.v).forEach(function (v) { if (v !== null) todos.push(v); });
    });
    var antigo = area.querySelector('svg');
    if (antigo) antigo.remove();
    if (!todos.length) { area.textContent = 'Sem valores para mostrar.'; return; }
    var lo = Math.min.apply(null, todos), hi = Math.max.apply(null, todos);
    if (s.ymax) hi = Math.max(hi, s.ymax);
    // áreas e barras partem do zero; a linha também, se já passa perto dele
    if (empilha || barras || (lo > 0 && lo < hi * 0.35)) lo = Math.min(lo, 0);
    if (!empilha && !barras && hi - lo < Math.abs(hi) * 0.02) {
      var folga = Math.abs(hi) * 0.05 || 1; lo -= folga; hi += folga;
    }
    var e = escala(lo, hi, A < 170 ? 3 : 4);
    lo = e.t[0]; hi = e.t[e.t.length - 1];
    var rot = e.t.map(function (v) { return fmt(v, e.casas); });
    var mE = Math.max.apply(null, rot.map(function (r) { return r.length; })) * 6.6 + 12;
    var mD = 14, mC = s.corte ? 24 : 10, mB = 24, n = s.anos.length;
    var pasX = n > 1 ? (L - mE - mD) / (barras ? n : n - 1) : 0;
    var X = function (k) { return mE + pasX * (barras ? k + 0.5 : k) + (n === 1 && !barras ? (L - mE - mD) / 2 : 0); };
    var Y = function (v) { return mC + (A - mC - mB) * (1 - (v - lo) / (hi - lo)); };
    var svg = el('svg', { viewBox: '0 0 ' + L + ' ' + A, width: L, height: A, role: 'img', tabindex: 0,
      'aria-label': s.titulo + ', ' + s.unidade + '. Use as setas para ler os valores.' });
    var kc = s.corte ? s.anos.indexOf(s.corte) : -1, xc = kc >= 0 && kc < n - 1 ? X(kc) : null;
    if (xc !== null) {  // fundo do período observado, com os nomes dos dois lados
      el('rect', { x: mE, y: mC, width: Math.max(xc - mE, 0), height: A - mC - mB, fill: '#eef3f4' }, svg);
      [['observado', xc - 5, 'end'], ['projeção', xc + 5, 'start']].forEach(function (r) {
        var t = el('text', { x: r[1], y: mC - 8, 'text-anchor': r[2], 'font-size': 11.5, fill: SEC, 'font-family': FONTE }, svg);
        t.textContent = r[0];
      });
    }
    e.t.forEach(function (v, i) {
      el('line', { x1: mE, x2: L - mD, y1: Y(v), y2: Y(v), stroke: v === 0 ? EIXO : GRADE, 'stroke-width': 1 }, svg);
      var t = el('text', { x: mE - 7, y: Y(v) + 4, 'text-anchor': 'end', 'font-size': 11.5, fill: SEC, 'font-family': FONTE }, svg);
      t.textContent = rot[i];
    });
    // anos: múltiplos do passo que cabe, sempre em posições redondas
    var cada = [1, 2, 5, 10, 20].find(function (p) { return p * pasX >= 38; }) || 20, ultimo = -99;
    s.anos.forEach(function (a, k) {
      if (a % cada && n > 1) return;
      if (X(k) - ultimo < 30) return;
      ultimo = X(k);
      var t = el('text', { x: Math.min(X(k), L - 14), y: A - 6, 'text-anchor': 'middle', 'font-size': 11.5, fill: SEC, 'font-family': FONTE }, svg);
      t.textContent = a;
    });
    var marca = el('line', { 'class': 'g-marca', y1: mC, y2: A - mB, stroke: TINTA, 'stroke-width': 1, 'stroke-dasharray': '2 3', opacity: 0 }, svg);
    function trechos(vs) {
      var out = [], at = [];
      vs.forEach(function (v, k) { if (v === null) { if (at.length) out.push(at); at = []; } else at.push(k); });
      if (at.length) out.push(at);
      return out;
    }
    if (empilha) {
      s.series.forEach(function (x, i) {
        var p = pilha[i], ida = '', volta = '';
        s.anos.forEach(function (_, k) {
          ida += (k ? 'L' : 'M') + X(k).toFixed(1) + ',' + Y(p.ate[k]).toFixed(1);
          volta = 'L' + X(k).toFixed(1) + ',' + Y(p.de[k]).toFixed(1) + volta;
        });
        if (n === 1) { ida = 'M' + (X(0) - 20) + ',' + Y(p.ate[0]) + 'h40'; volta = 'V' + Y(p.de[0]) + 'h-40'; }
        el('path', { d: ida + volta + 'Z', fill: x.cor }, svg);
      });
      s.series.forEach(function (_, i) {  // separação entre camadas
        if (i === s.series.length - 1) return;
        var d = s.anos.map(function (_, k) { return (k ? 'L' : 'M') + X(k).toFixed(1) + ',' + Y(pilha[i].ate[k]).toFixed(1); }).join('');
        el('path', { d: d, fill: 'none', stroke: '#fff', 'stroke-width': 1.5 }, svg);
      });
    } else if (barras) {
      var w = Math.max(Math.min(pasX - 2, 24), 2);
      s.series[0].v.forEach(function (v, k) {
        if (v === null) return;
        var cor = (s.series[0].cores || [])[k] || s.series[0].cor, y = Y(Math.max(v, 0)), h = Math.abs(Y(v) - Y(0)), r = Math.min(3, w / 2, h);
        el('path', { d: 'M' + (X(k) - w / 2) + ',' + (y + h) + 'v' + -(h - r) + 'q0,' + -r + ' ' + r + ',' + -r + 'h' + (w - 2 * r) + 'q' + r + ',0 ' + r + ',' + r + 'v' + (h - r) + 'z', fill: cor }, svg);
      });
    } else {
      var obs = xc !== null && s.series.find(function (x) { return x.obs; });
      if (obs && obs.v[kc] !== null) s.series.forEach(function (x) {  // emenda com a projeção
        if (x.obs || x.v[kc + 1] === null || x.v[kc + 1] === undefined) return;
        el('path', { d: 'M' + X(kc) + ',' + Y(obs.v[kc]) + 'L' + X(kc + 1) + ',' + Y(x.v[kc + 1]), fill: 'none', stroke: x.cor, 'stroke-width': 2, 'stroke-linecap': 'round', opacity: 0.55 }, svg);
      });
      s.series.slice().reverse().forEach(function (x) {
        trechos(x.v).forEach(function (t) {
          if (t.length === 1) { el('circle', { cx: X(t[0]), cy: Y(x.v[t[0]]), r: 4, fill: x.cor }, svg); return; }
          el('path', { d: t.map(function (k, i) { return (i ? 'L' : 'M') + X(k).toFixed(1) + ',' + Y(x.v[k]).toFixed(1); }).join(''),
            fill: 'none', stroke: x.cor, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round' }, svg);
        });
      });
    }
    if (xc !== null) el('line', { x1: xc, x2: xc, y1: mC - 18, y2: A - mB, stroke: '#7d8d94', 'stroke-width': 1 }, svg);
    var mira = el('g', { 'class': 'g-mira', opacity: 0 }, svg);
    var fio = el('line', { y1: mC, y2: A - mB, stroke: SEC, 'stroke-width': 1 }, mira);
    var pontos = empilha || barras ? [] : s.series.map(function (x) {
      return el('circle', { r: 4.5, fill: x.cor, stroke: '#fff', 'stroke-width': 2 }, mira);
    });
    var atual = -1;
    function ler(k, px, py) {
      atual = k;
      mira.setAttribute('opacity', 1);
      fio.setAttribute('x1', X(k)); fio.setAttribute('x2', X(k));
      pontos.forEach(function (c, i) {
        var v = s.series[i].v[k];
        c.setAttribute('opacity', v === null ? 0 : 1);
        if (v !== null) { c.setAttribute('cx', X(k)); c.setAttribute('cy', Y(v)); }
      });
      dica(s, k, px, py);
    }
    function indice(ev) {
      var r = svg.getBoundingClientRect();
      var k = pasX ? (barras ? Math.floor((ev.clientX - r.left - mE) / pasX) : Math.round((ev.clientX - r.left - mE) / pasX)) : 0;
      return Math.max(0, Math.min(n - 1, k));
    }
    function sair() { atual = -1; mira.setAttribute('opacity', 0); caixa().style.display = 'none'; }
    svg.addEventListener('pointermove', function (ev) { ler(indice(ev), ev.clientX, ev.clientY); });
    svg.addEventListener('pointerleave', sair);
    svg.addEventListener('blur', sair);
    svg.addEventListener('click', function (ev) {
      if (s.marca && window.Shiny && !(s.corte && s.anos[indice(ev)] <= s.corte)) Shiny.setInputValue('g_ano_clique', s.anos[indice(ev)], { priority: 'event' });
    });
    svg.addEventListener('keydown', function (ev) {
      var d = { ArrowLeft: -1, ArrowRight: 1 }[ev.key];
      if (ev.key === 'Escape') { sair(); return; }
      if (!d) return;
      ev.preventDefault();
      var k = atual < 0 ? (d > 0 ? 0 : n - 1) : Math.max(0, Math.min(n - 1, atual + d));
      var r = svg.getBoundingClientRect();
      ler(k, r.left + X(k), r.top + 20);
    });
    fig._marcar = function () {
      var k = s.marca ? s.anos.indexOf(anoMarcado) : -1;
      marca.setAttribute('opacity', k < 0 ? 0 : 0.75);
      if (k >= 0) { marca.setAttribute('x1', X(k)); marca.setAttribute('x2', X(k)); svg.insertBefore(marca, mira); }
    };
    area.insertBefore(svg, area.firstChild);
    fig._marcar();
    if (!fig.querySelector('.g-acoes')) acoes(fig, s);
  }

  // --- leitura -------------------------------------------------------------------
  var _caixa;
  function caixa() {
    if (!_caixa) { _caixa = document.createElement('div'); _caixa.className = 'g-dica'; document.body.appendChild(_caixa); }
    return _caixa;
  }
  function dica(s, k, px, py) {
    var c = caixa();
    c.textContent = '';
    var cab = document.createElement('b');
    cab.textContent = (s.eixo === 'ano' ? '' : s.eixo + ' ') + s.anos[k];
    c.appendChild(cab);
    var tab = document.createElement('table');
    function linha(nome, v, cor) {
      var tr = tab.insertRow(), a = tr.insertCell(), b = tr.insertCell(), i = document.createElement('i');
      if (cor) i.style.background = cor;
      a.appendChild(i); a.appendChild(document.createTextNode(nome));
      b.textContent = fmt(v, s.casas);
    }
    var ordem = s.tipo === 'areas' ? s.series.slice().reverse() : s.series;
    ordem.forEach(function (x) {
      if (x.v[k] === null && s.corte) return;  // cada período tem as suas séries
      linha(x.nome, x.v[k], (x.cores || [])[k] || x.cor);
    });
    if (s.tipo === 'areas' && s.series.length > 1) {
      linha('Total', s.series.reduce(function (t, x) { return t + (x.v[k] || 0); }, 0), null);
      tab.rows[tab.rows.length - 1].className = 'total';
    }
    c.appendChild(tab);
    var u = document.createElement('small'); u.textContent = s.unidade; c.appendChild(u);
    c.style.display = 'block';
    var r = c.getBoundingClientRect();
    var x = px + 16 + r.width > innerWidth ? px - r.width - 16 : px + 16;
    c.style.left = Math.max(4, x) + 'px';
    c.style.top = Math.max(4, Math.min(py - r.height / 2, innerHeight - r.height - 4)) + 'px';
  }

  // --- tabela, CSV e PNG ----------------------------------------------------------
  function baixar(nome, blob) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = nome;
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }
  function nomeArq(s, ext) {
    return s.arquivo.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_|_$/g, '').toLowerCase() + '.' + ext;
  }
  function csv(s) {
    var q = function (t) { return '"' + String(t).replace(/"/g, '""') + '"'; };
    var lin = [[s.eixo].concat(s.series.map(function (x) { return q(x.nome + ' (' + s.unidade + ')'); })).join(';')];
    s.anos.forEach(function (a, k) {
      lin.push([a].concat(s.series.map(function (x) { return x.v[k] === null ? '' : String(x.v[k]).replace('.', ','); })).join(';'));
    });
    baixar(nomeArq(s, 'csv'), new Blob(['\ufeff' + lin.join('\r\n')], { type: 'text/csv;charset=utf-8' }));
  }
  function png(fig, s) {
    var svg = fig.querySelector('.g-area svg');
    if (!svg) return;
    var L = fig._larg, copia = svg.cloneNode(true), y = 40;
    copia.querySelector('.g-mira').remove();
    var fora = el('svg', { xmlns: NS });
    var fundo = el('rect', { x: 0, y: 0, width: '100%', height: '100%', fill: '#fff' }, fora);
    var t = el('text', { x: 12, y: 24, 'font-size': 15, 'font-weight': 600, fill: TINTA, 'font-family': FONTE }, fora);
    t.textContent = s.titulo;
    var u = el('text', { x: 12, y: y, 'font-size': 12, fill: SEC, 'font-family': FONTE }, fora);
    u.textContent = s.unidade;
    if (s.series.length > 1) {
      var x = 12; y += 20;
      s.series.forEach(function (z) {
        var larg = z.nome.length * 6.7 + 26;
        if (x + larg > L && x > 12) { x = 12; y += 18; }
        el('rect', { x: x, y: y - 9, width: 10, height: 10, rx: 2, fill: z.cor }, fora);
        var r = el('text', { x: x + 14, y: y, 'font-size': 12, fill: TINTA, 'font-family': FONTE }, fora);
        r.textContent = z.nome; x += larg;
      });
    }
    y += 10;
    copia.setAttribute('y', y);
    fora.appendChild(copia);
    var A = y + s.altura + 8;
    fora.setAttribute('width', L); fora.setAttribute('height', A); fora.setAttribute('viewBox', '0 0 ' + L + ' ' + A);
    var img = new Image();
    img.onload = function () {
      var c = document.createElement('canvas'); c.width = L * 3; c.height = A * 3;
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      c.toBlob(function (b) { baixar(nomeArq(s, 'png'), b); });
    };
    img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(new XMLSerializer().serializeToString(fora));
  }
  function tabela(fig, s, botao) {
    var velha = fig.querySelector('.g-tabela'), area = fig.querySelector('.g-area');
    if (velha) { velha.remove(); area.style.display = ''; botao.textContent = 'Tabela'; return; }
    var div = document.createElement('div'); div.className = 'g-tabela'; div.style.maxHeight = s.altura + 'px'; div.tabIndex = 0;
    var t = document.createElement('table'), cab = t.createTHead().insertRow();
    [s.eixo === 'ano' ? 'Ano' : s.eixo].concat(s.series.map(function (x) { return x.nome; })).forEach(function (c) {
      var th = document.createElement('th'); th.textContent = c; cab.appendChild(th);
    });
    var corpo = t.createTBody();
    s.anos.forEach(function (a, k) {
      var tr = corpo.insertRow();
      tr.insertCell().textContent = a;
      s.series.forEach(function (x) { tr.insertCell().textContent = fmt(x.v[k], s.casas); });
    });
    div.appendChild(t); area.style.display = 'none'; area.after(div); botao.textContent = 'Gráfico';
  }
  function acoes(fig, s) {
    var d = document.createElement('div'); d.className = 'g-acoes';
    [['Tabela', function (b) { tabela(fig, s, b); }], ['CSV', function () { csv(s); }], ['PNG', function () { png(fig, s); }]].forEach(function (x) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = x[0];
      b.setAttribute('aria-label', x[0] + ': ' + s.titulo);
      b.addEventListener('click', function () { x[1](b); });
      d.appendChild(b);
    });
    fig.querySelector('figcaption').appendChild(d);
  }

  // --- ciclo de vida ---------------------------------------------------------------
  var vigia = new ResizeObserver(function (es) {
    es.forEach(function (e) {
      var fig = e.target.closest('.g');
      if (fig && Math.abs(e.target.clientWidth - (fig._larg || 0)) > 1) desenhar(fig);
    });
  });
  function achar(raiz) {
    (raiz.querySelectorAll ? raiz.querySelectorAll('.g[data-spec]') : []).forEach(function (f) {
      if (f._visto) return;
      f._visto = true;
      vigia.observe(f.querySelector('.g-area'));
    });
  }
  function iniciar() {
    achar(document);
    new MutationObserver(function (ms) {
      ms.forEach(function (m) { m.addedNodes.forEach(function (n) { if (n.nodeType === 1 && n.parentNode) achar(n.parentNode); }); });
    }).observe(document.body, { childList: true, subtree: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', iniciar); else iniciar();

  // o Shiny dispara este evento pelo jQuery, que um addEventListener não ouve
  if (window.jQuery) jQuery(document).on('shiny:inputchanged', function (e) {
    if (e.name === 'g_ano') { anoMarcado = +e.value; document.querySelectorAll('.g').forEach(function (f) { if (f._marcar) f._marcar(); }); }
  });

  // botões e linhas que avisam o servidor: data-acao="nome" data-valor="..."
  function acionar(b) {
    if (window.Shiny) Shiny.setInputValue('acao', { nome: b.dataset.acao, valor: b.dataset.valor || '' }, { priority: 'event' });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-acao]');
    if (b) acionar(b);
  });
  document.addEventListener('keydown', function (e) {
    var b = e.target.matches && e.target.matches('tr[data-acao]') ? e.target : null;
    if (b && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); acionar(b); }
  });

  // no celular, escolher uma aba fecha o menu
  document.addEventListener('shown.bs.tab', function () {
    var m = document.querySelector('.navbar-collapse.show'), b = document.querySelector('.navbar-toggler');
    if (m && b) b.click();
  });

  function registrar() {
    if (!window.Shiny || !Shiny.addCustomMessageHandler) return setTimeout(registrar, 100);
    Shiny.addCustomMessageHandler('nems_mudou', function (chaves) {
      document.querySelectorAll('.n-campo').forEach(function (c) {
        c.classList.toggle('mudou', chaves.indexOf(c.dataset.chave) >= 0);
      });
    });
  }
  registrar();
})();
