"""Season-to-date metrics for the All Weeks dashboard. Usage: python3 -I season_metrics.py <data_dir> <bench_all.json> <out.json> [weeks]

Everything is computed from /matchups/1..N (never from running totals, which already carry
the next week's Thursday game), players.json and the transaction logs.
"""
import json, os, sys, statistics, datetime as dt

D, BENCH, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
if len(sys.argv) > 4:
    N = int(sys.argv[4])
elif os.environ.get('BNR_WEEK'):
    N = int(os.environ['BNR_WEEK'])
else:
    raise SystemExit('BNR_WEEK is not set: export the week being built, e.g. BNR_WEEK=12')
L = lambda f: json.load(open(os.path.join(D, f)))
P = L('players.json'); users = L('users.json'); rosters = L('rosters.json')
NICK = {1: 'Jack', 2: 'Gorvel', 3: 'Ian', 4: 'Hegs', 5: 'Scody', 6: 'Conor', 7: 'Dano', 8: 'Dara', 9: 'Tom', 10: 'Jake'}
um = {u['user_id']: u for u in users}
TEAM = {r['roster_id']: ((um[r['owner_id']].get('metadata') or {}).get('team_name') or um[r['owner_id']]['display_name']).strip() for r in rosters}
M = {w: {m['roster_id']: m for m in L(f'm{w}.json')} for w in range(1, N + 1)}
B = json.load(open(BENCH))
POS = ['QB', 'RB', 'WR', 'TE', 'K', 'DEF']

def pos(pid):
    return 'DEF' if pid.isalpha() else (P.get(pid) or {}).get('position')

def opp(w, r):
    m = M[w][r]
    return [x for x, o in M[w].items() if o['matchup_id'] == m['matchup_id'] and x != r][0]

T = {r: dict(rid=r, nick=NICK[r], team=TEAM[r], weeks=[]) for r in NICK}
for w in range(1, N + 1):
    for r in NICK:
        s, o = M[w][r]['points'], M[w][opp(w, r)]['points']
        allplay = sum(1 for x in NICK if x != r and s > M[w][x]['points'])
        T[r]['weeks'].append(dict(week=w, score=round(s, 2), pa=round(o, 2), opp=NICK[opp(w, r)], won=s > o, margin=round(s - o, 2),
                                  allplay=allplay, left=B[str(w)]['teams'][NICK[r]]['left'], best=B[str(w)]['teams'][NICK[r]]['best']))
# table position after each week
for w in range(1, N + 1):
    order = sorted(NICK, key=lambda r: (-sum(x['won'] for x in T[r]['weeks'][:w]), -sum(x['score'] for x in T[r]['weeks'][:w])))
    for i, r in enumerate(order):
        T[r]['weeks'][w - 1]['rank'] = i + 1
# positional points (starters only)
for r in NICK:
    by = {p: 0.0 for p in POS}
    for w in range(1, N + 1):
        m = M[w][r]
        for i, pid in enumerate(m['starters']):
            if pid in ('0', None):
                continue
            by[pos(pid)] += m['starters_points'][i]
    T[r]['by_pos'] = {p: round(v, 2) for p, v in by.items()}
# transactions up to the end of week N
espn = L(f'espn{N}.json')
last_kick = max(dt.datetime.fromisoformat(e['date'].replace('Z', '+00:00')) for e in espn['events'])
cutoff = (last_kick + dt.timedelta(hours=6)).timestamp() * 1000
tx = [t for w in range(1, N + 2) for t in L(f'tx{w}.json') if t['status'] == 'complete' and t['status_updated'] <= cutoff]
for r in NICK:
    adds = sum(sum(1 for x in (t.get('adds') or {}).values() if x == r) for t in tx if t['type'] in ('waiver', 'free_agent'))
    trades = sum(1 for t in tx if t['type'] == 'trade' and r in t['roster_ids'])
    T[r].update(adds=adds, trades=trades)
# season aggregates
for r, t in T.items():
    ws = t['weeks']
    t['w'] = sum(x['won'] for x in ws); t['l'] = N - t['w']
    t['pf'] = round(sum(x['score'] for x in ws), 2); t['pa'] = round(sum(x['pa'] for x in ws), 2)
    t['allplay_w'] = sum(x['allplay'] for x in ws); t['allplay_l'] = 9 * N - t['allplay_w']
    t['xw'] = round(t['allplay_w'] / 9, 2); t['luck'] = round(t['w'] - t['allplay_w'] / 9, 2)
    t['left'] = round(sum(x['left'] for x in ws), 2); t['perfect'] = sum(1 for x in ws if x['left'] < 0.005)
    t['sd'] = round(statistics.pstdev([x['score'] for x in ws]), 2)
    t['rank'] = ws[-1]['rank']
    s = 0
    for x in reversed(ws):
        if x['won'] == ws[-1]['won']: s += 1
        else: break
    t['streak'] = ('W' if ws[-1]['won'] else 'L') + str(s)
    assert abs(sum(t['by_pos'].values()) - t['pf']) < 0.02, (t['nick'], sum(t['by_pos'].values()), t['pf'])

games = []
for w in range(1, N + 1):
    seen = set()
    for r in NICK:
        if r in seen: continue
        o = opp(w, r); seen |= {r, o}
        a, b = (r, o) if M[w][r]['points'] > M[w][o]['points'] else (o, r)
        games.append(dict(week=w, win=NICK[a], lose=NICK[b], ws=round(M[w][a]['points'], 2), ls=round(M[w][b]['points'], 2), margin=round(M[w][a]['points'] - M[w][b]['points'], 2)))
starts, benches = [], []
for w in range(1, N + 1):
    for r, m in M[w].items():
        for i, pid in enumerate(m['starters']):
            starts.append(dict(week=w, nick=NICK[r], name=(P.get(pid) or {}).get('full_name') or pid, pos=pos(pid), pts=round(m['starters_points'][i], 2)))
        for pid in m['players']:
            if pid not in m['starters']:
                benches.append(dict(week=w, nick=NICK[r], name=(P.get(pid) or {}).get('full_name') or pid, pos=pos(pid), pts=round(m['players_points'].get(pid, 0), 2)))
scores = [dict(week=x['week'], nick=t['nick'], score=x['score']) for t in T.values() for x in t['weeks']]
kpi = dict(
    high=max(scores, key=lambda s: s['score']), low=min(scores, key=lambda s: s['score']),
    blowout=max(games, key=lambda g: g['margin']), closest=min(games, key=lambda g: g['margin']),
    best_start=max(starts, key=lambda s: s['pts']), best_bench=max(benches, key=lambda s: s['pts']),
    left_total=round(sum(t['left'] for t in T.values()), 2), weekly_avg={w: round(sum(M[w][r]['points'] for r in NICK) / 10, 2) for w in range(1, N + 1)},
)
json.dump(dict(N=N, teams={t['nick']: t for t in T.values()}, games=games, kpi=kpi), open(OUT, 'w'), indent=1, default=str)

print('KPI', json.dumps(kpi, default=str))
print(f"{'':7} {'rec':5} {'pf':>7} {'pa':>7} {'allplay':>7} {'xw':>5} {'luck':>6} {'left':>7} {'perf':>4} {'sd':>6} {'adds':>4} {'tr':>2} streak ranks")
for t in sorted(T.values(), key=lambda t: t['rank']):
    print(f"{t['nick']:7} {t['w']}-{t['l']}   {t['pf']:7.2f} {t['pa']:7.2f} {t['allplay_w']:3}-{t['allplay_l']:<3} {t['xw']:5.2f} {t['luck']:+6.2f} {t['left']:7.2f} {t['perfect']:4} {t['sd']:6.2f} {t['adds']:4} {t['trades']:2} {t['streak']:6} {[x['rank'] for x in t['weeks']]}  {t['by_pos']}")
