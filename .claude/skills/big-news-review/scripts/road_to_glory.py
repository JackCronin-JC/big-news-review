"""Road to Glory: playoff odds from 100,000 simulated finishes of the weeks left (13-14 after Week 12).

Each team's weekly score is drawn from a normal distribution: its season mean
(Weeks 1 to WEEK) shrunk three weeks' worth toward the league mean, with the league's
pooled week-to-week spread. Top 6 make the playoffs, top 2 get a bye; ties on
wins are broken on points for, as Sleeper does.
"""
import json, random, statistics
from common import *

N = 100_000
LAST = 14
PLAYOFF, BYE = LEAGUE['settings']['playoff_teams'], 2
random.seed(WEEK)

scores = {rid: [] for rid in ROSTERS}
for w in range(1, WEEK + 1):
    for t in matchups(w):
        scores[t['roster_id']].append(t['points'])
league_mean = statistics.mean(s for v in scores.values() for s in v)
resid = [s - statistics.mean(v) for v in scores.values() for s in v]
sigma = statistics.pstdev(resid) * (len(resid) / (len(resid) - len(scores))) ** 0.5
K = 3
mu = {rid: (sum(v) + K * league_mean) / (len(v) + K) for rid, v in scores.items()}

base = {}
for w in range(1, WEEK + 1):
    for a, b in pairs(w):
        for x, y in ((a, b), (b, a)):
            r = base.setdefault(x['roster_id'], [0, 0.0])
            r[1] += x['points']
            if x['points'] > y['points']:
                r[0] += 1
sched = {w: [(a['roster_id'], b['roster_id']) for a, b in pairs(w)] for w in range(WEEK + 1, LAST + 1)}

made = {rid: 0 for rid in ROSTERS}
bye = dict(made); first = dict(made); last = dict(made)
pos_count = {rid: [0] * 10 for rid in ROSTERS}
# next-week leverage: playoff odds given a win or loss next week; and given 0, 1 or 2 wins in the last two weeks
w10 = {rid: {'win': [0, 0], 'loss': [0, 0]} for rid in ROSTERS}
byw = {rid: [[0, 0] for _ in range(len(range(WEEK + 1, LAST + 1)) + 1)] for rid in ROSTERS}
seed_count = {rid: [0] * 10 for rid in ROSTERS}
cond = {}
byb = {rid: [0] * (len(range(WEEK + 1, LAST + 1)) + 1) for rid in ROSTERS}
for _ in range(N):
    wins = {rid: base[rid][0] for rid in ROSTERS}
    pf = {rid: base[rid][1] for rid in ROSTERS}
    res10 = {}
    resw = {}
    nw = {rid: 0 for rid in ROSTERS}
    for w, games in sched.items():
        for a, b in games:
            sa, sb = random.gauss(mu[a], sigma), random.gauss(mu[b], sigma)
            pf[a] += sa; pf[b] += sb
            win = a if sa > sb else b
            wins[win] += 1
            nw[win] += 1
            resw[(w, a)] = win == a; resw[(w, b)] = win == b
            if w == WEEK + 1:
                res10[a] = win == a; res10[b] = win == b
    order = sorted(ROSTERS, key=lambda r: (-wins[r], -pf[r]))
    for i, rid in enumerate(order):
        pos_count[rid][i] += 1
        k = 'win' if res10[rid] else 'loss'
        w10[rid][k][1] += 1
        byw[rid][nw[rid]][1] += 1
        if i < PLAYOFF:
            byw[rid][nw[rid]][0] += 1
            made[rid] += 1
            w10[rid][k][0] += 1
        if i < BYE:
            bye[rid] += 1
            byb[rid][nw[rid]] += 1
    first[order[0]] += 1
    for (w, r), won in resw.items():
        c = cond.setdefault(f'{w}:{NICK[r]}:{"W" if won else "L"}', {n: [0, 0, 0] for n in NICK.values()})
        for i, rid in enumerate(order):
            c[NICK[rid]][2] += 1
            if i < PLAYOFF: c[NICK[rid]][0] += 1
            if i == 0: c[NICK[rid]][1] += 1
    last[order[-1]] += 1

out = {}
for rid in ROSTERS:
    out[rid] = dict(nick=NICK[rid], team=team_name(rid), wins=base[rid][0], losses=WEEK - base[rid][0], by_wins=[(round(100 * a / b, 1) if b else None, b) for a, b in byw[rid]], by_wins_n=[a for a, b in byw[rid]], bye_by_wins_n=byb[rid], pf=round(base[rid][1], 2),
                    mu=round(mu[rid], 2), playoff=round(100 * made[rid] / N, 1), bye=round(100 * bye[rid] / N, 1),
                    first=round(100 * first[rid] / N, 1), last=round(100 * last[rid] / N, 1),
                    if_win=round(100 * w10[rid]['win'][0] / max(1, w10[rid]['win'][1]), 1),
                    if_loss=round(100 * w10[rid]['loss'][0] / max(1, w10[rid]['loss'][1]), 1),
                    positions=[round(100 * c / N, 1) for c in pos_count[rid]],
                    n_playoff=made[rid], n_bye=bye[rid], n_first=first[rid], n_last=last[rid])
meta = dict(n=N, sigma=round(sigma, 2), league_mean=round(league_mean, 2), shrink_weeks=K, weeks_left=list(sched),
            schedule={w: [(NICK[a], NICK[b]) for a, b in g] for w, g in sched.items()})
json.dump(dict(meta=meta, teams=out, cond=cond), open(os.path.join(D, f'odds{WEEK}.json'), 'w'), indent=1)
print(meta)
for rid, v in sorted(out.items(), key=lambda kv: -kv[1]['playoff']):
    print(f"{v['nick']:7} {v['wins']}-{v['losses']} pf {v['pf']:8} mu {v['mu']:7} PLAYOFF {v['playoff']:5}% bye {v['bye']:5}% 1st {v['first']:5}% last {v['last']:5}% | next win {v['if_win']}% loss {v['if_loss']}% | by wins {v['by_wins']} | pos {v['positions'][:7]}")
