"""Exact clinch / elimination check over every win-loss outcome of the games left.

A team is 'clinched' if it makes the top N in every outcome even when it loses every points tiebreak,
'eliminated' if it misses in every outcome even when it wins every tiebreak.
Also: for each team and each own record in the last two weeks, whether it is guaranteed / possible.
"""
import itertools, json
from common import *
LAST = 14
base = {rid: 0 for rid in ROSTERS}
for w in range(1, WEEK + 1):
    for a, b in pairs(w):
        base[(a if a['points'] > b['points'] else b)['roster_id']] += 1
games = [(w, a['roster_id'], b['roster_id']) for w in range(WEEK + 1, LAST + 1) for a, b in pairs(w)]
out = {}
def status(n):
    res = {}
    for rid in ROSTERS:
        ever_in = ever_out = False
        by = {}
        for bits in itertools.product((0, 1), repeat=len(games)):
            wins = dict(base); mine = 0
            for (w, a, b), x in zip(games, bits):
                win = a if x else b
                wins[win] += 1
                if win == rid: mine += 1
            above = sum(1 for r in ROSTERS if r != rid and wins[r] > wins[rid])
            level = sum(1 for r in ROSTERS if r != rid and wins[r] == wins[rid])
            sure = above + level < n      # in even losing every tiebreak
            maybe = above < n             # in if winning every tiebreak
            d = by.setdefault(mine, [True, False])
            d[0] = d[0] and sure; d[1] = d[1] or maybe
            ever_in |= maybe; ever_out |= not sure
        res[NICK[rid]] = dict(clinched=not ever_out, eliminated=not ever_in, by_own_wins={k: dict(guaranteed=v[0], possible=v[1]) for k, v in sorted(by.items())})
    return res
out['playoff'] = status(LEAGUE['settings']['playoff_teams'])
out['bye'] = status(2)
# last place: 'clinched last' = bottom in every outcome even winning every tiebreak
lastq = {}
for rid in ROSTERS:
    always = True; ever = False
    for bits in itertools.product((0, 1), repeat=len(games)):
        wins = dict(base)
        for (w, a, b), x in zip(games, bits):
            wins[a if x else b] += 1
        below = sum(1 for r in ROSTERS if r != rid and wins[r] < wins[rid])
        level = sum(1 for r in ROSTERS if r != rid and wins[r] == wins[rid])
        always = always and below == 0 and level == 0
        ever = ever or below == 0
    lastq[NICK[rid]] = dict(clinched_last_outright=always, can_finish_last=ever)
out['last'] = lastq
json.dump(out, open(os.path.join(D, f'exact{WEEK}.json'), 'w'), indent=1)
for k in ('playoff', 'bye'):
    print(k.upper())
    for nick, v in out[k].items():
        print(f"  {nick:7} clinched={v['clinched']!s:5} eliminated={v['eliminated']!s:5} by own wins:", {w: ('IN' if g['guaranteed'] else ('maybe' if g['possible'] else 'OUT')) for w, g in v['by_own_wins'].items()})
print('LAST', {k: v for k, v in lastq.items() if v['can_finish_last']})
