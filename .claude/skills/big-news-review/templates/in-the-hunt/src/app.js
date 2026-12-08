(function () {
  var D = JSON.parse(document.getElementById('hunt-data').textContent);
  var model = window.HuntModel.make(D);
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var q = new URLSearchParams(location.search);
  var demo = q.get('demo');
  var cards = [].slice.call(document.querySelectorAll('.hcard'));
  var live = document.getElementById('live');
  var board = document.getElementById('this-run');
  var NS = 'http://www.w3.org/2000/svg';
  var runs = 0;
  var tally = {};
  D.hunters.forEach(function (h) { tally[h] = 0; });
  function f2(x) { return x.toFixed(2); }
  function up(s) { return s.toUpperCase(); }

  /* ---------- the games and the panels ---------- */
  var GAME = { HD: ['Hegs', 'Dano'], SJ: ['Scody', 'Jake'], CT: ['Conor', 'Tom'], ID: ['Ian', 'Dara'] };
  var ORDER = { Hegs: ['HD'], Jake: ['SJ', 'CT', 'ID'], Scody: ['SJ', 'CT', 'ID'], Conor: ['CT', 'SJ', 'ID'], Dara: ['ID', 'SJ', 'CT'] };
  var CIDX = { SJ: 0, CT: 1, ID: 2 };
  function other(g, w) { return GAME[g][0] === w ? GAME[g][1] : GAME[g][0]; }
  function shots(nick, win, scores) {
    var gs = ORDER[nick];
    return gs.map(function (g, i) {
      var w = win[g], l = other(g, w);
      return { t: 'shot', w: w, l: l, cap: 'SHOT ' + (i + 1) + ' OF ' + gs.length + ' · ' + up(w) + ' BEATS ' + up(l),
        sub: scores ? 'This run: ' + w + ' ' + f2(scores[w]) + ' to ' + l + ' ' + f2(scores[l]) : w + ' wins this one in ' + D.gameWin[w] + ' of the simulations' };
    });
  }
  function verdict(nick, inn) {
    return { t: 'v', inn: inn, cap: inn ? 'BAGGED: IN' : 'GOT AWAY: OUT', sub: inn ? nick + ' has a playoff place' : nick + ' misses out' };
  }
  function routePanels(nick, w, tied, sub) {
    var win = {};
    if (nick === 'Hegs') win.HD = w[0]; else ['SJ', 'CT', 'ID'].forEach(function (g) { win[g] = w[CIDX[g]]; });
    var ps = shots(nick, win, null);
    if (tied.length) ps.push({ t: 'pts', cap: 'DOWN TO POINTS', sub: sub, rows: tied.map(function (n) { return { n: n, total: D.teams[n].pf }; }) });
    ps.push(verdict(nick, true));
    return ps;
  }
  function runPanels(nick, r) {
    var win = {};
    Object.keys(GAME).forEach(function (g) { win[g] = r.score[GAME[g][0]] > r.score[GAME[g][1]] ? GAME[g][0] : GAME[g][1]; });
    var ps = shots(nick, win, r.score);
    var o = r.order, lvl = r.wins[o[5]];
    if (r.wins[o[6]] === lvl && r.wins[o[5]] === lvl) {
      var tie = o.filter(function (n) { return r.wins[n] === lvl; });
      if (tie.length > 1 && tie.indexOf(nick) >= 0) {
        var seats = 6 - o.indexOf(tie[0]);
        var rows = tie.map(function (n, i) { return { n: n, total: r.pf[n], add: r.score[n], inn: i < seats }; });
        var ins = rows.filter(function (x) { return x.inn; }).map(function (x) { return x.n; });
        ps.push({ t: 'pts', cap: 'DOWN TO POINTS', rows: rows, run: true,
          sub: 'Down to points: ' + (ins.length === 1 ? ins[0] + ' takes the last place on ' + f2(rows[0].total) : ins.join(' and ') + ' take the last two places') });
      }
    }
    ps.push(verdict(nick, !!r.inn[nick]));
    return ps;
  }

  /* ---------- drawing a panel ---------- */
  function el(name, attrs, text) {
    var e = document.createElementNS(NS, name);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (text !== undefined) e.textContent = text;
    if (name === 'text') e.style.textAnchor = attrs['text-anchor'] || 'middle';
    return e;
  }
  function drawPoints(card, p) {
    var g = card.querySelector('.pt-rows');
    while (g.firstChild) g.removeChild(g.firstChild);
    var tot = p.rows.map(function (r) { return r.total; });
    var hi = Math.max.apply(null, tot), lo0 = Math.min.apply(null, tot);
    var lo = lo0 - (hi - lo0) * 0.6 - 8;
    var rh = Math.min(27, 118 / p.rows.length);
    p.rows.forEach(function (r, i) {
      var y = 40 + i * rh;
      var len = 124 * (r.total - lo) / (hi - lo);
      var row = el('g', {});
      var u = el('use', { href: '#m-' + r.n.toLowerCase(), x: 14, y: y - 1, width: 34, height: 25.5 }); row.appendChild(u);
      row.appendChild(el('text', { x: 52, y: y + 15, 'font-size': 13, fill: '#14211B', 'text-anchor': 'start' }, up(r.n)));
      var bar = el('rect', { class: 'pt-bar', x: 100, y: y + 3, width: len, height: rh * 0.6, rx: 3, fill: r.inn === false ? '#9aa39e' : '#175C37', stroke: '#2a1f16', 'stroke-width': 1.2 });
      bar.style.animationDelay = (0.1 + i * 0.12) + 's';
      row.appendChild(bar);
      row.appendChild(el('text', { x: 100 + len + 5, y: y + 15, 'font-size': 12.5, fill: '#14211B', 'text-anchor': 'start' }, f2(r.total)));
      if (p.run) {
        var pill = el('g', {});
        pill.appendChild(el('rect', { x: 266, y: y + 2, width: 38, height: rh * 0.72, rx: 4, fill: r.inn ? '#175C37' : '#B3261E' }));
        pill.appendChild(el('text', { x: 285, y: y + 15, 'font-size': 12, fill: '#fff' }, r.inn ? 'IN' : 'OUT'));
        row.appendChild(pill);
      }
      g.appendChild(row);
    });
    if (p.run) g.appendChild(el('text', { x: 160, y: 164, 'font-size': 9.5, fill: '#5A6560' }, 'WEEK 13 POINTS PLUS THIS RUN’S WEEK 14 SCORE'));
    else g.appendChild(el('text', { x: 160, y: 164, 'font-size': 9.5, fill: '#5A6560' }, 'WEEK 13 POINTS FOR'));
  }
  function setText(card, sel, t) { [].forEach.call(card.querySelectorAll(sel), function (e) { e.textContent = t; }); }
  function show(card, p, i, n, frozen) {
    var st = card._p;
    card.dataset.ph = 'idle';
    void card.offsetWidth;
    var ph;
    if (p.t === 'shot') {
      var use = card.querySelector('.tg-use');
      use.setAttribute('href', '#m-' + p.l.toLowerCase());
      setText(card, '.tg-n', up(p.l)); setText(card, '.tg-pn', up(p.l));
      setText(card, '.who', up(p.w));
      ph = (reduce || frozen) ? 'end' : 'shot';
    } else if (p.t === 'pts') {
      drawPoints(card, p);
      ph = 'points';
    } else {
      setText(card, '.who', up(card.dataset.nick));
      var ov = card.querySelector('.ov');
      ov.textContent = p.cap; ov.className = 'ov ' + (p.inn ? 'in' : 'out');
      ph = p.inn ? 'verdict-in' : 'verdict-out';
      if (st.run) {
        var s = card.querySelector('.stamp'); s.className = 'stamp ' + (p.inn ? 'in' : 'out'); s.innerHTML = '<b></b>'; s.firstChild.textContent = p.cap;
      }
    }
    card.dataset.ph = ph;
    card.querySelector('.cap-t').textContent = p.cap;
    card.querySelector('.cap-o').textContent = p.sub || '';
    var dots = card.querySelectorAll('.dot');
    [].forEach.call(dots, function (d, k) { d.className = 'dot' + (k < i ? ' done' : k === i ? ' on' : ''); });
  }
  function dur(p) { return reduce ? 1500 : p.t === 'shot' ? 2000 : p.t === 'pts' ? 2100 : 2200; }

  /* ---------- the player: loops a route, or plays one run once ---------- */
  function setup(card) { card._p = { panels: [], i: 0, loop: true, run: false, timer: null, active: false, wait: false, cfg: null }; }
  function start(card, panels, loop, run) {
    var p = card._p;
    clearTimeout(p.timer);
    p.cfg = { panels: panels, loop: loop, run: run };
    p.panels = panels; p.i = 0; p.loop = loop; p.run = run; p.active = true; p.wait = false;
    var dots = card.querySelector('.dots'); dots.innerHTML = '';
    panels.forEach(function () { var d = document.createElement('span'); d.className = 'dot'; dots.appendChild(d); });
    if (card._vis || !('IntersectionObserver' in window)) go(card); else { show(card, panels[0], 0, panels.length, false); p.wait = true; }
  }
  function go(card) {
    var p = card._p;
    if (!p.active) return;
    var pn = p.panels[p.i];
    show(card, pn, p.i, p.panels.length, false);
    p.timer = setTimeout(function () {
      if (!card._vis && 'IntersectionObserver' in window) { p.i += 1; p.wait = true; return; }
      next(card);
    }, dur(pn));
  }
  function next(card) {
    var p = card._p;
    p.i += 1;
    if (p.i >= p.panels.length) {
      if (!p.loop) { p.active = false; return; }
      p.i = 0; p.timer = setTimeout(function () { go(card); }, 500); return;
    }
    go(card);
  }
  function resume(card) {
    var p = card._p;
    if (!p.wait) return;
    p.wait = false;
    if (p.i >= p.panels.length) { if (!p.loop) { p.active = false; return; } p.i = 0; }
    go(card);
  }

  /* ---------- routes on each card ---------- */
  function rowPanels(card, btn) {
    var nick = card.dataset.nick;
    var tied = btn.dataset.tied ? btn.dataset.tied.split(',') : [];
    return routePanels(nick, btn.dataset.w.split(','), tied, btn.dataset.sub);
  }
  function playRow(card, btn) {
    [].forEach.call(card.querySelectorAll('.rt'), function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
    start(card, rowPanels(card, btn), true, false);
  }
  cards.forEach(function (card) {
    setup(card);
    var rows = [].slice.call(card.querySelectorAll('.rt'));
    rows.forEach(function (b) { b.addEventListener('click', function () { playRow(card, b); }); });
    card.querySelector('.replay').addEventListener('click', function () {
      var c = card._p.cfg; if (c) start(card, c.panels, c.loop, c.run);
    });
    card._rows = rows;
  });

  /* ---------- visibility: loops pause off screen, a pending run plays when the card comes into view ---------- */
  var io = null;
  if ('IntersectionObserver' in window) {
    io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var c = e.target.closest('.hcard');
        c._vis = e.isIntersecting;
        c.classList.toggle('off', !e.isIntersecting);
        if (e.isIntersecting) resume(c);
      });
    }, { threshold: 0.35 });
    cards.forEach(function (c) { c._vis = false; c.classList.add('off'); io.observe(c.querySelector('.scene')); });
  }

  /* ---------- run ---------- */
  function run(fromHero) {
    var w = model.week(Math.random);
    runs += 1;
    var inHunters = D.hunters.filter(function (h) { return w.inn[h]; });
    D.hunters.forEach(function (h, i) {
      if (w.inn[h]) tally[h] += 1;
      [].forEach.call(cards[i].querySelectorAll('.rt'), function (b) { b.setAttribute('aria-pressed', 'false'); });
      start(cards[i], runPanels(h, w), false, true);
    });
    var ul = document.getElementById('games');
    ul.innerHTML = '';
    D.schedule.forEach(function (g) {
      var a = g[0], b = g[1], aw = w.score[a] > w.score[b];
      var li = document.createElement('li');
      var l = document.createElement('span'), r = document.createElement('span'), v = document.createElement('span');
      l.className = 'l ' + (aw ? 'w' : 'lo'); r.className = 'r ' + (aw ? 'lo' : 'w');
      l.appendChild(document.createTextNode(a + ' '));
      var ln = document.createElement('span'); ln.className = 'n'; ln.textContent = f2(w.score[a]); l.appendChild(ln);
      var rn = document.createElement('span'); rn.className = 'n'; rn.textContent = f2(w.score[b]);
      r.appendChild(rn); r.appendChild(document.createTextNode(' ' + b));
      v.className = 'v'; v.textContent = 'v';
      li.appendChild(l); li.appendChild(v); li.appendChild(r);
      ul.appendChild(li);
    });
    var res = 'This run: ' + inHunters.join(' and ') + ' take the last two places.';
    document.getElementById('run-result').textContent = res;
    var tl = D.hunters.map(function (h) { return h + ' ' + tally[h]; }).join(', ');
    document.getElementById('run-tally').textContent = 'Your hunts so far (' + runs + ' run' + (runs === 1 ? '' : 's') + '): ' + tl + '.';
    document.getElementById('bar-count').textContent = runs;
    board.hidden = false;
    document.getElementById('nav-run').hidden = false;
    live.textContent = 'Run ' + runs + '. ' + res;
    if (fromHero) {
      var t = document.getElementById('hunters');
      if (t && t.scrollIntoView) t.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'start' });
    }
  }
  [].forEach.call(document.querySelectorAll('[data-run]'), function (b) {
    b.addEventListener('click', function () { run(b.getAttribute('data-run') === 'hero'); });
  });

  /* sticky bar on phones once the hero button has scrolled away */
  var bar = document.getElementById('runbar'), heroBtn = document.getElementById('hero-run');
  if (bar && heroBtn && 'IntersectionObserver' in window) {
    new IntersectionObserver(function (es) {
      var gone = !es[0].isIntersecting && es[0].boundingClientRect.top < 0;
      bar.classList.toggle('show', gone);
      document.body.classList.toggle('has-bar', gone);
    }).observe(heroBtn);
  }

  /* ---------- review hooks ----------
     ?demo=route&card=jake&route=0&panel=2   freeze one panel (end frame) of a route; card=all for every card
     ?demo=run&card=jake&seed=1&panel=N       freeze a panel of a seeded run that ends in a points panel */
  function mulberry(a) { return function () { a |= 0; a = a + 0x6D2B79F5 | 0; var t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
  function freeze(card, panels, idx) {
    card._p.active = false; card._p.panels = panels;
    var dots = card.querySelector('.dots'); dots.innerHTML = '';
    panels.forEach(function () { var d = document.createElement('span'); d.className = 'dot'; dots.appendChild(d); });
    card.classList.remove('off'); card._vis = true;
    var tq = q.get('t');
    if (tq !== null) { card.classList.add('seek'); card.style.setProperty('--t', tq + 's'); } else card.classList.add('end');
    show(card, panels[idx], idx, panels.length, tq === null);
  }
  if (demo === 'route' || demo === 'run') {
    if (io) cards.forEach(function (c) { io.unobserve(c.querySelector('.scene')); });
    var which = (q.get('card') || 'all').toLowerCase();
    var seed = parseInt(q.get('seed') || '1', 10), rnd = mulberry(seed);
    cards.forEach(function (c) {
      if (which !== 'all' && c.dataset.nick.toLowerCase() !== which) return;
      var panels;
      if (demo === 'route') panels = rowPanels(c, c._rows[parseInt(q.get('route') || '0', 10)]);
      else {
        var r, tries = 0;
        do { r = model.week(rnd); panels = runPanels(c.dataset.nick, r); tries += 1; } while (!panels.some(function (p) { return p.t === 'pts'; }) && tries < 5000);
      }
      var pi = q.get('panel');
      var idx = pi === null ? (demo === 'run' ? panels.findIndex(function (p) { return p.t === 'pts'; }) : 0) : Math.min(parseInt(pi, 10), panels.length - 1);
      if (demo === 'run') c._p.run = true;
      freeze(c, panels, idx);
      if (demo === 'route') c._rows[parseInt(q.get('route') || '0', 10)].setAttribute('aria-pressed', 'true');
    });
  } else {
    /* on load: every card loops its best route (the first row), ending IN */
    cards.forEach(function (c) { if (c._rows.length) playRow(c, c._rows[0]); });
  }
  window.__hunt = { run: run, model: model, cards: cards, runPanels: runPanels };
})();
