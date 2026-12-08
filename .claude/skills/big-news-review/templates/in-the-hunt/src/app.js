(function () {
  var D = JSON.parse(document.getElementById('hunt-data').textContent);
  var model = window.HuntModel.make(D);
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var q = new URLSearchParams(location.search);
  var demo = q.get('demo');
  var cards = [].slice.call(document.querySelectorAll('.hcard'));
  var live = document.getElementById('live');
  var board = document.getElementById('this-run');
  var runs = 0;
  var tally = {};
  D.hunters.forEach(function (h) { tally[h] = 0; });
  function f2(x) { return x.toFixed(2); }

  /* scenes: pause idle loops off screen, and play a pending hit or miss when a card scrolls into view */
  function setState(card, s) {
    card.dataset.s = 'idle';
    void card.offsetWidth;
    card.dataset.s = s;
  }
  function stampText(card, s) {
    var inn = s === 'hit';
    var t = inn ? 'BAGGED: IN' : 'GOT AWAY: OUT';
    card.querySelector('.ov').textContent = t;
    card.querySelector('.ov').className = 'ov ' + (inn ? 'in' : 'out');
    var st = card.querySelector('.stamp');
    st.className = 'stamp ' + (inn ? 'in' : 'out');
    st.innerHTML = '<b></b>';
    st.firstChild.textContent = t;
  }
  var io = null;
  if ('IntersectionObserver' in window) {
    io = new IntersectionObserver(function (es) {
      es.forEach(function (e) {
        var c = e.target.closest('.hcard');
        c._vis = e.isIntersecting;
        c.classList.toggle('off', !e.isIntersecting);
        if (e.isIntersecting && c._pending) { var p = c._pending; c._pending = null; setState(c, p); }
      });
    }, { threshold: 0.35 });
    cards.forEach(function (c) { c._vis = false; c.classList.add('off'); io.observe(c.querySelector('.scene')); });
  }
  function playCard(card, s) {
    stampText(card, s);
    if (reduce || !io) { card.dataset.s = s; return; }
    if (card._vis) { card._pending = null; setState(card, s); } else { card._pending = s; }
  }

  /* run */
  function run(fromHero) {
    var w = model.week(Math.random);
    runs += 1;
    var inHunters = D.hunters.filter(function (h) { return w.inn[h]; });
    D.hunters.forEach(function (h, i) {
      var s = w.inn[h] ? 'hit' : 'miss';
      if (w.inn[h]) tally[h] += 1;
      playCard(cards[i], s);
    });
    // scoreboard
    var ul = document.getElementById('games');
    ul.innerHTML = '';
    D.schedule.forEach(function (g) {
      var a = g[0], b = g[1], aw = w.score[a] > w.score[b];
      var li = document.createElement('li');
      function side(n, win, cls) {
        var s = document.createElement('span');
        s.className = cls + ' ' + (win ? 'w' : 'lo');
        return s;
      }
      var l = side(a, aw, 'l'), r = side(b, !aw, 'r'), v = document.createElement('span');
      l.innerHTML = ''; r.innerHTML = '';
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

  /* review hooks: ?demo=hit|miss|idle forces every card to that end frame; &t=1.4 freezes it 1.4 s in */
  if (demo === 'hit' || demo === 'miss') {
    cards.forEach(function (c) {
      stampText(c, demo); c.dataset.s = demo; c.classList.remove('off');
      if (q.get('t') !== null) { c.classList.add('seek'); c.style.setProperty('--t', q.get('t') + 's'); } else c.classList.add('end');
    });
    if (io) cards.forEach(function (c) { io.unobserve(c.querySelector('.scene')); });
  } else if (demo === 'idle' && q.get('t') !== null) {
    cards.forEach(function (c) { c.classList.remove('off'); c.classList.add('seek'); c.style.setProperty('--t', q.get('t') + 's'); });
    if (io) cards.forEach(function (c) { io.unobserve(c.querySelector('.scene')); });
  }
  window.__hunt = { run: run, model: model, cards: cards };
})();
