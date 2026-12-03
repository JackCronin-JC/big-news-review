"""Assemble week-12/index.html. Usage: python3 build_w12.py <site_dir> [zone_desc]

Head, CSS and decorations come from the published Week 9 page (data/w9_pristine.html, saved before
Week 9 gained the Week 12 chip); the body is body12.html with the data-driven blocks (results, table,
bench chart, thirty-point list, weekly bars, the trade ledger and trackers, Road to Glory, the lost
episodes) generated from the raw Sleeper data, facts10-12.json, season12.json, odds12.json, exact12.json.
"""
import html, re, sys
from common import *

site = sys.argv[1]
zone_desc = sys.argv[2] if len(sys.argv) > 2 else ''
w9 = open(os.path.join(D, 'w9_pristine.html'), encoding='utf-8').read()
body = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'body12.html'), encoding='utf-8').read()
F = load('facts12.json')
F10, F11 = load('facts10.json'), load('facts11.json')
SEASON = load('season12.json')
ODDS = load('odds12.json')
EXACT = load('exact12.json')
W = WEEK
f2 = lambda x: f"{x:.2f}"
esc = html.escape
RID = {v: k for k, v in NICK.items()}
M = {w: {t['roster_id']: t for t in matchups(w)} for w in range(1, W + 1)}

def pid_of(name):
    c = [k for k, p in PLAYERS.items() if p.get('full_name') == name and p.get('position') in ('QB', 'RB', 'WR', 'TE', 'K')]
    assert len(c) == 1, (name, c)
    return c[0]

# ---- head ----
head = w9.split('<body id="top">')[0]
sprite = re.search(r'<body id="top">\n(<svg style="display:none".*?</svg>)\n', w9, re.S).group(1)
desc = ("Dont tell your motha, Week 12: Jahmyr Gibbs scores 53.20 for Tom, Gorvel loses every trade and wins every game, "
        "209.92 left on benches, Weeks 10 and 11 recovered, Trade Talk, and Road to Glory with two weeks to go.")
head = head.replace('<title>Big News Review — Week 9</title>', '<title>Big News Review — Week 12</title>')
head = head.replace('content="Big News Review — Week 9"', 'content="Big News Review — Week 12"')
head = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc, quote=True) + m.group(2), head)
head = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc, quote=True) + m.group(2), head)
assert 'Week 9' not in head, 'week 9 text left in head'
extra_css = """
.bc-weeks.twelve .bc-wv{font-size:8.5px;letter-spacing:-.02em}
.bc-weeks.twelve .bc-wl{font-size:8.5px;white-space:nowrap}
.bc-weeks.twelve .bc-wbar{width:12px}
@media (min-width:700px){ .bc-weeks.twelve .bc-wv{font-size:10px} .bc-weeks.twelve .bc-wl{font-size:9.5px} .bc-weeks.twelve .bc-wbar{width:16px} }
.gl.in .gl-bar{background:var(--turf)}
.gl.out .gl-val{color:var(--ink-2)}
.gl-tag{display:inline-block;margin-left:8px;padding:1px 6px;border-radius:3px;font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-size:13px;letter-spacing:.04em;vertical-align:2px;background:var(--line);color:var(--ink)}
.ledger-deal{font-size:13px;line-height:1.35}
.ledger-deal b{font-family:Staatliches,'Arial Narrow',Impact,sans-serif;font-weight:400;font-size:15px;letter-spacing:.02em}
"""
head = head.replace('</style>', extra_css + '</style>')

hatch = re.search(r'<div class="endzone-hatch" aria-hidden="true">\n(.*?)\n</div>', w9, re.S).group(1)
hashr = re.search(r'<div class="hashrule">\n(.*?)\n</div>', w9, re.S).group(1)

# ---- thirty-point starters ----
thirty = SEASON[str(W)]['thirty']
thirty_html = '\n'.join(f'<li class="bench-item"><span>{esc(n)} — {nick}</span><span>{f2(p)}</span></li>' for p, n, nick in thirty)

# ---- weekly bars ----
def bars(vals, now, px_per_pt):
    out = []
    for w, v in vals.items():
        cls = ' class="now"' if w == now else ''
        out.append(f'<li{cls}><span class="bc-wplot"><span class="bc-wv">{f2(v)}</span><span class="bc-wbar" style="height:{round(v * px_per_pt)}px"></span></span><span class="bc-wl">WK {w}</span></li>')
    return ''.join(out)
avgs = {w: round(sum(t['points'] for t in M[w].values()) / 10, 2) for w in range(1, W + 1)}
avg_html = bars(avgs, W, 64 / max(avgs.values()))
left = {w: SEASON[str(w)]['left_total'] for w in range(1, W + 1)}
left_html = bars(left, W, 64 / max(left.values()))

# ---- results ----
def results_html(Fx):
    res = []
    for r in Fx['results']:
        res.append(f'<div class="fix">\n<div class="fix-row win"><div class="fix-home"><span class="fix-win">{esc(team_name(r["win"]))}</span><span class="fix-score">{f2(r["ws"])} <span class="final-chip">FINAL</span></span></div><div class="fix-away"><span class="fix-loss">{esc(team_name(r["lose"]))}</span><span class="fix-score">{f2(r["ls"])} <span class="final-chip">FINAL</span></span></div></div>\n</div>')
    return '\n'.join(res)
res_html = results_html(F)
def lost_list(Fx):
    return '\n'.join(f'<li class="bench-item"><span>{NICK[r["win"]]} beat {NICK[r["lose"]]}, {f2(r["ls"])}</span><span>{f2(r["ws"])}</span></li>' for r in Fx['results'])
lost10, lost11 = lost_list(F10), lost_list(F11)

# ---- table ----
rows = []
for x in sorted(F['table'].values(), key=lambda v: v['pos']):
    mv = x['prev'] - x['pos']
    mvh = f'<td class="tbl-num tbl-move up">+{mv}</td>' if mv > 0 else (f'<td class="tbl-num tbl-move down">−{-mv}</td>' if mv < 0 else '<td class="tbl-num tbl-move">–</td>')
    rows.append(f'<tr><td class="tbl-num">{x["pos"]}</td><td>{esc(x["team"])}<div class="tbl-owner">{esc(x["owner"])}</div></td><td>{x["w"]}-{x["l"]}</td><td class="tbl-num">{f2(x["pf"])}</td>{mvh}</tr>')
table_html = '\n'.join(rows)

# ---- bench chart ----
SCALE = 205.0
def row(cls, lab, v, scale=SCALE):
    return f'<div class="sb-row {cls}"><span class="sb-lab">{lab}</span><span class="sb-track"><span class="sb-bar" style="width:calc((100% - 56px) * {max(v, 0) / scale:.4f})"></span><span class="sb-val">{f2(v)}</span></span></div>'
opp = {}
for r in F['results']:
    opp[r['win']], opp[r['lose']] = (r['lose'], True), (r['win'], False)
cards = []
B = {int(k): v for k, v in F['bench'].items()}
for rid, t in sorted(B.items(), key=lambda kv: (-kv[1]['left'], -kv[1]['scored'])):
    assert abs(t['best'] - SEASON[str(W)]['teams'][str(rid)]['best']) < 0.005
    o, won = opp[rid]
    flip = (not won) and t['best'] > M[W][o]['points']
    wl = '<span class="sb-res w" aria-label="Won">W</span>' if won else '<span class="sb-res l" aria-label="Lost">L</span>'
    lefttxt = f'left {f2(t["left"])} on the bench' if t['left'] > 0.004 else 'played the best lineup available'
    flag = f'<p class="sb-flag">Best lineup would have beaten {NICK[o]} ({f2(M[W][o]["points"])})</p>' if flip else ''
    cards.append(f'<article class="sb{" flip" if flip else ""}" data-nick="{NICK[rid]}"><div class="sb-head">{wl}<span class="sb-name">{NICK[rid]}<span class="sb-team">{esc(team_name(rid))}</span></span><span class="sb-left">{lefttxt}</span></div>'
                 + row('scored', 'Scored', t['scored']) + row('bench', 'Bench', t['bench']) + row('best', 'Best', t['best']) + flag + '</article>')
assert left[W] == max(left.values()) and left[11] == min(left.values())
cards.append(f'<aside class="bc-total"><p class="stat-label">LEFT ON BENCHES, LEAGUE-WIDE</p><p class="bc-total-num">{f2(left[W])}</p>'
             f'<ul class="bc-weeks five twelve" aria-label="Points left on benches by week">{left_html}</ul>'
             f'<p class="bc-total-txt">Up from {f2(left[11])} in Week 11, the least of the season, to {f2(left[W])}, the most. Week 4\'s {f2(left[4])} had held the record for eight weeks.</p></aside>')
bench_html = '\n'.join(cards)

# ---- trades ----
def pts(name, who, w):
    rid, pid = RID[who], pid_of(name)
    t = M[w][rid]
    return round(t['players_points'][pid], 2) if pid in t['players'] else None
def side(players, w):
    return round(sum(pts(n, who, w) or 0.0 for n, who in players), 2)
def lead(a, b, x, y):
    d = round(a - b, 2)
    return f'{x} +{f2(d)}' if d > 0 else (f'{y} +{f2(-d)}' if d < 0 else 'level')

TRADES = [  # (label, first week, side A (name, who), side B)
    ('GD1', 5, [('Ladd McConkey', 'Dara'), ('Tyler Warren', 'Dara')], [('Terry McLaurin', 'Gorvel'), ('Josh Downs', 'Gorvel')]),
    ('JJ', 5, [("Ja'Marr Chase", 'Jack'), ('Sam LaPorta', 'Jack'), ("D'Andre Swift", 'Jack')], [('James Cook III', 'Jake'), ('Zay Flowers', 'Jake')]),
    ('GD2', 7, [('George Pickens', 'Dara')], [('Mike Evans', 'Gorvel')]),
    ('GT', 10, [('Trevor Lawrence', 'Tom')], [('Zach Charbonnet', 'Gorvel')]),
]
TT = {}
for lab, w0, A, B_ in TRADES:
    wks = range(w0, W + 1)
    TT[lab] = dict(a=round(sum(side(A, w) for w in wks), 2), b=round(sum(side(B_, w) for w in wks), 2),
                   aw={w: side(A, w) for w in wks}, bw={w: side(B_, w) for w in wks})
SHORT = {'James Cook III': 'James Cook'}
def names(pl):
    return ', '.join(SHORT.get(n, n) for n, _ in pl)
ledger = []
for lab, w0, A, B_ in TRADES:
    a, b = TT[lab]['a'], TT[lab]['b']
    wa, wb = A[0][1], B_[0][1]
    win = f'{wa} +{f2(a - b)}' if a > b else f'{wb} +{f2(b - a)}'
    ledger.append(f'<tr class="tt-side"><td>WEEK {w0} · {wa.upper()} ⇄ {wb.upper()}</td><td class="tbl-num">{win}</td></tr>')
    ledger.append(f'<tr><td>{wa} got {esc(names(A))}</td><td class="tbl-num">{f2(a)}</td></tr>')
    ledger.append(f'<tr><td>{wb} got {esc(names(B_))}</td><td class="tbl-num">{f2(b)}</td></tr>')
gorvel_net = round(sum((TT[l]['b'] - TT[l]['a']) for l in ('GD1', 'GD2', 'GT')), 2)
assert all(TT[l]['a'] > TT[l]['b'] for l in ('GD1', 'GD2', 'GT')) and abs(gorvel_net + 126.24) < 0.005, gorvel_net
ledger.append(f'<tr class="tt-side"><td>GORVEL, ALL THREE TRADES</td><td class="tbl-num">Gorvel −{f2(-gorvel_net)}</td></tr>')
ledger_html = '\n'.join(ledger)

# Jack and Jake: Weeks 5-9 together, then each week since this page last looked
TSCALE = 360.0
JJ = TT['JJ']
groups = []
a59, b59 = round(sum(JJ['aw'][w] for w in range(5, 10)), 2), round(sum(JJ['bw'][w] for w in range(5, 10)), 2)
groups.append(f'<div class="tt-week"><p class="tt-wk">WEEKS 5–9<span>{lead(a59, b59, "Jack", "Jake")} · as of the Week 9 page</span></p>'
              + row('scored', 'JACK', a59, TSCALE) + row('best', 'JAKE', b59, TSCALE) + '</div>')
NOTE = {10: 'Chase 37.10', 11: 'Chase 8.10', 12: 'Chase 2.50, Swift 29.20'}
for w in (10, 11, 12):
    a, b = JJ['aw'][w], JJ['bw'][w]
    groups.append(f'<div class="tt-week"><p class="tt-wk">WEEK {w}<span>{lead(a, b, "Jack", "Jake")} · {NOTE[w]}</span></p>'
                  + row('scored', 'JACK', a, TSCALE) + row('best', 'JAKE', b, TSCALE) + '</div>')
groups.append(f'<div class="tt-week total"><p class="tt-wk">SINCE THE DEAL<span>{lead(JJ["a"], JJ["b"], "Jack", "Jake")}</span></p>'
              + row('scored', 'JACK', JJ['a'], TSCALE) + row('best', 'JAKE', JJ['b'], TSCALE) + '</div>')
tracker_html = '\n'.join(groups)
TW = list(range(5, W + 1))
POS = {"Ja'Marr Chase": 'WR', 'Sam LaPorta': 'TE', "D'Andre Swift": 'RB', 'James Cook III': 'RB', 'Zay Flowers': 'WR'}
trows = []
for who, pl in (('Jack', TRADES[1][2]), ('Jake', TRADES[1][3])):
    for n, _ in pl:
        cells = ''.join(f'<td class="tbl-num">{f2(pts(n, who, w))}</td>' for w in TW)
        trows.append(f'<tr><td>{esc(SHORT.get(n, n))} <span class="tbl-owner" style="display:inline">{POS[n]}</span></td>{cells}<td class="tbl-num">{f2(round(sum(pts(n, who, w) for w in TW), 2))}</td></tr>')
    sw = JJ['aw'] if who == 'Jack' else JJ['bw']
    trows.append(f'<tr class="tt-side"><td>{who.upper()}\'S {"THREE" if who == "Jack" else "TWO"}</td>'
                 + ''.join(f'<td class="tbl-num">{f2(sw[w])}</td>' for w in TW) + f'<td class="tbl-num">{f2(JJ["a"] if who == "Jack" else JJ["b"])}</td></tr>')
tracker_table = '\n'.join(trows)

# Pickens and Evans
T2SCALE = 110.0
G2 = TT['GD2']
g2 = []
p79, e79 = round(sum(G2['aw'][w] for w in (7, 8, 9)), 2), round(sum(G2['bw'][w] for w in (7, 8, 9)), 2)
g2.append(f'<div class="tt-week"><p class="tt-wk">WEEKS 7–9<span>{lead(p79, e79, "Dara", "Gorvel")} · as of the Week 9 page</span></p>'
          + row('scored', 'PICKENS', p79, T2SCALE) + row('best', 'EVANS', e79, T2SCALE) + '</div>')
NOTE2 = {10: 'Pickens 44.50, Evans 0.00', 11: 'Evans scores for Gorvel at last', 12: 'both started'}
for w in (10, 11, 12):
    a, b = G2['aw'][w], G2['bw'][w]
    g2.append(f'<div class="tt-week"><p class="tt-wk">WEEK {w}<span>{lead(a, b, "Dara", "Gorvel")} · {NOTE2[w]}</span></p>'
              + row('scored', 'PICKENS', a, T2SCALE) + row('best', 'EVANS', b, T2SCALE) + '</div>')
g2.append(f'<div class="tt-week total"><p class="tt-wk">SINCE THE DEAL<span>{lead(G2["a"], G2["b"], "Dara", "Gorvel")}</span></p>'
          + row('scored', 'PICKENS', G2['a'], T2SCALE) + row('best', 'EVANS', G2['b'], T2SCALE) + '</div>')
tracker2_html = '\n'.join(g2)

# Tom's quarterbacks since the Lawrence trade
qb_rows, qb_cost = [], 0.0
for w in (10, 11, 12):
    t = M[w][RID['Tom']]
    qbs = {pname(p): t['players_points'][p] for p in t['players'] if ppos(p) == 'QB'}
    assert set(qbs) == {'Trevor Lawrence', 'Bryce Young'}, qbs
    s_ = pname(t['starters'][0]); b_ = [n for n in qbs if n != s_][0]
    d = round(qbs[b_] - qbs[s_], 2)
    assert d > 0
    qb_cost += d
    qb_rows.append(f'<tr><td>WEEK {w}</td><td>{esc(s_)} {f2(qbs[s_])}</td><td>{esc(b_)} {f2(qbs[b_])}</td><td class="tbl-num">{f2(d)}</td></tr>')
qb_rows.append(f'<tr class="tt-side"><td>TOTAL</td><td></td><td></td><td class="tbl-num">{f2(qb_cost)}</td></tr>')
qb_table = '\n'.join(qb_rows)

# ---- Road to Glory ----
N = ODDS['meta']['n']
OT = {int(k): v for k, v in ODDS['teams'].items()}
EX = EXACT['playoff']
def pct_n(n, d=N):
    p = 100 * n / d
    if p >= 99.95: return '>99.9%'
    if n == 0: return '0%'
    if p < 0.05: return '<0.1%'
    return f'{p:.1f}%'
def w13(nick, res):
    """Playoff chance given a Week 13 win (W) or loss (L): IN only when the exact check guarantees it."""
    made, _, tot = ODDS['cond'][f'13:{nick}:{res}'][nick]
    own = EX[nick]['by_own_wins']
    if res == 'W' and own['1']['guaranteed'] and own['2']['guaranteed']:
        assert made == tot
        return 'in'
    if res == 'L' and not own['0']['possible'] and not own['1']['possible']:
        assert made == 0
        return 'out'
    return pct_n(made, tot)
W9PUB = {'Jack': '>99.9%', 'Gorvel': '>99.9%', 'Hegs': '96.7%', 'Tom': '89.9%', 'Dano': '83.1%', 'Scody': '61.1%', 'Dara': '44.8%', 'Conor': '21.6%', 'Jake': '1.8%', 'Ian': '0.9%'}
nxt = {}
for a_, b_ in ODDS['meta']['schedule'][str(W + 1)]:
    nxt[a_], nxt[b_] = b_, a_
gl = []
for rid, v in sorted(OT.items(), key=lambda kv: (-kv[1]['n_playoff'], -kv[1]['pf'])):
    nick = v['nick']
    ex = EX[nick]
    if ex['clinched']:
        val, tag, cls = 'IN', 'CLINCHED', ' in'
        bye = 'Bye clinched' if EXACT['bye'][nick]['clinched'] else f"Bye: {pct_n(v['n_bye'])}"
        sub = f"{bye} · Top spot: {pct_n(v['n_first'])} · After Week 9: {W9PUB[nick]}"
        p = 100.0
    elif ex['eliminated']:
        val, tag, cls = 'OUT', 'ELIMINATED', ' out'
        sub = f"Finishes last in {v['n_last']:,} of the {N:,} simulations · After Week 9: {W9PUB[nick]}"
        p = 0.0
    else:
        p = 100 * v['n_playoff'] / N
        val, tag, cls = pct_n(v['n_playoff']), '', ''
        sub = (f"Week 13 v {nxt[nick]}: win {w13(nick, 'W')}, lose {w13(nick, 'L')} · "
               f"After Week 9: {W9PUB[nick]}")
    tag_html = f'<span class="gl-tag">{tag}</span>' if tag else ''
    gl.append(f'<article class="gl{cls}" data-nick="{nick}" title="{esc(nick)}: {esc(val)}. {esc(sub)}">'
              f'<div class="gl-head"><span class="gl-name">{nick}<span class="sb-team">{esc(v["team"])}</span>{tag_html}</span><span class="gl-rec">{v["wins"]}-{v["losses"]}</span></div>'
              f'<div class="gl-track"><span class="gl-rail"><span class="gl-bar" style="width:{p:.2f}%"></span></span><span class="gl-val">{val}</span></div>'
              f'<p class="gl-sub">{esc(sub)}</p></article>')
glory = '\n'.join(gl)
assert sum(v['n_playoff'] for v in OT.values()) == 6 * N and sum(v['n_bye'] for v in OT.values()) == 2 * N
o = {v['nick']: v for v in OT.values()}
def bw(nick, k):  # playoff % given k wins in the last two weeks, from the simulation
    made, tot = o[nick]['by_wins_n'][k], o[nick]['by_wins'][k][1]
    return pct_n(made, tot)
def exs(nick, k):
    g = EX[nick]['by_own_wins'][str(k)]
    return 'IN' if g['guaranteed'] else ('maybe' if g['possible'] else 'OUT')
# every plain-language need below is asserted against the exact check
assert [exs('Tom', k) for k in (0, 1, 2)] == ['maybe', 'IN', 'IN']
assert [exs('Dano', k) for k in (0, 1, 2)] == ['maybe', 'IN', 'IN']
assert [exs('Hegs', k) for k in (0, 1, 2)] == ['maybe', 'maybe', 'IN']
for n_ in ('Dara', 'Conor', 'Jake'):
    assert [exs(n_, k) for k in (0, 1, 2)] == ['OUT', 'maybe', 'maybe'], n_
assert [exs('Scody', k) for k in (0, 1, 2)] == ['OUT', 'OUT', 'maybe']
assert EXACT['bye']['Gorvel']['clinched'] and EX['Jack']['clinched'] and EX['Gorvel']['clinched'] and EX['Ian']['eliminated']
jb = EXACT['bye']['Jack']['by_own_wins']
assert jb['1']['guaranteed'] and jb['2']['guaranteed'] and not jb['0']['guaranteed']
assert o['Hegs']['by_wins_n'][1] == o['Hegs']['by_wins'][1][1]  # every one-win Hegs simulation made it
SCH = ODDS['meta']['schedule']
def opp_of(nick, w):
    for a_, b_ in SCH[str(w)]:
        if nick in (a_, b_):
            return b_ if a_ == nick else a_
needs = [
    ('GORVEL', f"Nothing. A bye is clinched. Gorvel finishes top in {o['Gorvel']['first']:.1f}% of the simulations, and Jack in the rest. "
               f"Gorvel's only remaining ambition is to lose a trade, and the deadline has passed."),
    ('JACK', f"Already in. One more win, against Jake or Gorvel, and the bye is Jack's whatever anyone else does. Lose both and Jack still gets the bye in "
             f"{o['Jack']['bye_by_wins_n'][0]:,} of the {o['Jack']['by_wins'][0][1]:,} simulations where that happened."),
    ('TOM', f"Win one, against Hegs or Conor, and Tom is in, mathematically. Lose both and Tom is still in {bw('Tom', 0)} of the time. "
            f"The main threat to Tom is Tom's quarterback decision."),
    ('HEGS', f"Win both, against Tom and Dano, and Hegs is in, mathematically. Win one and Hegs made it in all {o['Hegs']['by_wins'][1][1]:,} simulations where that happened, "
             f"though there is a freak combination that stops it. Lose both: {bw('Hegs', 0)}."),
    ('DANO', f"Win one, against Dara or Hegs, and Dano is in, mathematically, with the second-fewest points in the league. Lose both: {bw('Dano', 0)}."),
    ('DARA', f"Lose both and Dara is out. Win both, against Dano and Ian: {bw('Dara', 2)}. Win one: {bw('Dara', 1)}."),
    ('CONOR', f"Lose both and Conor is out. Win both, against Scody and Tom: {bw('Conor', 2)}. Win one: {bw('Conor', 1)}."),
    ('JAKE', f"Lose both and Jake is out. Win both, against Jack and Scody: {bw('Jake', 2)}. Win one: {bw('Jake', 1)}. From 1.8%, that's a comeback whatever happens."),
    ('SCODY', f"Win both, against Conor and Jake, and Scody gets to {bw('Scody', 2)}. Anything less and Scody is out. "
              f"Scody was on {W9PUB['Scody']} after Week 9 and has lost three since."),
    ('IAN', f"Out. Ian finishes last in {o['Ian']['n_last']:,} of the {N:,} simulations. In the other {N - o['Ian']['n_last']:,}, Scody does."),
]
assert opp_of('Tom', 13) == 'Hegs' and opp_of('Tom', 14) == 'Conor' and opp_of('Hegs', 14) == 'Dano' and opp_of('Dara', 13) == 'Dano' and opp_of('Dara', 14) == 'Ian'
assert opp_of('Conor', 13) == 'Scody' and opp_of('Jake', 13) == 'Jack' and opp_of('Jake', 14) == 'Scody' and opp_of('Jack', 14) == 'Gorvel'
assert o['Ian']['n_last'] + o['Scody']['n_last'] == N
needs_html = '\n'.join(f'<div class="side-note"><p class="side-head">{h}</p><p class="side-txt">{esc(t)}</p></div>' for h, t in needs)
swing = {v['nick']: v['if_win'] - v['if_loss'] for v in OT.values()}
assert max(swing, key=swing.get) == 'Dara'
notes = [
    ('THE BIG ONE: DANO v DARA', f"Win, and Dano is in. Dara wins and goes to {o['Dara']['if_win']:.1f}%; Dara loses and drops to {o['Dara']['if_loss']:.1f}%, the biggest swing of the week. "
                                 f"Lose, and Dano is still on {w13('Dano', 'L')}, because the teams below Dano have mostly forgotten how to win."),
    ('THE KNOCKOUT: SCODY v CONOR', f"Lose, and Scody is out. Lose, and Conor drops to {w13('Conor', 'L')}. Win, and Conor goes to {w13('Conor', 'W')}, "
                                    f"Scody to {w13('Scody', 'W')}. Somebody's December ends here, and it is probably Scody's."),
    ('THE DERBY: JACK v JAKE', f"The trade, live. Jack has nothing to play for except the bye and pride. Jake has everything: {o['Jake']['if_win']:.1f}% with a win, "
                               f"{o['Jake']['if_loss']:.1f}% without. Jack will tell you that's not Jack's problem. Jack's three were Jake's three. It is a little bit Jack's problem."),
    ('THE QUIET ONE: HEGS v TOM', f"Both are nearly in either way. Win, and Tom is in, mathematically; lose, and Tom is still on {w13('Tom', 'L')}. "
                                  f"Hegs: {w13('Hegs', 'W')} with a win, {w13('Hegs', 'L')} with a defeat. Expect Tom to start the wrong quarterback anyway, out of loyalty."),
]
glory_notes = '\n'.join(f'<div class="side-note"><p class="side-head">{h}</p><p class="side-txt">{esc(t)}</p></div>' for h, t in notes)

body = sprite + '\n' + body
for k, v in {'{{HATCH}}': hatch, '{{HASH}}': hashr, '{{THIRTY}}': thirty_html, '{{AVG_BARS}}': avg_html,
             '{{RESULTS}}': res_html, '{{TABLE}}': table_html, '{{BENCH}}': bench_html,
             '{{LEDGER}}': ledger_html, '{{TRACKER}}': tracker_html, '{{TRACKER_TABLE}}': tracker_table, '{{TRACKER2}}': tracker2_html,
             '{{QB_TABLE}}': qb_table, '{{GLORY}}': glory, '{{NEEDS}}': needs_html, '{{GLORY_NOTES}}': glory_notes,
             '{{LOST10}}': lost10, '{{LOST11}}': lost11, '{{ZONE_DESC}}': esc(zone_desc)}.items():
    assert body.count(k) == 1, k
    body = body.replace(k, v)
assert '{{' not in body
os.makedirs(os.path.join(site, 'week-12'), exist_ok=True)
open(os.path.join(site, 'week-12', 'index.html'), 'w', encoding='utf-8').write(head + '<body id="top">\n' + body)
print('wrote week-12/index.html', len(head + body), 'bytes | thirty', len(thirty), '| trades', {k: (v['a'], v['b']) for k, v in TT.items()},
      '| gorvel net', gorvel_net, '| qb cost', round(qb_cost, 2), '| JJ weeks', JJ['aw'], JJ['bw'])
