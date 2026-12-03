"""Recompute best legal lineup and points left on the bench for every week. Usage: python3 -I bench_all.py <data_dir> <out.json>

Startability: a player counts only if he joined the roster before his own kickoff and before
the kickoff of the slot's incumbent. Flex is WR/RB only.
"""
import json, os, sys, datetime as dt

D, OUT = sys.argv[1], sys.argv[2]
if not os.environ.get('BNR_WEEK'):
    raise SystemExit('BNR_WEEK is not set: export the week being built, e.g. BNR_WEEK=12')
WEEK = int(os.environ['BNR_WEEK'])
L = lambda f: json.load(open(os.path.join(D, f)))
players = L('players.json'); league = L('league.json')
SLOTS = league['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
NICK = {1: 'Jack', 2: 'Gorvel', 3: 'Ian', 4: 'Hegs', 5: 'Scody', 6: 'Conor', 7: 'Dano', 8: 'Dara', 9: 'Tom', 10: 'Jake'}
AB = {'WSH': 'WAS'}

tx = []
for w in range(1, WEEK + 2):
    try:
        tx += [t for t in L(f'tx{w}.json') if t['status'] == 'complete']
    except FileNotFoundError:
        pass

def pos(pid):
    p = players.get(pid) or {}
    return p.get('position') or ('DEF' if pid.isalpha() else '?')

res = {}
for w in range(1, WEEK + 1):
    espn = L(f'espn{w}.json')
    kick = {}
    for ev in espn['events']:
        k = dt.datetime.fromisoformat(ev['date'].replace('Z', '+00:00')).timestamp() * 1000
        for t in ev['competitions'][0]['competitors']:
            kick[AB.get(t['team']['abbreviation'], t['team']['abbreviation'])] = k
    first, last = min(kick.values()), max(kick.values())
    wend = last + 6 * 3600 * 1000
    # player -> NFL team: Sleeper's current team can differ from the team he played for that week,
    # so use the team in that week's stats when present.
    st = L(f'stats{w}.json')
    def team(pid):
        if pid.isalpha():
            return pid
        return (players.get(pid) or {}).get('team')
    def kickoff(pid):
        return kick.get(team(pid))
    M = {m['roster_id']: m for m in L(f'm{w}.json')}
    wk = {}
    for rid, m in M.items():
        adds = {}
        for t in tx:
            for p, r in (t.get('adds') or {}).items():
                if r == rid and t['status_updated'] <= wend:
                    adds[p] = max(adds.get(p, 0), t['status_updated'])
        starters = m['starters']; pts = m['players_points']
        def can(p, i):
            if pos(p) not in ELIG[SLOTS[i]]:
                return False
            a = adds.get(p)
            if a is not None and a >= first - 7 * 24 * 3600 * 1000:  # only adds near this week matter
                kp = kickoff(p)
                if kp is not None and a >= kp:
                    return False
                if kp is None and a >= first:
                    return False
                inc = starters[i]
                if inc and inc != '0' and inc != p:
                    ki = kickoff(inc)
                    if ki is not None and a >= ki:
                        return False
            return True
        best = [-1.0, None]
        order = sorted(range(9), key=lambda i: SLOTS[i] == 'WRRB_FLEX')
        def rec(k, used, total, pick):
            if k == len(order):
                if total > best[0] + 1e-9:
                    best[0] = total; best[1] = dict(pick)
                return
            i = order[k]
            c = [p for p in m['players'] if p not in used and can(p, i)]
            if not c:
                rec(k + 1, used, total, pick); return
            for p in c:
                pick[i] = p; used.add(p)
                rec(k + 1, used, total + pts.get(p, 0), pick)
                used.discard(p); del pick[i]
        rec(0, set(), 0.0, {})
        bench = [p for p in m['players'] if p not in starters]
        wk[NICK[rid]] = dict(scored=round(m['points'], 2), best=round(best[0], 2), left=round(best[0] - m['points'], 2),
                             bench=round(sum(pts.get(p, 0) for p in bench), 2))
    res[w] = dict(teams=wk, left_total=round(sum(v['left'] for v in wk.values()), 2), games=len(espn['events']))
    print(f"W{w} games {len(espn['events'])} left_total {res[w]['left_total']:.2f}  " + '  '.join(f"{k} {v['left']:.2f}" for k, v in sorted(wk.items(), key=lambda x: -x[1]['left'])))
json.dump(res, open(OUT, 'w'), indent=1)
