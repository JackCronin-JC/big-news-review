"""The routes into the playoffs, for the In the Hunt page.

usage (repo root): BNR_WEEK=N PYTHONPATH=.claude/skills/big-news-review/scripts python3 .claude/skills/in-the-hunt/scripts/paths.py

Replays road_to_glory.py's exact random stream (same seed, same draw order), so every count here
belongs to the same 100,000 simulations as odds{N}.json, and asserts each hunter's playoff count
equals odds{N}.json's n_playoff. Writes paths{N}.json to $BNR_DATA:

- hunters: teams neither clinched nor eliminated in exact{N}.json, most likely first.
- games: the last week's games with a hunter in them. The anchor games (a hunter in every
  simulation) come first; the chaser games follow, ordered by their best hunter's odds.
- games_won: wins per team in those games.
- made: playoff count per hunter.
- ways[h]: every (winners of all games, other hunters in) combination behind h getting in.
- routes[h]: per combination of chaser-game winners, how often it happens and how often h is in.

Only for the last regular-season week: with two or more weeks left the routes multiply, and the
editor decides what the page shows.
"""
import json, random, statistics, collections
from common import *
N = 100_000; LAST = 14; PLAYOFF = LEAGUE['settings']['playoff_teams']
WORDS = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight'}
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
assert len(sched) == 1, f'paths.py covers the last regular-season week only ({len(sched)} weeks left): ask the editor what the page should show'
RID = {v: k for k, v in NICK.items()}
o = json.load(open(os.path.join(D, f'odds{WEEK}.json')))
ex = json.load(open(os.path.join(D, f'exact{WEEK}.json')))['playoff']
OT = {v['nick']: v for v in o['teams'].values()}
HUNT = sorted((n for n in NICK.values() if not ex[n]['clinched'] and not ex[n]['eliminated']), key=lambda n: (-OT[n]['n_playoff'], -OT[n]['pf']))
pairs_last = [(NICK[a], NICK[b]) for a, b in sched[LAST]]
hgames = [g for g in pairs_last if set(g) & set(HUNT)]
best = lambda g: max(OT[n]['n_playoff'] for n in g if n in HUNT)
anchor = [g for g in hgames if best(g) == N and all(OT[n]['n_playoff'] in (0, N) for n in g if n in HUNT)]
chase = sorted((g for g in hgames if g not in anchor), key=lambda g: -best(g))
GAMES = anchor + chase
made = collections.Counter(); games_won = collections.Counter()
ways = {h: collections.Counter() for h in HUNT}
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
    winners = tuple(x if won.get(x) else y for x, y in GAMES)
    key = winners[len(anchor):]
    combo_all[key] += 1
    for g in winners: games_won[g] += 1
    for h in HUNT:
        if h in top:
            made[h] += 1
            ways[h][(winners, tuple(sorted(top & set(HUNT) - {h})))] += 1
            combo_in[h][key] += 1
for h in HUNT:
    assert made[h] == OT[h]['n_playoff'], (h, made[h])
print(f'replay matches odds{WEEK} n_playoff for all {WORDS.get(len(HUNT), len(HUNT))}')
print('hunters', HUNT, '| anchor games', anchor, '| chaser games', chase)
out = {'n': N, 'games_won': dict(games_won), 'made': dict(made), 'ways': {}}
for h in HUNT:
    out['ways'][h] = [dict(winners=list(k[0]), alongside=list(k[1]), n=v) for k, v in ways[h].most_common()]
out['routes'] = {h: [dict(winners=list(k), happens=combo_all[k], hunter_in=combo_in[h][k]) for k in sorted(combo_all, key=lambda k: -combo_in[h][k])] for h in HUNT}
json.dump(out, open(os.path.join(D, f'paths{WEEK}.json'), 'w'), indent=1)
for h in HUNT:
    print(h, made[h])
    for r in out['routes'][h]:
        if r['hunter_in']:
            print(f"   {'/'.join(r['winners']):24} happens {r['happens']:6}  in {r['hunter_in']:6}  = {100 * r['hunter_in'] / r['happens']:5.1f}% of that route")
