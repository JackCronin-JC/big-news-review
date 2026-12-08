"""Build the season dashboard on the All Weeks page. Usage: python3 -I build_dashboard.py <season.json> <site_dir>

Writes between <!-- dashboard:start --> and <!-- dashboard:end --> in index.html (inserted before
the weeks list the first time), so it can be regenerated every week from season_metrics.py.
Colours: position palette = dataviz reference slots 1-6 (validated light on #FFFFFF, dark on #131E18);
luck = reference diverging blue/red; single series and heat ramp = slot-6 green.
"""
import json, os, re, sys, html

SEASON, SITE = sys.argv[1], sys.argv[2]
Z = json.load(open(SEASON))
N = Z['N']; T = Z['teams']; K = Z['kpi']
POS = ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']
POSN = {'QB': 'Quarterbacks', 'RB': 'Running backs', 'WR': 'Receivers', 'TE': 'Tight ends', 'K': 'Kickers', 'DEF': 'Defences'}
e = lambda s: html.escape(str(s), quote=True)
f2 = lambda x: f"{x:.2f}"
ordn = lambda n: f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"
by_rank = sorted(T.values(), key=lambda t: t['rank'])
rec = lambda t: f"{t['w']}-{t['l']}"

# ------------------------------------------------------------------ KPI tiles
hi, lo, bl, cl, bs = K['high'], K['low'], K['blowout'], K['closest'], K['best_start']
kpis = [
    (f2(hi['score']), 'Highest score', f"{hi['nick']}, Week {hi['week']}"),
    (f2(lo['score']), 'Lowest score', f"{lo['nick']}, Week {lo['week']}"),
    (f2(bl['margin']), 'Biggest win', f"{bl['win']} over {bl['lose']}, Week {bl['week']}"),
    (f2(cl['margin']), 'Closest game', f"{cl['win']} over {cl['lose']}, Week {cl['week']}"),
    (f2(bs['pts']), 'Best game by a player', f"{bs['name']} for {bs['nick']}, Week {bs['week']}"),
    (f2(K['left_total']), 'Left on benches', f"the whole league, {N} weeks"),
]
kpi_html = ''.join(f'<div class="kpi"><div class="kpi-num">{v}</div><div class="kpi-label">{e(l)}</div><div class="kpi-sub">{e(s)}</div></div>' for v, l, s in kpis)

# ------------------------------------------------------------------ heat table
allsc = [x['score'] for t in T.values() for x in t['weeks']]
smin, smax = min(allsc), max(allsc)
def heat_pct(s):
    return round(12 + 88 * (s - smin) / (smax - smin))
rows = []
for t in by_rank:
    cells = []
    for x in t['weeks']:
        p = heat_pct(x['score'])
        res = f"beat {x['opp']}" if x['won'] else f"lost to {x['opp']}"
        tip = f"{t['nick']} · Week {x['week']}|{f2(x['score'])}|{res} {f2(x['pa'])}"
        cells.append(f'<td class="hc{" hi" if p >= 70 else ""}{" won" if x["won"] else ""}" style="--p:{p}%" tabindex="0" data-tip="{e(tip)}">{f2(x["score"])}</td>')
    rows.append(f'<tr><th scope="row">{e(t["nick"])}<span class="hm-rec">{rec(t)}</span></th>{"".join(cells)}<td class="hm-pf">{f2(t["pf"])}</td></tr>')
heat_html = (f'<div class="scroll"><table class="heat"><caption class="sr">Every team\'s score in every week, darker for more points, underlined when they won</caption>'
             f'<thead><tr><th scope="col">Team</th>{"".join(f"<th scope=col>W{w}</th>" for w in range(1, N + 1))}<th scope="col" class="hm-pf">PF</th></tr></thead>'
             f'<tbody>{"".join(rows)}</tbody></table></div>'
             f'<div class="heat-key"><span>{f2(smin)}</span><span class="heat-ramp" aria-hidden="true"></span><span>{f2(smax)}</span>'
             f'<span class="heat-won"><span class="heat-u" aria-hidden="true"></span>won</span></div>')

# ------------------------------------------------------------------ luck (diverging)
lk = sorted(T.values(), key=lambda t: -t['luck'])
mx = max(abs(t['luck']) for t in lk)
luck_rows = []
for t in lk:
    w = 50 * abs(t['luck']) / mx
    side = 'pos' if t['luck'] > 0 else 'neg'
    tip = f"{t['nick']}|{t['luck']:+.2f} wins|{rec(t)} actual · {t['allplay_w']}-{t['allplay_l']} against everyone · {f2(t['xw'])} expected"
    luck_rows.append(f'<div class="lk-row"><div class="lk-name">{e(t["nick"])}<span>{rec(t)} · all-play {t["allplay_w"]}-{t["allplay_l"]}</span></div>'
                     f'<div class="lk-track"><span class="lk-mid"></span><span class="lk-bar {side}" style="width:{w:.2f}%" tabindex="0" data-tip="{e(tip)}"></span></div>'
                     f'<div class="lk-val">{t["luck"]:+.2f}</div></div>')
best_ap = max(T.values(), key=lambda t: t['allplay_w']); luckiest = lk[0]; unluckiest = lk[-1]
ap_top = max(t['allplay_w'] for t in T.values())
ap_lead = sorted((t for t in T.values() if t['allplay_w'] == ap_top), key=lambda t: t['nick'])
if len(ap_lead) == 1:
    ap_txt = (f"{best_ap['nick']} has outscored the other teams {best_ap['allplay_w']} times out of {9 * N} this season, the best all-play record by "
              f"{best_ap['allplay_w'] - sorted(T.values(), key=lambda t: -t['allplay_w'])[1]['allplay_w']}, and is {rec(best_ap)}. ")
else:
    ap_names = [f"{t['nick']} ({rec(t)})" for t in ap_lead]
    ap_txt = (f"{', '.join(ap_names[:-1])} and {ap_names[-1]} have each outscored the other teams {ap_top} times out of {9 * N} this season, "
              f"the joint-best all-play record. ")
luck_txt = (ap_txt
            + f"{luckiest['nick']} is {rec(luckiest)} with an all-play record of {luckiest['allplay_w']}-{luckiest['allplay_l']}.")

# ------------------------------------------------------------------ single-series bars
def hbars(items, fmt, key):
    m = max(v for _, v, _ in items) or 1
    out = []
    for name, v, sub in items:
        out.append(f'<div class="hb-row"><div class="hb-name">{e(name)}{f"<span>{e(sub)}</span>" if sub else ""}</div>'
                   f'<div class="hb-track"><span class="hb-bar{" zero" if v == 0 else ""}" style="width:calc((100% - 4.2rem) * {v / m:.4f})" tabindex="0" data-tip="{e(key(name, v, sub))}"></span>'
                   f'<span class="hb-val">{fmt(v)}</span></div></div>')
    return ''.join(out)
bench_items = [(t['nick'], t['left'], f"{t['perfect']} perfect lineup{'s' if t['perfect'] != 1 else ''}") for t in sorted(T.values(), key=lambda t: -t['left'])]
bench_html = hbars(bench_items, f2, lambda n, v, s: f"{n}|{f2(v)} left on the bench|{s}")
bmax, bmin = bench_items[0], bench_items[-1]
bench_txt = (f"{bmax[0]} has left {f2(bmax[1])} on the bench in {N} weeks. {bmin[0]} has left {f2(bmin[1])}. "
             f"The best possible lineup only counts players who could legally have started.")
wv_items = [(t['nick'], t['adds'], f"{t['trades']} trade{'s' if t['trades'] != 1 else ''}" if t['trades'] else '') for t in sorted(T.values(), key=lambda t: (-t['adds'], t['nick']))]
wv_html = hbars(wv_items, lambda v: str(v), lambda n, v, s: f"{n}|{v} player{'s' if v != 1 else ''} signed|{s or 'no trades'}")
zero = [n for n, v, _ in wv_items if v == 0]
top_wv = [n for n, v, _ in wv_items if v == wv_items[0][1]]
wv_txt = (f"Players signed off waivers or free agency since the draft. "
          + (f"{wv_items[0][0]} has signed {wv_items[0][1]}. " if len(top_wv) == 1 else f"{', '.join(top_wv[:-1])} and {top_wv[-1]} have signed {wv_items[0][1]} each. ")
          + (f"{' and '.join(zero)} {'has' if len(zero) == 1 else 'have'} signed nobody." if zero else ''))

sw_items, SWX = [], {}
for t in T.values():
    sc_ = [x['score'] for x in t['weeks']]
    b_, w_ = max(t['weeks'], key=lambda x: x['score']), min(t['weeks'], key=lambda x: x['score'])
    sw_items.append((t['nick'], round(b_['score'] - w_['score'], 2), f"{f2(w_['score'])}–{f2(b_['score'])}"))
    SWX[t['nick']] = f"{f2(w_['score'])} (Week {w_['week']}) to {f2(b_['score'])} (Week {b_['week']})"
sw_items.sort(key=lambda x: -x[1])
sw_html = hbars(sw_items, f2, lambda n, v, s_: f"{n}|{f2(v)} between best and worst week|{SWX[n]}")
sw_txt = (f"Best week minus worst week. {sw_items[0][0]} has ranged from {SWX[sw_items[0][0]]}, a swing of {f2(sw_items[0][1])}. "
          f"{sw_items[-1][0]} is the steadiest, {f2(sw_items[-1][1])} between best and worst.")

# ------------------------------------------------------------------ positions (stacked)
pmax = max(t['pf'] for t in T.values())
pos_rows = []
for t in sorted(T.values(), key=lambda t: -t['pf']):
    segs = []
    for p in POS:
        v = t['by_pos'][p]
        tip = f"{t['nick']} · {POSN[p]}|{f2(v)}|{100 * v / t['pf']:.1f}% of {f2(t['pf'])}"
        segs.append(f'<span class="ps-seg q-{p}" style="width:calc((100% - 4.6rem) * {v / pmax:.4f})" tabindex="0" data-tip="{e(tip)}"></span>')
    pos_rows.append(f'<div class="ps-row"><div class="ps-name">{e(t["nick"])}</div><div class="ps-track">{"".join(segs)}<span class="ps-val">{f2(t["pf"])}</span></div></div>')
pos_key = ''.join(f'<li><span class="sw q-{p}"></span>{POSN[p]}</li>' for p in POS)
te_lo = min(T.values(), key=lambda t: t['by_pos']['TE']); k_hi = max(T.values(), key=lambda t: t['by_pos']['K'])
pos_txt = (f"{te_lo['nick']}'s tight ends have scored {f2(te_lo['by_pos']['TE'])} in {N} weeks, the fewest in the league, and {te_lo['nick']} is "
           f"{ordn(te_lo['rank'])}. {k_hi['nick']}'s kickers have scored {f2(k_hi['by_pos']['K'])}, the most.")
pos_tbl = ('<table class="nums"><thead><tr><th scope="col">Team</th>' + ''.join(f'<th scope="col">{p}</th>' for p in POS) + '<th scope="col">PF</th></tr></thead><tbody>'
           + ''.join(f'<tr><th scope="row">{e(t["nick"])}</th>' + ''.join(f'<td>{f2(t["by_pos"][p])}</td>' for p in POS) + f'<td>{f2(t["pf"])}</td></tr>'
                     for t in sorted(T.values(), key=lambda t: -t['pf'])) + '</tbody></table>')

# ------------------------------------------------------------------ table position, small multiples
def mini(t):
    X = lambda w: 26 + (w - 1) * (124 / max(1, N - 1))
    Y = lambda r: 12 + (r - 1) * (76 / 9)
    ghosts = ''.join(f'<polyline class="bm-ghost" points="{" ".join(f"{X(x["week"]):.1f},{Y(x["rank"]):.1f}" for x in o["weeks"])}"/>'
                     for o in T.values() if o['nick'] != t['nick'])
    pts = ' '.join(f"{X(x['week']):.1f},{Y(x['rank']):.1f}" for x in t['weeks'])
    dots = ''.join(f'<circle class="bm-dot" cx="{X(x["week"]):.1f}" cy="{Y(x["rank"]):.1f}" r="3.5"/>' for x in t['weeks'])
    first, last = t['weeks'][0]['rank'], t['weeks'][-1]['rank']
    tip = f"{t['nick']}|{ordn(last)} after Week {N}|by week: {', '.join(ordn(x['rank']) for x in t['weeks'])}"
    return (f'<figure class="bm" tabindex="0" data-tip="{e(tip)}"><figcaption><b>{e(t["nick"])}</b><span>{ordn(first)} → {ordn(last)}</span></figcaption>'
            f'<svg viewBox="0 0 160 100" role="img" aria-label="{e(t["nick"])}: {", ".join(ordn(x["rank"]) for x in t["weeks"])} after weeks 1 to {N}">'
            f'<line class="bm-axis" x1="22" y1="12" x2="154" y2="12"/><line class="bm-axis" x1="22" y1="88" x2="154" y2="88"/>'
            f'{ghosts}<polyline class="bm-line" points="{pts}"/>{dots}'
            f'<text class="bm-lab" x="16" y="15" text-anchor="end">1</text><text class="bm-lab" x="16" y="91" text-anchor="end">10</text></svg></figure>')
bump_html = ''.join(mini(t) for t in by_rank)
def _move(t): return t['weeks'][0]['rank'] - t['weeks'][-1]['rank']
def _move_txt(group, verb, tail=''):
    # one team: "X has climbed from 10th to 4th"; a tie names every team and its own span
    if len(group) == 1:
        t = group[0]
        return f"{t['nick']} has {verb} from {ordn(t['weeks'][0]['rank'])} to {ordn(t['weeks'][-1]['rank'])}{tail}"
    parts = [f"{t['nick']} ({ordn(t['weeks'][0]['rank'])} to {ordn(t['weeks'][-1]['rank'])})" for t in group]
    return f"{', '.join(parts[:-1])} and {parts[-1]} have each {verb} {abs(_move(group[0]))} places"
_top, _bot = max(_move(t) for t in T.values()), min(_move(t) for t in T.values())
climbers = sorted((t for t in T.values() if _move(t) == _top), key=lambda t: t['nick'])
fallers = sorted((t for t in T.values() if _move(t) == _bot), key=lambda t: t['nick'])
bump_txt = ("Position after each week, top of the box is 1st. "
            + _move_txt(climbers, 'climbed', ", without signing a single player" if len(climbers) == 1 and climbers[0]['adds'] == 0 else '')
            + ". " + _move_txt(fallers, 'fallen') + ".")

# ------------------------------------------------------------------ the numbers (table view for everything)
num_rows = ''.join(
    f'<tr><th scope="row">{e(t["nick"])}<span class="hm-rec">{e(t["team"])}</span></th><td>{rec(t)}</td><td>{f2(t["pf"])}</td><td>{f2(t["pa"])}</td>'
    f'<td>{t["allplay_w"]}-{t["allplay_l"]}</td><td>{t["luck"]:+.2f}</td><td>{f2(t["left"])}</td><td>{t["perfect"]}</td><td>{t["adds"]}</td><td>{t["trades"]}</td>'
    f'<td>{" ".join(str(x["rank"]) for x in t["weeks"])}</td><td>{t["streak"]}</td></tr>' for t in by_rank)
nums_html = ('<div class="scroll"><table class="nums"><thead><tr><th scope="col">Team</th><th scope="col">Rec</th><th scope="col">PF</th><th scope="col">PA</th>'
             '<th scope="col">All-play</th><th scope="col">Luck</th><th scope="col">Left on bench</th><th scope="col">Perfect</th><th scope="col">Signed</th>'
             f'<th scope="col">Trades</th><th scope="col">Position by week</th><th scope="col">Streak</th></tr></thead><tbody>{num_rows}</tbody></table></div>')

def card(cid, title, sub, body, note='', wide=False, details=''):
    return (f'<article class="dcard{" wide" if wide else ""}" id="{cid}"><h3 class="dc-title">{e(title)}</h3><p class="dc-sub">{e(sub)}</p>{body}'
            + (f'<p class="dc-note">{e(note)}</p>' if note else '') + (f'<details class="dc-tbl"><summary>Show the numbers</summary>{details}</details>' if details else '') + '</article>')

dash = f'''<!-- dashboard:start -->
<section class="dash" id="season" aria-labelledby="season-h" style="scroll-margin-top:16px">
<h2 class="sec-head" id="season-h"><svg class="ball-marker" aria-hidden="true"><use href="#ball"></use></svg>THE SEASON SO FAR</h2>
<p class="dash-lede">After Week {N}. Everything here is computed from the weekly matchups, the rosters and the transaction log, not read off Sleeper's running totals. Hover, tap or tab onto any bar or square for its numbers.</p>
<div class="kpis">{kpi_html}</div>
<div class="dash-grid">
{card('d-heat', 'Every score, every week', 'Darker green means more points. Underlined means they won.', heat_html, wide=True)}
{card('d-luck', 'The luck table', 'Actual wins minus expected wins. Expected wins is your record if you had played every team every week, divided by nine.', '<div class="lk-key"><span><i class="sw lk-pos"></i>More wins than the scores deserve</span><span><i class="sw lk-neg"></i>Fewer</span></div>' + ''.join(luck_rows), luck_txt)}
{card('d-bench', 'Left on the bench', f'Points left on the bench across {N} weeks: the best legal lineup minus what was actually started.', bench_html, bench_txt)}
{card('d-pos', 'Where the points come from', f'Season points scored by starters at each position. Bar length is points for.', f'<ul class="ps-key">{pos_key}</ul>' + ''.join(pos_rows), pos_txt, wide=True, details=pos_tbl)}
{card('d-bump', 'The table, week by week', bump_txt, f'<div class="bm-grid">{bump_html}</div>', wide=True)}
{card('d-swing', 'Boom or bust', sw_txt, sw_html)}
{card('d-wire', 'The waiver wire', wv_txt, wv_html)}
{card('d-nums', 'The numbers', 'Every figure on this dashboard, in one table.', nums_html, wide=True)}
</div>
</section>
<div class="dtip" id="dtip" role="tooltip" hidden><strong></strong><span class="a"></span><span class="b"></span></div>
<script>
(() => {{
  const tip = document.getElementById('dtip'), [v, a, b] = tip.children;
  const show = (el, x, y) => {{
    const [t1, t2, t3] = el.dataset.tip.split('|');
    v.textContent = t2 || ''; a.textContent = t1 || ''; b.textContent = t3 || '';
    tip.hidden = false;
    const r = tip.getBoundingClientRect(), W = document.documentElement.clientWidth;
    tip.style.left = Math.max(8, Math.min(W - r.width - 8, x - r.width / 2)) + 'px';
    tip.style.top = Math.max(8, y - r.height - 14) + window.scrollY + 'px';
  }};
  const hide = () => {{ tip.hidden = true; }};
  document.querySelectorAll('[data-tip]').forEach(el => {{
    el.addEventListener('pointermove', ev => show(el, ev.clientX, ev.clientY));
    el.addEventListener('pointerdown', ev => show(el, ev.clientX, ev.clientY));
    el.addEventListener('pointerleave', hide);
    el.addEventListener('focus', () => {{ const r = el.getBoundingClientRect(); show(el, r.left + r.width / 2, r.top); }});
    el.addEventListener('blur', hide);
  }});
  window.addEventListener('scroll', hide, {{ passive: true }});
}})();
</script>
<!-- dashboard:end -->'''

css = '''
/* dashboard:css:start */
:root{--bar:#008300;--lk-pos:#2a78d6;--lk-neg:#e34948;--axis:#C3C9C4;--q-QB:#2a78d6;--q-RB:#eb6834;--q-WR:#1baf7a;--q-TE:#eda100;--q-K:#e87ba4;--q-DEF:#008300}
@media (prefers-color-scheme: dark){ :root:not([data-theme="light"]){--lk-pos:#3987e5;--lk-neg:#e66767;--axis:#3A4A40;--q-QB:#3987e5;--q-RB:#d95926;--q-WR:#199e70;--q-TE:#c98500;--q-K:#d55181;--q-DEF:#008300} }
:root[data-theme="dark"]{--lk-pos:#3987e5;--lk-neg:#e66767;--axis:#3A4A40;--q-QB:#3987e5;--q-RB:#d95926;--q-WR:#199e70;--q-TE:#c98500;--q-K:#d55181;--q-DEF:#008300}
.hero-links{display:flex;flex-wrap:wrap;gap:8px;margin-top:1.1rem}
.hero-link{display:inline-flex;align-items:center;min-height:40px;padding:0 14px;border:2px solid currentColor;border-radius:3px;color:inherit;text-decoration:none;font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:15px;letter-spacing:.02em}
.hero-link:hover{background:var(--bg);color:var(--ink);border-color:var(--bg)}
.hero-link:focus-visible{outline:3px solid var(--flag);outline-offset:2px}
.dash{padding-block:2rem 1rem}
.dash-lede{font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:15px;color:var(--ink-2);margin:-.25rem 0 1rem;max-width:70ch}
.kpis{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin-bottom:12px}
@media (min-width:820px){ .kpis{grid-template-columns:repeat(6,minmax(0,1fr))} }
.kpi{background:var(--surface);border:2px solid var(--line);border-radius:4px;padding:12px}
.kpi-num{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:clamp(28px,8vw,38px);line-height:1;color:var(--turf)}
.kpi-label{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:13px;letter-spacing:.02em;color:var(--ink);margin-top:6px;text-transform:uppercase}
.kpi-sub{font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12.5px;color:var(--ink-2);margin-top:2px;line-height:1.35}
.dash-grid{display:grid;gap:12px}
@media (min-width:900px){ .dash-grid{grid-template-columns:repeat(2,minmax(0,1fr));align-items:start} .dcard.wide{grid-column:1/-1} }
.dcard{background:var(--surface);border:2px solid var(--line);border-radius:4px;padding:16px;min-width:0}
.dc-title{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:clamp(21px,5.5vw,26px);letter-spacing:.02em;color:var(--ink);margin:0}
.dc-sub{font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:13.5px;color:var(--ink-2);margin:.2rem 0 .9rem;line-height:1.45}
.dc-note{font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:14px;color:var(--ink);margin:.9rem 0 0;line-height:1.5;padding-top:.75rem;border-top:1px solid var(--line)}
.dc-tbl{margin-top:.75rem;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:13px}
.dc-tbl summary{cursor:pointer;color:var(--turf);font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:14px;letter-spacing:.02em;min-height:32px;display:flex;align-items:center}
.dc-tbl summary:focus-visible{outline:3px solid var(--flag);outline-offset:2px}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.scroll{overflow-x:auto}
/* heat table */
.heat{width:100%;border-collapse:separate;border-spacing:2px;font-variant-numeric:tabular-nums}
.heat th{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:13px;font-weight:400;letter-spacing:.02em;color:var(--ink-2);text-align:center;padding:2px 0}
.heat tbody th{text-align:left;color:var(--ink);font-size:15px;padding-right:6px;white-space:nowrap}
.hm-rec{display:block;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:11px;color:var(--ink-2);letter-spacing:0;text-transform:none;max-width:9.5rem;overflow:hidden;text-overflow:ellipsis}
.hc{background:color-mix(in srgb,var(--bar) var(--p),var(--surface));color:var(--ink);text-align:center;font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:15px;padding:9px 2px 7px;border-radius:3px;border-bottom:3px solid transparent;cursor:default}
.hc.hi{color:#fff}
.hc.won{border-bottom-color:var(--flag)}
.hc:hover,.hc:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}
.hm-pf{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:15px;text-align:right;color:var(--ink);padding-left:6px}
@media (max-width:440px){ .hm-pf{display:none} .heat tbody th{font-size:13px} .hc{font-size:13.5px;padding:8px 1px 6px} }
.heat-key{display:flex;align-items:center;flex-wrap:wrap;gap:8px;margin-top:.6rem;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12px;color:var(--ink-2)}
.heat-ramp{display:inline-block;width:120px;height:10px;border-radius:2px;background:linear-gradient(90deg,color-mix(in srgb,var(--bar) 12%,var(--surface)),var(--bar))}
.heat-won{display:inline-flex;align-items:center;gap:6px;margin-left:10px}
.heat-u{display:inline-block;width:18px;height:3px;background:var(--flag)}
/* luck */
.lk-key{display:flex;flex-wrap:wrap;gap:6px 16px;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12.5px;color:var(--ink-2);margin:-.3rem 0 .7rem}
.lk-key span{display:inline-flex;align-items:center;gap:6px}
.sw{display:inline-block;width:12px;height:12px;border-radius:3px}
.sw.lk-pos{background:var(--lk-pos)}.sw.lk-neg{background:var(--lk-neg)}
.lk-row{display:grid;grid-template-columns:minmax(0,8.2rem) minmax(0,1fr) 3.2rem;align-items:center;column-gap:8px;min-height:38px}
.lk-name,.hb-name,.ps-name{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:16px;letter-spacing:.02em;color:var(--ink);line-height:1.1}
.lk-name span,.hb-name span{display:block;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:11px;letter-spacing:0;color:var(--ink-2)}
.lk-track{position:relative;height:24px}
.lk-mid{position:absolute;left:50%;top:-6px;bottom:-6px;width:1px;background:var(--axis)}
.lk-bar{position:absolute;top:4px;height:16px;cursor:default}
.lk-bar.pos{left:calc(50% + 1px);background:var(--lk-pos);border-radius:0 4px 4px 0}
.lk-bar.neg{right:50%;background:var(--lk-neg);border-radius:4px 0 0 4px}
.lk-val{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:17px;color:var(--ink);text-align:right;font-variant-numeric:tabular-nums}
/* single-series bars */
.hb-row{display:grid;grid-template-columns:minmax(0,6.6rem) minmax(0,1fr);align-items:center;column-gap:8px;min-height:36px}
.hb-track{display:flex;align-items:center;gap:6px;min-width:0}
.hb-bar{display:block;height:16px;background:var(--bar);border-radius:0 4px 4px 0;flex:none;min-width:2px;cursor:default}
.hb-bar.zero{min-width:0;width:0!important;height:16px;margin-right:-6px}
.hb-val,.ps-val{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:17px;color:var(--ink);white-space:nowrap;font-variant-numeric:tabular-nums}
.hb-bar:hover,.hb-bar:focus-visible,.lk-bar:hover,.lk-bar:focus-visible,.ps-seg:hover,.ps-seg:focus-visible{filter:brightness(1.15);outline:2px solid var(--ink);outline-offset:1px}
/* positions */
.ps-key{display:flex;flex-wrap:wrap;gap:6px 14px;list-style:none;margin:-.3rem 0 .8rem;padding:0;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12.5px;color:var(--ink-2)}
.ps-key li{display:inline-flex;align-items:center;gap:6px}
.q-QB{background:var(--q-QB)}.q-RB{background:var(--q-RB)}.q-WR{background:var(--q-WR)}.q-TE{background:var(--q-TE)}.q-K{background:var(--q-K)}.q-DEF{background:var(--q-DEF)}
.ps-row{display:grid;grid-template-columns:minmax(0,4.4rem) minmax(0,1fr);align-items:center;column-gap:8px;min-height:34px}
.ps-track{display:flex;align-items:center;min-width:0}
.ps-seg{display:block;height:18px;margin-right:2px;flex:none;cursor:default}
.ps-seg:last-of-type{border-radius:0 4px 4px 0}
.ps-val{margin-left:6px}
/* table position, small multiples */
.bm-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
@media (min-width:560px){ .bm-grid{grid-template-columns:repeat(3,minmax(0,1fr))} }
@media (min-width:900px){ .bm-grid{grid-template-columns:repeat(5,minmax(0,1fr))} }
.bm{margin:0;padding:8px 8px 4px;border:1px solid var(--line);border-radius:4px;background:var(--bg)}
.bm:focus-visible{outline:3px solid var(--flag);outline-offset:2px}
.bm figcaption{display:flex;justify-content:space-between;align-items:baseline;gap:6px;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12px;color:var(--ink-2)}
.bm figcaption b{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-weight:400;font-size:16px;color:var(--ink);letter-spacing:.02em}
.bm svg{display:block;width:100%;height:auto;overflow:visible}
.bm-axis{stroke:var(--line);stroke-width:1}
.bm-ghost{fill:none;stroke:var(--axis);stroke-width:1.2;stroke-linejoin:round;opacity:.7}
.bm-line{fill:none;stroke:var(--bar);stroke-width:2.5;stroke-linejoin:round;stroke-linecap:round}
.bm-dot{fill:var(--bar);stroke:var(--bg);stroke-width:2}
.bm-lab{font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:9px;fill:var(--ink-2)}
/* the numbers */
.nums{width:100%;border-collapse:collapse;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:13px;font-variant-numeric:tabular-nums;white-space:nowrap}
.nums th,.nums td{padding:7px 10px;border-bottom:1px solid var(--line);text-align:right}
.nums th:first-child{text-align:left}
.nums thead th{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-weight:400;font-size:13px;letter-spacing:.02em;color:var(--ink-2);border-bottom:2px solid var(--turf)}
.nums tbody th{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-weight:400;font-size:15px;color:var(--ink)}
/* tooltip */
.dtip{position:absolute;z-index:50;pointer-events:none;background:var(--ink);color:var(--bg);border-radius:4px;padding:8px 10px;max-width:260px;font-family:Chivo,'Helvetica Neue',Arial,sans-serif;font-size:12.5px;line-height:1.35;box-shadow:0 4px 14px rgba(0,0,0,.18)}
.dtip strong{display:block;font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-weight:400;font-size:20px;letter-spacing:.02em}
.dtip span{display:block}.dtip .a{font-weight:600}.dtip .b{opacity:.8}
/* dashboard:css:end */
'''

p = os.path.join(SITE, 'index.html')
t = open(p, encoding='utf-8').read()
t = re.sub(r'\n/\* dashboard:css:start \*/.*?/\* dashboard:css:end \*/\n', '', t, flags=re.S)
t = t.replace('</style>', css + '</style>', 1)
if '<!-- dashboard:start -->' in t:
    t = re.sub(r'<!-- dashboard:start -->.*?<!-- dashboard:end -->', lambda m: dash, t, flags=re.S)
else:
    anchor = '<section class="weeks" aria-label="All weeks">'
    assert t.count(anchor) == 1
    t = t.replace(anchor, dash + '\n' + anchor)
links = (f'<nav class="hero-links" aria-label="Jump to"><a class="hero-link" href="week-{N}/">READ WEEK {N} →</a>'
         f'<a class="hero-link" href="#season">THE SEASON SO FAR ↓</a></nav>')
t = re.sub(r'\n?<nav class="hero-links".*?</nav>', '', t, flags=re.S)
anchor = '<p class="hero-intro paragraph">'
i = t.index(anchor); j = t.index('</p>', i) + 4
t = t[:j] + '\n' + links + t[j:]
open(p, 'w', encoding='utf-8').write(t)
print('dashboard written;', len(dash), 'bytes;', luck_txt, '|', bench_txt, '|', pos_txt, '|', bump_txt, '|', wv_txt)
