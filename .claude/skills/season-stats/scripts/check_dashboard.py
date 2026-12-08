"""Check the season dashboard on the All Weeks page. Usage: python3 -I check_dashboard.py <data_dir> <bench_all.json> <site_dir> <N>

Independent of season_metrics.py / build_dashboard.py: records, PF and PA are checked against Sleeper's own
season totals in rosters.json (valid while week N+1 has no points yet); everything else is recomputed from the
raw matchups, transactions and bench_all.json, and the exact rendered figures are asserted on the page.
"""
import json, os, re, sys, html

D, BENCH, SITE = sys.argv[1], sys.argv[2], sys.argv[3]
if len(sys.argv) > 4:
    N = int(sys.argv[4])
elif os.environ.get('BNR_WEEK'):
    N = int(os.environ['BNR_WEEK'])
else:
    raise SystemExit('BNR_WEEK is not set: export the week being built, e.g. BNR_WEEK=12')
L = lambda f: json.load(open(os.path.join(D, f)))
P = L('players.json'); R = L('rosters.json'); B = json.load(open(BENCH))
NICK = {1: 'Jack', 2: 'Gorvel', 3: 'Ian', 4: 'Hegs', 5: 'Scody', 6: 'Conor', 7: 'Dano', 8: 'Dara', 9: 'Tom', 10: 'Jake'}
M = {w: {m['roster_id']: m for m in L(f'm{w}.json')} for w in range(1, N + 1)}
nxt = L(f'm{N + 1}.json')
assert all(not m.get('points') for m in nxt), 'week N+1 already has points: rosters.json totals are not week-N totals'
raw = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
dash = raw.split('<!-- dashboard:start -->')[1].split('<!-- dashboard:end -->')[0]
text = html.unescape(re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', dash)))
fails = []; n = 0
def need(s):
    global n; n += 1
    if s not in text: fails.append(s)
f2 = lambda x: f"{x:.2f}"
ordn = lambda k: f"{k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}"

def opp(w, r):
    mid = M[w][r]['matchup_id']; return [x for x, m in M[w].items() if m['matchup_id'] == mid and x != r][0]
score = lambda w, r: M[w][r]['points']
won = lambda w, r: score(w, r) > score(w, opp(w, r))
W = {r: sum(won(w, r) for w in M) for r in NICK}
PF = {r: round(sum(score(w, r) for w in M), 2) for r in NICK}
PA = {r: round(sum(score(w, opp(w, r)) for w in M), 2) for r in NICK}
# independent source: Sleeper's season totals
for x in R:
    r, s = x['roster_id'], x['settings']
    assert s['wins'] == W[r] and s['losses'] == N - W[r], (NICK[r], s['wins'], W[r])
    assert abs(s['fpts'] + s.get('fpts_decimal', 0) / 100 - PF[r]) < 0.006, (NICK[r], 'PF')
    assert abs(s['fpts_against'] + s.get('fpts_against_decimal', 0) / 100 - PA[r]) < 0.006, (NICK[r], 'PA')
rank = {}
for w in M:
    order = sorted(NICK, key=lambda r: (-sum(won(k, r) for k in range(1, w + 1)), -sum(score(k, r) for k in range(1, w + 1))))
    for i, r in enumerate(order): rank[(w, r)] = i + 1
AP = {r: sum(sum(1 for o in NICK if o != r and score(w, r) > score(w, o)) for w in M) for r in NICK}
assert sum(AP.values()) == 45 * N  # every pairwise comparison has exactly one winner (no tied scores)
LUCK = {r: round(W[r] - AP[r] / 9, 2) for r in NICK}
LEFT = {r: round(sum(B[str(w)]['teams'][NICK[r]]['left'] for w in M), 2) for r in NICK}
PERF = {r: sum(1 for w in M if B[str(w)]['teams'][NICK[r]]['left'] < 0.005) for r in NICK}
for w in M:
    for r in NICK:
        assert abs(B[str(w)]['teams'][NICK[r]]['scored'] - score(w, r)) < 0.006
def pos(pid): return 'DEF' if pid.isalpha() else P[pid]['position']
BYPOS = {r: {} for r in NICK}
for w in M:
    for r, m in M[w].items():
        for pid, pts in zip(m['starters'], m['starters_points']):
            BYPOS[r][pos(pid)] = BYPOS[r].get(pos(pid), 0) + pts
for r in NICK: assert abs(sum(BYPOS[r].values()) - PF[r]) < 0.02
espn = L(f'espn{N}.json')
import datetime as dt
cut = (max(dt.datetime.fromisoformat(e_['date'].replace('Z', '+00:00')) for e_ in espn['events']) + dt.timedelta(hours=6)).timestamp() * 1000
TX = [t for w in range(1, N + 2) for t in L(f'tx{w}.json') if t['status'] == 'complete' and t['status_updated'] <= cut]
ADDS = {r: sum(list((t.get('adds') or {}).values()).count(r) for t in TX if t['type'] != 'trade') for r in NICK}
TRADES = {r: sum(1 for t in TX if t['type'] == 'trade' and r in t['roster_ids']) for r in NICK}

# KPIs
sc = [(score(w, r), w, NICK[r]) for w in M for r in NICK]
hi, lo = max(sc), min(sc)
need(f"{f2(hi[0])} Highest score {hi[2]}, Week {hi[1]}"); need(f"{f2(lo[0])} Lowest score {lo[2]}, Week {lo[1]}")
games = {(w, min(r, opp(w, r))) for w in M for r in NICK}
mg = [(abs(score(w, a) - score(w, opp(w, a))), w, a) for w, a in games]
big, close = max(mg), min(mg)
for (m_, w, a), lab in ((big, 'Biggest win'), (close, 'Closest game')):
    b = opp(w, a); wn, ls = (a, b) if score(w, a) > score(w, b) else (b, a)
    need(f"{f2(m_)} {lab} {NICK[wn]} over {NICK[ls]}, Week {w}")
bs = max((pts, w, NICK[r], P[pid]['full_name'] if not pid.isalpha() else pid) for w in M for r, m in M[w].items() for pid, pts in zip(m['starters'], m['starters_points']))
need(f"{f2(bs[0])} Best game by a player {bs[3]} for {bs[2]}, Week {bs[1]}")
need(f"{f2(sum(LEFT.values()))} Left on benches the whole league, {N} weeks")
# heat table: every cell, its tooltip and the win underline
for w in M:
    for r in NICK:
        cell = re.search(rf'<td class="hc[^"]*"[^>]*data-tip="{NICK[r]} · Week {w}\|{f2(score(w, r))}\|(beat|lost to) (\w+) ([\d.]+)"[^>]*>([\d.]+)</td>', dash)
        assert cell, (NICK[r], w)
        assert cell.group(4) == f2(score(w, r)) and (cell.group(1) == 'beat') == won(w, r) and cell.group(2) == NICK[opp(w, r)] and cell.group(3) == f2(score(w, opp(w, r)))
        assert (' won' in cell.group(0).split('style')[0]) == won(w, r)
order = [m.group(1) for m in re.finditer(r'<tr><th scope="row">(\w+)<span class="hm-rec">\d+-\d+</span></th><td class="hc', dash)]
assert order == sorted(NICK.values(), key=lambda k: rank[(N, [r for r in NICK if NICK[r] == k][0])]), order
# luck rows
for r in NICK:
    need(f"{NICK[r]}{W[r]}-{N - W[r]} · all-play {AP[r]}-{9 * N - AP[r]} {LUCK[r]:+.2f}".replace(f"{NICK[r]}{W[r]}", f"{NICK[r]} {W[r]}"))
lucky = max(NICK, key=lambda r: LUCK[r]); unlucky = min(NICK, key=lambda r: LUCK[r])
ap_top = max(AP.values()); lead = sorted((r for r in NICK if AP[r] == ap_top), key=lambda r: NICK[r])
if len(lead) == 1:
    best_ap = lead[0]; second = sorted(AP.values())[-2]
    need(f"{NICK[best_ap]} has outscored the other teams {AP[best_ap]} times out of {9 * N} this season, the best all-play record by {AP[best_ap] - second}, and is {W[best_ap]}-{N - W[best_ap]}.")
else:
    names = [f"{NICK[r]} ({W[r]}-{N - W[r]})" for r in lead]
    need(f"{', '.join(names[:-1])} and {names[-1]} have each outscored the other teams {ap_top} times out of {9 * N} this season, the joint-best all-play record.")
need(f"{NICK[lucky]} is {W[lucky]}-{N - W[lucky]} with an all-play record of {AP[lucky]}-{9 * N - AP[lucky]}.")
# bench, swing, waivers, positions, bump
for r in NICK:
    need(f"{NICK[r]} {PERF[r]} perfect lineup{'s' if PERF[r] != 1 else ''} {f2(LEFT[r])}")
top, bot = max(NICK, key=lambda r: LEFT[r]), min(NICK, key=lambda r: LEFT[r])
need(f"{NICK[top]} has left {f2(LEFT[top])} on the bench in {N} weeks. {NICK[bot]} has left {f2(LEFT[bot])}.")
for r in NICK:
    ws = [(score(w, r), w) for w in M]
    (bmax, wb), (bmin, wl) = max(ws), min(ws)
    need(f"{NICK[r]} {f2(bmin)}–{f2(bmax)} {f2(bmax - bmin)}")
    assert f"{NICK[r]}|{f2(bmax - bmin)} between best and worst week|{f2(bmin)} (Week {wl}) to {f2(bmax)} (Week {wb})" in html.unescape(dash), NICK[r]
for r in NICK:
    sub = f" {TRADES[r]} trade{'s' if TRADES[r] != 1 else ''}" if TRADES[r] else ''
    need(f"{NICK[r]}{sub} {ADDS[r]}")
RIDN = {v: k for k, v in NICK.items()}
zero = [NICK[r] for r in NICK if ADDS[r] == 0]
if zero: need(f"{' and '.join(zero)} {'has' if len(zero) == 1 else 'have'} signed nobody.")
top = sorted(NICK[r] for r in NICK if ADDS[r] == max(ADDS.values()))
need(f"{top[0]} has signed {ADDS[RIDN[top[0]]]}." if len(top) == 1 else f"{', '.join(top[:-1])} and {top[-1]} have signed {max(ADDS.values())} each.")
for r in NICK:
    need(f"{NICK[r]} {f2(PF[r])}")
    for p_, v in BYPOS[r].items():
        assert f"{NICK[r]} · " in dash and re.search(rf'data-tip="{NICK[r]} · [A-Za-z ]+\|{f2(v)}\|', dash), (NICK[r], p_, v)
te = min(NICK, key=lambda r: BYPOS[r]['TE']); k = max(NICK, key=lambda r: BYPOS[r]['K'])
need(f"{NICK[te]}'s tight ends have scored {f2(BYPOS[te]['TE'])} in {N} weeks, the fewest in the league, and {NICK[te]} is {ordn(rank[(N, te)])}.")
need(f"{NICK[k]}'s kickers have scored {f2(BYPOS[k]['K'])}, the most.")
for r in NICK:
    need(f"{NICK[r]} {ordn(rank[(1, r)])} → {ordn(rank[(N, r)])}")
    assert f'aria-label="{NICK[r]}: {", ".join(ordn(rank[(w, r)]) for w in M)} after weeks 1 to {N}"' in dash, NICK[r]
mv = {r: rank[(1, r)] - rank[(N, r)] for r in NICK}
ups = sorted(NICK[r] for r in NICK if mv[r] == max(mv.values())); downs = sorted(NICK[r] for r in NICK if mv[r] == min(mv.values()))
def _mv_need(names, verb):
    rs = [RIDN[n] for n in names]
    if len(rs) == 1:
        r = rs[0]; need(f"{NICK[r]} has {verb} from {ordn(rank[(1, r)])} to {ordn(rank[(N, r)])}")
    else:
        parts = [f"{NICK[r]} ({ordn(rank[(1, r)])} to {ordn(rank[(N, r)])})" for r in rs]
        need(f"{', '.join(parts[:-1])} and {parts[-1]} have each {verb} {abs(mv[rs[0]])} places")
_mv_need(ups, 'climbed'); _mv_need(downs, 'fallen')
# the numbers table
for r in NICK:
    need(f"{W[r]}-{N - W[r]} {f2(PF[r])} {f2(PA[r])} {AP[r]}-{9 * N - AP[r]} {LUCK[r]:+.2f} {f2(LEFT[r])} {PERF[r]} {ADDS[r]} {TRADES[r]} {' '.join(str(rank[(w, r)]) for w in M)}")
# structure
assert raw.count('<!-- dashboard:start -->') == 1 and raw.count('dashboard:css:start') == 1 and raw.count('class="hero-link" href="week-%d/"' % N) == 1
assert 'innerHTML' not in dash and 'textContent' in dash
assert not re.search(r'\b(he|his|him|she|her)\b', text, re.I), re.findall(r'.{30}\b(?:he|his|him|she|her)\b.{30}', text, re.I)
print(f'{n} dashboard phrase checks, {len(fails)} missing')
for f in fails: print('  MISSING:', f)
sys.exit(1 if fails else 0)
