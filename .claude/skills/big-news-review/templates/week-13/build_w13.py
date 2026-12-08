"""Assemble week-13/index.html. Usage: python3 build_w13.py <site_dir> [zone_desc]

Head, CSS and decorations come from the published Week 12 page (data/w12_pristine.html, saved before
Week 12 gained the Week 13 chip); the body is body13.html with the data-driven blocks (results, table,
bench chart, thirty-point list, weekly bars, the trade ledger and trackers, Road to Glory) generated from
the raw Sleeper data, facts13.json, season13.json, odds13.json, exact13.json.
"""
import html, re, sys
from common import *

site = sys.argv[1]
zone_desc = sys.argv[2] if len(sys.argv) > 2 else ''
w9 = open(os.path.join(D, 'w12_pristine.html'), encoding='utf-8').read()  # the Week 12 page, before its Week 13 chip
body = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'body13.html'), encoding='utf-8').read()
F = load('facts13.json')
SEASON = load('season13.json')
ODDS = load('odds13.json')
EXACT = load('exact13.json')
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
desc = ("Dont tell your motha, Week 13: Dara's 68.90 is the lowest score of the season, Tom wins with 88.06, Ja'Marr Chase scores 30.20 against Jake, "
        "Jack and Gorvel are 0.14 apart, plus Trade Talk, Road to Glory and the new In the Hunt page with one week to go.")
assert head.count('<title>Big News Review — Week 12</title>') == 1 and head.count('content="Big News Review — Week 12"') == 1
head = head.replace('<title>Big News Review — Week 12</title>', '<title>Big News Review — Week 13</title>')
head = head.replace('content="Big News Review — Week 12"', 'content="Big News Review — Week 13"')
head = re.sub(r'(<meta name="description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc, quote=True) + m.group(2), head)
head = re.sub(r'(<meta property="og:description" content=")[^"]*(")', lambda m: m.group(1) + esc(desc, quote=True) + m.group(2), head)
assert 'Week 12' not in head, 'week 12 text left in head'
extra_css = """
.bc-weeks.twelve .bc-wv{font-size:8.5px;letter-spacing:-.02em}
.bc-weeks.twelve .bc-wl{font-size:8.5px;white-space:nowrap}
.bc-weeks.twelve .bc-wbar{width:12px}
.bc-weeks.thirteen .bc-wv{font-size:8px;letter-spacing:-.04em}
.bc-weeks.thirteen .bc-wl{font-size:8px;letter-spacing:-.02em}
.bc-weeks.thirteen .bc-wbar{width:11px}
@media (min-width:700px){ .bc-weeks.twelve .bc-wv{font-size:10px} .bc-weeks.twelve .bc-wl{font-size:9.5px} .bc-weeks.twelve .bc-wbar{width:16px}
  .bc-weeks.thirteen .bc-wv{font-size:10px;letter-spacing:-.02em} .bc-weeks.thirteen .bc-wl{font-size:9.5px;letter-spacing:0} .bc-weeks.thirteen .bc-wbar{width:16px} }
.hunt-cta{border-left:4px solid var(--flag)}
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
def results_html(Fx):  # one block per matchup
    res = []
    for r in Fx['results']:
        res.append(f'<div class="fix">\n<div class="fix-row win"><div class="fix-home"><span class="fix-win">{esc(team_name(r["win"]))}</span><span class="fix-score">{f2(r["ws"])} <span class="final-chip">FINAL</span></span></div><div class="fix-away"><span class="fix-loss">{esc(team_name(r["lose"]))}</span><span class="fix-score">{f2(r["ls"])} <span class="final-chip">FINAL</span></span></div></div>\n</div>')
    return '\n'.join(res)
res_html = results_html(F)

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
assert left[12] == max(left.values()) and left[11] == min(left.values()) and left[W] != max(left.values()) and left[W] != min(left.values())
assert all(t['best'] <= SCALE and t['scored'] <= SCALE for t in B.values())
cards.append(f'<aside class="bc-total"><p class="stat-label">LEFT ON BENCHES, LEAGUE-WIDE</p><p class="bc-total-num">{f2(left[W])}</p>'
             f'<ul class="bc-weeks five twelve thirteen" aria-label="Points left on benches by week">{left_html}</ul>'
             f'<p class="bc-total-txt">Down from {f2(left[12])} in Week 12, the most of the season, to {f2(left[W])}.</p></aside>')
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
assert all(TT[l]['a'] > TT[l]['b'] for l in ('GD1', 'GD2', 'GT')) and abs(gorvel_net + 106.80) < 0.005, gorvel_net
ledger.append(f'<tr class="tt-side"><td>GORVEL, ALL THREE TRADES</td><td class="tbl-num">Gorvel −{f2(-gorvel_net)}</td></tr>')
ledger_html = '\n'.join(ledger)

# Jack and Jake: Weeks 5-9 together, then each week since this page last looked
TSCALE = 360.0
JJ = TT['JJ']
groups = []
a59, b59 = round(sum(JJ['aw'][w] for w in range(5, 10)), 2), round(sum(JJ['bw'][w] for w in range(5, 10)), 2)
groups.append(f'<div class="tt-week"><p class="tt-wk">WEEKS 5–9<span>{lead(a59, b59, "Jack", "Jake")} · as of the Week 9 page</span></p>'
              + row('scored', 'JACK', a59, TSCALE) + row('best', 'JAKE', b59, TSCALE) + '</div>')
NOTE = {10: 'Chase 37.10', 11: 'Chase 8.10', 12: 'Chase 2.50, Swift 29.20', 13: 'Chase 30.20, against Jake'}
for w in (10, 11, 12, 13):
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
NOTE2 = {10: 'Pickens 44.50, Evans 0.00', 11: 'Evans scores for Gorvel at last', 12: 'both started', 13: 'Evans outscores Pickens, for once'}
for w in (10, 11, 12, 13):
    a, b = G2['aw'][w], G2['bw'][w]
    g2.append(f'<div class="tt-week"><p class="tt-wk">WEEK {w}<span>{lead(a, b, "Dara", "Gorvel")} · {NOTE2[w]}</span></p>'
              + row('scored', 'PICKENS', a, T2SCALE) + row('best', 'EVANS', b, T2SCALE) + '</div>')
g2.append(f'<div class="tt-week total"><p class="tt-wk">SINCE THE DEAL<span>{lead(G2["a"], G2["b"], "Dara", "Gorvel")}</span></p>'
          + row('scored', 'PICKENS', G2['a'], T2SCALE) + row('best', 'EVANS', G2['b'], T2SCALE) + '</div>')
tracker2_html = '\n'.join(g2)

# Tom's quarterbacks since the Lawrence trade
qb_rows, qb_cost = [], 0.0
for w in (10, 11, 12, 13):
    t = M[w][RID['Tom']]
    qbs = {pname(p): t['players_points'][p] for p in t['players'] if ppos(p) == 'QB'}
    assert set(qbs) == ({'Trevor Lawrence', 'Bryce Young'} if w < 13 else {'Trevor Lawrence', 'Joe Milton'}), (w, qbs)
    s_ = pname(t['starters'][0]); b_ = [n for n in qbs if n != s_][0]
    d = round(qbs[b_] - qbs[s_], 2)
    if w < 13:
        assert d > 0
        qb_cost += d
        cell = f2(d)
    else:
        assert (s_, b_, qbs[s_], qbs[b_]) == ('Trevor Lawrence', 'Joe Milton', 10.56, 9.80) and d < 0
        cell = 'RIGHT'
    qb_rows.append(f'<tr><td>WEEK {w}</td><td>{esc(s_)} {f2(qbs[s_])}</td><td>{esc(b_)} {f2(qbs[b_])}</td><td class="tbl-num">{cell}</td></tr>')
assert round(qb_cost, 2) == 26.64
qb_rows.append(f'<tr class="tt-side"><td>TOTAL</td><td></td><td></td><td class="tbl-num">{f2(qb_cost)}</td></tr>')
qb_table = '\n'.join(qb_rows)

# ---- Road to Glory ----
N = ODDS['meta']['n']
OT = {int(k): v for k, v in ODDS['teams'].items()}
EX = EXACT['playoff']
assert list(ODDS['meta']['schedule']) == ['14'] and ODDS['meta']['weeks_left'] == [14] and len(ODDS['meta']['schedule']['14']) == 5
def pct_n(n, d=N):
    p = 100 * n / d
    if p >= 99.95: return '>99.9%'
    if n == 0: return '0%'
    if p < 0.05: return '<0.1%'
    return f'{p:.1f}%'
def w14(nick, res):
    """Playoff chance given a Week 14 win (W) or loss (L): in/out only when the exact check guarantees it."""
    made, _, tot = ODDS['cond'][f'14:{nick}:{res}'][nick]
    own = EX[nick]['by_own_wins']
    if res == 'W' and own['1']['guaranteed']:
        assert made == tot
        return 'in'
    if res == 'L' and not own['0']['possible']:
        assert made == 0
        return 'out'
    return pct_n(made, tot)
# the odds as published on the Week 12 page, read back from that page (the checker does the same)
W12PUB = {'Gorvel': 'in', 'Jack': 'in', 'Tom': '99.8%', 'Hegs': '97.7%', 'Dano': '89.2%', 'Dara': '44.0%', 'Conor': '43.9%', 'Jake': '21.1%', 'Scody': '4.3%', 'Ian': 'out'}
nxt = {}
for a_, b_ in ODDS['meta']['schedule'][str(W + 1)]:
    nxt[a_], nxt[b_] = b_, a_
gl = []
for rid, v in sorted(OT.items(), key=lambda kv: (-kv[1]['n_playoff'], -kv[1]['pf'])):
    nick = v['nick']
    ex = EX[nick]
    if ex['clinched']:
        val, tag, cls = 'IN', 'CLINCHED', ' in'
        if EXACT['bye'][nick]['clinched']:
            sub = f"Bye clinched · 1 seed: {v['positions'][0]:.1f}% · After Week 12: {W12PUB[nick]}"
        else:
            sub = f"3 seed: {v['positions'][2]:.1f}% · 4 seed: {v['positions'][3]:.1f}% · After Week 12: {W12PUB[nick]}"
        p = 100.0
    elif ex['eliminated']:
        assert EXACT['last'][nick]['clinched_last_outright']
        val, tag, cls = 'OUT', 'ELIMINATED', ' out'
        sub = f"Last place clinched · After Week 12: {W12PUB[nick]}"
        p = 0.0
    else:
        p = 100 * v['n_playoff'] / N
        val, tag, cls = pct_n(v['n_playoff']), '', ''
        sub = (f"Week 14 v {nxt[nick]}: win {w14(nick, 'W')}, lose {w14(nick, 'L')} · "
               f"After Week 12: {W12PUB[nick]}")
    tag_html = f'<span class="gl-tag">{tag}</span>' if tag else ''
    gl.append(f'<article class="gl{cls}" data-nick="{nick}" title="{esc(nick)}: {esc(val)}. {esc(sub)}">'
              f'<div class="gl-head"><span class="gl-name">{nick}<span class="sb-team">{esc(v["team"])}</span>{tag_html}</span><span class="gl-rec">{v["wins"]}-{v["losses"]}</span></div>'
              f'<div class="gl-track"><span class="gl-rail"><span class="gl-bar" style="width:{p:.2f}%"></span></span><span class="gl-val">{val}</span></div>'
              f'<p class="gl-sub">{esc(sub)}</p></article>')
glory = '\n'.join(gl)
assert sum(v['n_playoff'] for v in OT.values()) == 6 * N and sum(v['n_bye'] for v in OT.values()) == 2 * N
o = {v['nick']: v for v in OT.values()}
C14 = ODDS['cond']
def cpct(key, nick):
    made, _, tot = C14[key][nick]
    return f'{100 * made / tot:.1f}%'
# ---- every figure below is asserted against the exact enumeration (exact13) and the simulation (odds13) ----
PF = {v['nick']: v['pf'] for v in OT.values()}
d2 = lambda x: round(x, 2)
sched = {frozenset(g) for g in ODDS['meta']['schedule']['14']}
assert sched == {frozenset(x) for x in (('Jack', 'Gorvel'), ('Ian', 'Dara'), ('Hegs', 'Dano'), ('Scody', 'Jake'), ('Conor', 'Tom'))}
assert EXACT['bye']['Gorvel']['clinched'] and EXACT['bye']['Jack']['clinched'] and EX['Gorvel']['clinched'] and EX['Jack']['clinched']
assert EX['Tom']['clinched'] and EX['Dano']['clinched'] and EX['Ian']['eliminated'] and EXACT['last']['Ian']['clinched_last_outright']
assert not any(EX[n]['clinched'] or EX[n]['eliminated'] for n in ('Hegs', 'Jake', 'Conor', 'Scody', 'Dara'))
first = {n: o[n]['positions'][0] for n in ('Gorvel', 'Jack')}
assert first == {'Gorvel': 50.3, 'Jack': 49.7} and o['Gorvel']['n_first'] + o['Jack']['n_first'] == N
assert d2(PF['Gorvel'] - PF['Jack']) == 0.14 and (o['Gorvel']['wins'], o['Jack']['wins']) == (11, 10)
assert C14['14:Gorvel:W']['Gorvel'][1] == C14['14:Gorvel:W']['Gorvel'][2]   # a Gorvel win is always the 1 seed
assert (o['Tom']['positions'][2], o['Tom']['positions'][3], o['Dano']['positions'][2], o['Dano']['positions'][3]) == (85.6, 14.4, 14.4, 85.6)
assert (o['Tom']['wins'], o['Dano']['wins']) == (8, 8) and PF['Tom'] > PF['Dano']
assert sorted(PF.values()).index(PF['Dano']) == 1 and sorted(PF.values(), reverse=True).index(PF['Dano']) == 8   # ninth-most points
assert EX['Hegs']['by_own_wins']['1']['guaranteed'] and not EX['Hegs']['by_own_wins']['0']['guaranteed'] and EX['Hegs']['by_own_wins']['0']['possible']
assert o['Hegs']['n_playoff'] == N and o['Hegs']['by_wins_n'][0] == o['Hegs']['by_wins'][0][1]   # Hegs lost, still made it, every time
HEGS_LEAD = d2(PF['Hegs'] - max(PF[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')))
assert HEGS_LEAD == 108.42
for n_ in ('Jake', 'Conor', 'Scody', 'Dara'):
    assert [EX[n_]['by_own_wins'][k]['guaranteed'] for k in '01'] == [False, False] and [EX[n_]['by_own_wins'][k]['possible'] for k in '01'] == [False, True]
J_OVER_C, J_OVER_D = d2(PF['Jake'] - PF['Conor']), d2(PF['Jake'] - PF['Dara'])
C_OVER_S, S_OVER_D, C_OVER_D = d2(PF['Conor'] - PF['Scody']), d2(PF['Scody'] - PF['Dara']), d2(PF['Conor'] - PF['Dara'])
assert (J_OVER_C, J_OVER_D, C_OVER_S, S_OVER_D, C_OVER_D) == (8.32, 51.30, 26.34, 16.64, 42.98)
assert (cpct('14:Jake:W', 'Jake'), cpct('14:Conor:W', 'Conor'), cpct('14:Scody:W', 'Scody'), cpct('14:Dara:W', 'Dara')) == ('80.9%', '60.4%', '54.1%', '7.5%')
assert w14('Jake', 'L') == 'out' and w14('Conor', 'L') == 'out' and w14('Scody', 'L') == 'out' and w14('Dara', 'L') == 'out'
assert (o['Scody']['if_win'], o['Jake']['if_win'], o['Conor']['if_win'], o['Dara']['if_win']) == (54.1, 80.9, 60.4, 7.5)
assert pct_n(*ODDS['cond']['14:Scody:W']['Scody'][:1], ODDS['cond']['14:Scody:W']['Scody'][2]) == '54.1%'
assert W12PUB['Scody'] == '4.3%'
# the thresholds in the Jake, Conor, Scody and Dara lines, replayed on the real standings with tie-breaks on points for
def playoff_field(winners, score14):
    """Final top six, from the 13-week standings, the five Week 14 winners and each team's Week 14 score."""
    recs = {n: (o[n]['wins'] + (1 if n in winners else 0), PF[n] + score14[n]) for n in PF}
    return sorted(recs, key=lambda n: (-recs[n][0], -recs[n][1]))[:6]
base = {n: 100.0 for n in PF}
def field(winners, **over):
    sc = dict(base); sc.update(over); return playoff_field(set(winners), sc)
EPS = 0.01
for hegs in ('Hegs', 'Dano'):   # Hegs's own game does not change any of this
    # JAKE beats Scody: out only if Conor (after beating Tom) outscores Jake by more than 8.32, or Dara (after beating Ian) by more than 51.30
    win = ('Jack', hegs, 'Jake', 'Conor', 'Ian')
    assert 'Jake' in field(win, Conor=100.0 + J_OVER_C - EPS) and 'Jake' not in field(win, Conor=100.0 + J_OVER_C + EPS)
    win = ('Jack', hegs, 'Jake', 'Tom', 'Dara')
    assert 'Jake' in field(win, Dara=100.0 + J_OVER_D - EPS) and 'Jake' not in field(win, Dara=100.0 + J_OVER_D + EPS)
    # CONOR beats Tom: in only with more points than the Jake v Scody winner
    win = ('Jack', hegs, 'Jake', 'Conor', 'Ian')
    assert 'Conor' not in field(win, Conor=100.0 + J_OVER_C - EPS) and 'Conor' in field(win, Conor=100.0 + J_OVER_C + EPS)
    win = ('Jack', hegs, 'Scody', 'Conor', 'Ian')
    assert 'Conor' in field(win, Conor=100.0) and 'Conor' not in field(win, Scody=100.0 + C_OVER_S + EPS)
    # SCODY beats Jake: in if Conor loses to Tom, or by outscoring Conor by more than 26.34
    win = ('Jack', hegs, 'Scody', 'Tom', 'Ian')
    assert 'Scody' in field(win, Scody=0.0)
    win = ('Jack', hegs, 'Scody', 'Conor', 'Ian')
    assert 'Scody' in field(win, Scody=100.0 + C_OVER_S + EPS) and 'Scody' not in field(win, Scody=100.0 + C_OVER_S - EPS)
    # DARA beats Ian: in only by outscoring the Jake v Scody winner (51.30 Jake, 16.64 Scody), and Conor (42.98) if Conor won
    win = ('Jack', hegs, 'Jake', 'Tom', 'Dara')
    assert 'Dara' in field(win, Dara=100.0 + J_OVER_D + EPS) and 'Dara' not in field(win, Dara=100.0 + J_OVER_D - EPS)
    win = ('Jack', hegs, 'Scody', 'Tom', 'Dara')
    assert 'Dara' in field(win, Dara=100.0 + S_OVER_D + EPS) and 'Dara' not in field(win, Dara=100.0 + S_OVER_D - EPS)
    win = ('Jack', hegs, 'Scody', 'Conor', 'Dara')
    assert 'Dara' in field(win, Dara=100.0 + C_OVER_D + EPS) and 'Dara' not in field(win, Dara=100.0 + C_OVER_D - EPS)
    # a loss is out for all four
    for n_, win in (('Jake', ('Jack', hegs, 'Scody', 'Conor', 'Ian')), ('Scody', ('Jack', hegs, 'Jake', 'Conor', 'Ian')),
                    ('Conor', ('Jack', hegs, 'Jake', 'Tom', 'Ian')), ('Dara', ('Jack', hegs, 'Jake', 'Tom', 'Ian'))):
        assert n_ not in field(win, **{n_: 1000.0})
# HEGS loses to Dano and is still in, unless two of the 5-8 teams win and both finish with more points than Hegs
win = ('Jack', 'Dano', 'Jake', 'Conor', 'Ian')
assert 'Hegs' not in field(win, Jake=100.0 + PF['Hegs'] - PF['Jake'] + EPS, Conor=100.0 + PF['Hegs'] - PF['Conor'] + EPS)
assert 'Hegs' in field(win, Jake=100.0 + PF['Hegs'] - PF['Jake'] + EPS)
assert 'Hegs' not in field(win, Jake=1000.0, Conor=1000.0)
needs = [
    ('GORVEL', "Bye clinched. Beat Jack and the 1 seed is Gorvel's. Gorvel is top in 50.3% of the simulations."),
    ('JACK', "Bye clinched. Beat Gorvel by more than 0.14 and the 1 seed is Jack's, because after 13 weeks the two are 0.14 apart on points. Jack is top in 49.7% of the simulations."),
    ('TOM', "In. Tom is the 3 seed in 85.6% of the simulations. Dano takes it by beating Hegs on a day Tom loses to Conor, or by matching Tom's result and outscoring Tom by more than 193.68."),
    ('DANO', "In, with the ninth-most points in the league. The 3 seed in 14.4% of the simulations, the 4 seed in the rest."),
    ('HEGS', f"Beat Dano and Hegs is in, mathematically. Lose, and Hegs is still in unless two of the 5-8 teams win and both finish with more points than Hegs, who starts at least {f2(HEGS_LEAD)} ahead of all four. In {N:,} simulations that never happened."),
    ('JAKE', f"Beat Scody and Jake is in unless Conor beats Tom and outscores Jake by more than {f2(J_OVER_C)}, or Dara beats Ian and outscores Jake by more than {f2(J_OVER_D)}: {cpct('14:Jake:W', 'Jake')}. Lose, and Jake is out."),
    ('CONOR', f"Beat Tom, then have more points than whoever wins Jake v Scody: Conor starts {f2(J_OVER_C)} behind Jake and {f2(C_OVER_S)} ahead of Scody. If Dara beats Ian, Dara must not outscore Conor by more than {f2(C_OVER_D)}. Win: {cpct('14:Conor:W', 'Conor')}. Lose: out."),
    ('SCODY', f"Beat Jake, then hope Conor loses to Tom, or outscore Conor by more than {f2(C_OVER_S)}. If Dara beats Ian, Dara must not outscore Scody by more than {f2(S_OVER_D)}. Win: {cpct('14:Scody:W', 'Scody')}. Lose: out. Scody was on {W12PUB['Scody']} a week ago."),
    ('DARA', f"Beat Ian, then outscore whoever wins Jake v Scody by more than {f2(J_OVER_D)} (Jake) or {f2(S_OVER_D)} (Scody), and Conor by more than {f2(C_OVER_D)} if Conor wins. Win: {cpct('14:Dara:W', 'Dara')}. Lose: out."),
    ('IAN', "Out, and last place is clinched. Ian plays Dara, and can end Dara's season."),
]
needs_html = '\n'.join(f'<div class="side-note"><p class="side-head">{h}</p><p class="side-txt">{esc(t)}</p></div>' for h, t in needs)
notes = [
    ('THE KNOCKOUT: SCODY v JAKE', f"The loser is out. Jake wins and goes to {o['Jake']['if_win']:.1f}%; Scody wins and goes to {o['Scody']['if_win']:.1f}%. Either way, the winner then watches Conor."),
    ('THE 1 SEED: JACK v GORVEL', f"{f2(PF['Gorvel'] - PF['Jack'])} apart on points after {W} weeks. Gorvel wins and is the 1 seed; Jack has to win by more than {f2(PF['Gorvel'] - PF['Jack'])}. The loser is the 2 seed, which also comes with a bye, so this one is for pride."),
    ('THE SPOILER: CONOR v TOM', f"Conor wins and goes to {cpct('14:Conor:W', 'Conor')}, and Jake drops to {cpct('14:Conor:W', 'Jake')}. Tom wins and Conor is out, Jake goes to {cpct('14:Tom:W', 'Jake')} and Scody to {cpct('14:Tom:W', 'Scody')}. Tom is in either way, but a defeat lets Dano take the 3 seed if Dano beats Hegs."),
    ('THE KINGMAKER: IAN v DARA', f"Ian wins and Dara is out. Dara wins and goes to {cpct('14:Dara:W', 'Dara')}, and needs a lot of points as well."),
]
assert (cpct('14:Conor:W', 'Jake'), cpct('14:Tom:W', 'Jake'), cpct('14:Tom:W', 'Scody')) == ('31.8%', '51.6%', '41.0%')
assert w14('Conor', 'L') == 'out' and C14['14:Tom:W']['Conor'][0] == 0
glory_notes = '\n'.join(f'<div class="side-note"><p class="side-head">{h}</p><p class="side-txt">{esc(t)}</p></div>' for h, t in notes)

body = sprite + '\n' + body
for k, v in {'{{HATCH}}': hatch, '{{HASH}}': hashr, '{{THIRTY}}': thirty_html, '{{AVG_BARS}}': avg_html,
             '{{RESULTS}}': res_html, '{{TABLE}}': table_html, '{{BENCH}}': bench_html,
             '{{LEDGER}}': ledger_html, '{{TRACKER}}': tracker_html, '{{TRACKER_TABLE}}': tracker_table, '{{TRACKER2}}': tracker2_html,
             '{{QB_TABLE}}': qb_table, '{{GLORY}}': glory, '{{NEEDS}}': needs_html, '{{GLORY_NOTES}}': glory_notes,
             '{{ZONE_DESC}}': esc(zone_desc)}.items():
    assert body.count(k) == 1, k
    body = body.replace(k, v)
assert '{{' not in body
assert body.count('<ul class="bc-weeks five twelve" aria-label="League average score by week">') == 1
body = body.replace('<ul class="bc-weeks five twelve" aria-label="League average score by week">', '<ul class="bc-weeks five twelve thirteen" aria-label="League average score by week">')
os.makedirs(os.path.join(site, 'week-13'), exist_ok=True)
open(os.path.join(site, 'week-13', 'index.html'), 'w', encoding='utf-8').write(head + '<body id="top">\n' + body)
print('wrote week-13/index.html', len(head + body), 'bytes | thirty', len(thirty), '| trades', {k: (v['a'], v['b']) for k, v in TT.items()},
      '| gorvel net', gorvel_net, '| qb cost', round(qb_cost, 2), '| JJ weeks', JJ['aw'], JJ['bw'])
