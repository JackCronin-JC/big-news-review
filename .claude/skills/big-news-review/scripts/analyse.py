"""Facts for one week (default Week 12): scoring check, results, table, best legal lineups, trades, transactions, injuries.

usage: analyse.py [week]"""
import json, sys
from itertools import combinations
from common import *

W = int(sys.argv[1]) if len(sys.argv) > 1 else WEEK
STATS = load(f'stats{W}.json')
KO = kickoffs(W)
TX = txs()
SLOTS = LEAGUE['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
facts = {}

def pts_of(pid):
    return score(STATS.get(pid, {}))

# A. the league's scoring formula reproduces every rostered player's matchup points
bad, n = [], 0
for t in matchups(W):
    for pid, p in t['players_points'].items():
        n += 1
        if abs(score(STATS.get(pid, {})) - p) > 0.005:
            bad.append((pid, pname(pid), p, score(STATS.get(pid, {}))))
facts['scoring_check'] = dict(checked=n, mismatches=bad)
print('scoring check', n, 'mismatches', bad)

# B/I. results and table
def table_after(w):
    rec = {rid: dict(w=0, l=0, t=0, pf=0.0, pa=0.0) for rid in ROSTERS}
    for wk in range(1, w + 1):
        for a, b in pairs(wk):
            for x, y in ((a, b), (b, a)):
                r = rec[x['roster_id']]
                r['pf'] += x['points']; r['pa'] += y['points']
                if x['points'] > y['points']: r['w'] += 1
                elif x['points'] < y['points']: r['l'] += 1
                else: r['t'] += 1
    order = sorted(rec, key=lambda rid: (-rec[rid]['w'], -rec[rid]['pf']))
    return {rid: dict(rec[rid], pf=round(rec[rid]['pf'], 2), pa=round(rec[rid]['pa'], 2), pos=order.index(rid) + 1) for rid in rec}

t8, t9 = table_after(W - 1), table_after(W)
for rid in ROSTERS if W == WEEK else []:
    s = ROSTERS[rid]['settings']
    assert (s['wins'], s['losses']) == (t9[rid]['w'], t9[rid]['l']), rid
    assert abs(s['fpts'] + s.get('fpts_decimal', 0) / 100 - t9[rid]['pf']) < 0.01, rid
facts['table'] = {rid: dict(t9[rid], prev=t8[rid]['pos'], team=team_name(rid), owner=owner(rid), nick=NICK[rid]) for rid in ROSTERS}

results = []
for a, b in pairs(W):
    win, lose = (a, b) if a['points'] > b['points'] else (b, a)
    results.append(dict(win=win['roster_id'], lose=lose['roster_id'], ws=win['points'], ls=lose['points'], margin=round(win['points'] - lose['points'], 2)))
results.sort(key=lambda r: -r['ws'])
facts['results'] = results
scores = {t['roster_id']: t['points'] for t in matchups(W)}
facts['avg'] = round(sum(scores.values()) / 10, 2)
facts['weekly_avg'] = {wk: round(sum(t['points'] for t in matchups(wk)) / 10, 2) for wk in range(1, W + 1)}
facts['weekly_high'] = {wk: max(((t['points'], NICK[t['roster_id']]) for t in matchups(wk))) for wk in range(1, W + 1)}
print('results', [(NICK[r['win']], r['ws'], NICK[r['lose']], r['ls'], r['margin']) for r in results], 'avg', facts['avg'])
print('table', [(v['pos'], v['nick'], f"{v['w']}-{v['l']}", v['pf'], v['prev']) for v in sorted(facts['table'].values(), key=lambda v: v['pos'])])

# C. best legal lineup with startability
def last_add(rid, pid, before=None):
    t_add = None
    for t in TX:
        if t['status'] != 'complete':
            continue
        if (t.get('adds') or {}).get(pid) == rid:
            if before is None or t['status_updated'] < before:
                t_add = t['status_updated']
    return t_add

def kick(pid):
    k = KO.get(pteam(pid))
    return k['ko'] if k else None

def best_lineup(t):
    rid = t['roster_id']
    starters = t['starters']
    cands = list(t['players'])
    pp = t['players_points']
    add_at = {pid: last_add(rid, pid) for pid in cands}
    def ok(pid, slot_i):
        a = add_at[pid]
        if a is None:
            return True
        a = ts(a)
        k = kick(pid)
        if k is not None and a >= k:
            return False
        inc = starters[slot_i]
        if inc and inc != '0' and inc != pid:
            ki = kick(inc)
            if ki is not None and a >= ki:
                return False
        return True
    best = [-1, None]
    def dfs(i, used, tot, pick):
        if i == len(SLOTS):
            if tot > best[0]:
                best[0], best[1] = tot, list(pick)
            return
        opts = [pid for pid in cands if pid not in used and ppos(pid) in ELIG[SLOTS[i]] and ok(pid, i)]
        if not opts:
            dfs(i + 1, used, tot, pick + [None]); return
        for pid in opts:
            used.add(pid); dfs(i + 1, used, tot + pp.get(pid, 0), pick + [pid]); used.discard(pid)
    dfs(0, set(), 0.0, [])
    return round(best[0], 2), best[1]

bench = {}
for t in matchups(W):
    rid = t['roster_id']
    b, pick = best_lineup(t)
    bench_pts = round(sum(p for pid, p in t['players_points'].items() if pid not in t['starters']), 2)
    swaps = []
    for i, (s_in, s_act) in enumerate(zip(pick, t['starters'])):
        pass
    ins = [pid for pid in pick if pid and pid not in t['starters']]
    outs = [pid for pid in t['starters'] if pid and pid != '0' and pid not in pick]
    bench[rid] = dict(scored=t['points'], bench=bench_pts, best=b, left=round(b - t['points'], 2),
                      ins=[(pname(p), ppos(p), t['players_points'].get(p, 0)) for p in ins],
                      outs=[(pname(p), ppos(p), t['players_points'].get(p, 0)) for p in outs],
                      starters=[(SLOTS[i], pname(p), ppos(p), t['players_points'].get(p, 0)) for i, p in enumerate(t['starters'])],
                      benchlist=[(pname(p), ppos(p), t['players_points'].get(p, 0)) for p in t['players'] if p not in t['starters']])
facts['bench'] = bench
facts['bench_total'] = round(sum(v['left'] for v in bench.values()), 2)
opp = {}
for r in results:
    opp[r['win']], opp[r['lose']] = r['lose'], r['win']
for r in results:
    bench[r['lose']]['would_have_beaten'] = bench[r['lose']]['best'] > r['ws']
print('bench total', facts['bench_total'])
for rid, v in sorted(bench.items(), key=lambda kv: -kv[1]['left']):
    print(f"  {NICK[rid]:7} scored {v['scored']:7} bench {v['bench']:6} best {v['best']:7} left {v['left']:6} flip={v.get('would_have_beaten')} in={v['ins']} out={v['outs']}")

# E. top starters by position, and top bench players
started, benched = [], []
for t in matchups(W):
    for pid, p in t['players_points'].items():
        rec = (p, pname(pid), ppos(pid), pteam(pid), NICK[t['roster_id']])
        (started if pid in t['starters'] else benched).append(rec)
started.sort(reverse=True); benched.sort(reverse=True)
facts['top_started'] = started[:25]
facts['top_benched'] = benched[:12]
facts['worst_started'] = sorted(started)[:12]
print('top started', started[:16])
print('top benched', benched[:8])
print('worst started', sorted(started)[:10])
for pos in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'):
    print('  best', pos, [s for s in started if s[2] == pos][:3])

# F. trades
trades = [t for t in TX if t['type'] == 'trade']
facts['trades'] = [dict(when=ts(t['status_updated']).isoformat(), leg=t['_leg'], status=t['status'],
                        adds={pname(k): NICK[v] for k, v in (t.get('adds') or {}).items()},
                        rosters=[NICK[r] for r in t['roster_ids']]) for t in trades]
print('trades', json.dumps(facts['trades'], indent=0))

# G. transactions dated after Week 8's Monday game, up to Week 9's Monday game
from datetime import timedelta
first9 = min(k['ko'] for k in KO.values())
last9 = max(k['ko'] for k in KO.values())
moves = []
for t in TX:
    if t['status'] != 'complete' or t['type'] == 'trade':
        continue
    when = ts(t['status_updated'])
    if when < first9 - timedelta(days=3) or when > last9.replace(hour=23, minute=59):
        continue
    for pid, rid in (t.get('adds') or {}).items():
        moves.append(dict(when=when.isoformat(), who=NICK[rid], kind='add', type=t['type'], name=pname(pid), pos=ppos(pid), team=pteam(pid), pts9=pts_of(pid), bid=(t.get('settings') or {}).get('waiver_bid')))
    for pid, rid in (t.get('drops') or {}).items():
        moves.append(dict(when=when.isoformat(), who=NICK[rid], kind='drop', type=t['type'], name=pname(pid), pos=ppos(pid), team=pteam(pid), pts9=pts_of(pid)))
facts['moves'] = moves
print('moves')
for m in moves:
    print('  ', m['when'][:16], m['who'], m['kind'], m['name'], m['pos'], m['team'], m['pts9'], m['type'])

# H. injuries on rosters now (only meaningful for the latest week)
inj = []
for t in matchups(W):
    for pid in ROSTERS[t['roster_id']]['players']:
        p = PLAYERS.get(pid) or {}
        if p.get('injury_status'):
            inj.append(dict(who=NICK[t['roster_id']], name=pname(pid), pos=ppos(pid), team=pteam(pid), status=p['injury_status'],
                            body=p.get('injury_body_part'), notes=p.get('injury_notes'), pts9=t['players_points'].get(pid), started=pid in t['starters']))
facts['injuries'] = inj
print('injuries')
for i in inj:
    print('  ', i['who'], i['name'], i['pos'], i['team'], i['status'], i['body'], i['pts9'], 'S' if i['started'] else '')

json.dump(facts, open(os.path.join(D, f'facts{W}.json'), 'w'), indent=1, default=str)
