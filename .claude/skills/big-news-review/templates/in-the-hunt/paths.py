"""Replays road_to_glory.py's exact random stream (same seed, same draw order) and tallies, for each
hunter, the Week 14 results behind every simulation where that hunter made the playoffs."""
import json, random, statistics, collections
from common import *
N = 100_000; LAST = 14; PLAYOFF = LEAGUE['settings']['playoff_teams']
random.seed(WEEK)
scores = {rid: [] for rid in ROSTERS}
for w in range(1, WEEK + 1):
    for t in matchups(w): scores[t['roster_id']].append(t['points'])
league_mean = statistics.mean(s for v in scores.values() for s in v)
resid = [s - statistics.mean(v) for v in scores.values() for s in v]
sigma = statistics.pstdev(resid) * (len(resid) / (len(resid) - len(scores))) ** 0.5
K = 3; mu = {rid: (sum(v) + K * league_mean) / (len(v) + K) for rid, v in scores.items()}
base = {}
for w in range(1, WEEK + 1):
    for a, b in pairs(w):
        for x, y in ((a, b), (b, a)):
            r = base.setdefault(x['roster_id'], [0, 0.0]); r[1] += x['points']
            if x['points'] > y['points']: r[0] += 1
sched = {w: [(a['roster_id'], b['roster_id']) for a, b in pairs(w)] for w in range(WEEK + 1, LAST + 1)}
RID = {v: k for k, v in NICK.items()}
HUNT = ['Hegs', 'Jake', 'Conor', 'Scody', 'Dara']
made = collections.Counter(); games_won = collections.Counter()
ways = {h: collections.Counter() for h in HUNT}
GAMES = [('Hegs', 'Dano'), ('Scody', 'Jake'), ('Conor', 'Tom'), ('Ian', 'Dara')]
for _ in range(N):
    wins = {r: base[r][0] for r in ROSTERS}; pf = {r: base[r][1] for r in ROSTERS}; won = {}
    for w, games in sched.items():
        for a, b in games:
            sa, sb = random.gauss(mu[a], sigma), random.gauss(mu[b], sigma)
            pf[a] += sa; pf[b] += sb
            win = a if sa > sb else b; wins[win] += 1; won[NICK[win]] = True
    order = sorted(ROSTERS, key=lambda r: (-wins[r], -pf[r]))
    top = {NICK[r] for r in order[:PLAYOFF]}
    winners = tuple(x if won.get(x) else y for x, y in GAMES)
    for g in winners: games_won[g] += 1
    for h in HUNT:
        if h in top:
            made[h] += 1
            others = tuple(sorted(top & set(HUNT) - {h}))
            ways[h][(winners, others)] += 1
o = json.load(open(os.path.join(D, f'odds{WEEK}.json')))
for h in HUNT:
    assert made[h] == o['teams'][str(RID[h])]['n_playoff'], (h, made[h])
print('replay matches odds13 n_playoff for all five')
print('game win counts', dict(games_won))
out = {'n': N, 'games_won': dict(games_won), 'made': dict(made), 'ways': {}}
for h in HUNT:
    rows = [dict(winners=list(k[0]), alongside=list(k[1]), n=v) for k, v in ways[h].most_common()]
    out['ways'][h] = rows
    print(h, made[h]); [print('   ', r['n'], r['winners'], 'with', r['alongside']) for r in rows[:6]]
json.dump(out, open(os.path.join(D, f'paths{WEEK}.json'), 'w'), indent=1)

# routes: the three chaser games only, with how often each combination happens at all and how often the hunter gets in on it
random.seed(WEEK)
combo_all = collections.Counter(); combo_in = {h: collections.Counter() for h in HUNT}
for _ in range(N):
    wins = {r: base[r][0] for r in ROSTERS}; pf = {r: base[r][1] for r in ROSTERS}; won = {}
    for w, games in sched.items():
        for a, b in games:
            sa, sb = random.gauss(mu[a], sigma), random.gauss(mu[b], sigma)
            pf[a] += sa; pf[b] += sb
            win = a if sa > sb else b; wins[win] += 1; won[NICK[win]] = True
    order = sorted(ROSTERS, key=lambda r: (-wins[r], -pf[r]))
    top = {NICK[r] for r in order[:PLAYOFF]}
    key = tuple(x if won.get(x) else y for x, y in GAMES[1:])
    combo_all[key] += 1
    for h in HUNT:
        if h in top: combo_in[h][key] += 1
out['routes'] = {h: [dict(winners=list(k), happens=combo_all[k], hunter_in=combo_in[h][k]) for k in sorted(combo_all, key=lambda k: -combo_in[h][k])] for h in HUNT}
json.dump(out, open(os.path.join(D, f'paths{WEEK}.json'), 'w'), indent=1)
print('\nROUTES (Scody/Jake winner, Conor/Tom winner, Ian/Dara winner): happens, hunter in')
for h in HUNT[1:]:
    print(h)
    for r in out['routes'][h]:
        if r['hunter_in']: print(f"   {'/'.join(r['winners']):18} happens {r['happens']:6}  in {r['hunter_in']:6}  = {100*r['hunter_in']/r['happens']:5.1f}% of that route, {100*r['hunter_in']/N:4.1f}% overall")
