"""Every week 1..9: best legal lineups (bench), Nobody, thirty-point starters, flips.

Checks the rebuilt logic against figures already published on the Week 8 page.
"""
import json
from common import *

SLOTS = LEAGUE['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
TX = txs()

def adds_for(rid):
    out = {}
    for t in TX:
        if t['status'] == 'complete':
            for pid, r in (t.get('adds') or {}).items():
                if r == rid:
                    out.setdefault(pid, []).append(t['status_updated'])
    return out

def best_lineup(w, t, KO):
    rid, starters, pp = t['roster_id'], t['starters'], t['players_points']
    adds = adds_for(rid)
    kick = lambda pid: (KO.get(pteam_w(pid, w)) or {}).get('ko')
    def ok(pid, i):
        # the latest add of this player to this roster that happened before the slot or his own game locked
        week_end = max(k['ko'] for k in KO.values()).timestamp() * 1000 + 86400000
        prior = [x for x in adds.get(pid, []) if x < week_end]
        if not prior:
            return True
        a = max(prior)
        a = ts(a)
        k = kick(pid)
        if k is not None and a >= k:
            return False
        inc = starters[i]
        if inc and inc != '0' and inc != pid:
            ki = kick(inc)
            if ki is not None and a >= ki:
                return False
        return True
    best = [-1.0, None]
    def dfs(i, used, tot, pick):
        if i == len(SLOTS):
            if tot > best[0] + 1e-9:
                best[0], best[1] = tot, list(pick)
            return
        opts = [p for p in t['players'] if p not in used and ppos(p) in ELIG[SLOTS[i]] and ok(p, i)]
        if not opts:
            dfs(i + 1, used, tot, pick + [None]); return
        for p in opts:
            used.add(p); dfs(i + 1, used, tot + pp.get(p, 0), pick + [p]); used.discard(p)
    dfs(0, set(), 0.0, [])
    return round(best[0], 2), best[1]

# a player's NFL team in week w: the team whose game his stats line belongs to, else his current team
def pteam_w(pid, w):
    return pteam(pid)

def nobody(w):
    st = load(f'stats{w}.json')
    ros = {p for t in matchups(w) for p in t['players']}
    pool = {}
    for pid, s in st.items():
        if pid in ros or pid not in PLAYERS:
            continue
        pos = ppos(pid)
        if pos in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'):
            pool.setdefault(pos, []).append((score(s), pid))
    for v in pool.values():
        v.sort(reverse=True)
    fl = max(pool['RB'][2], pool['WR'][2])
    lineup = [('QB', pool['QB'][0]), ('RB', pool['RB'][0]), ('RB', pool['RB'][1]), ('WR', pool['WR'][0]), ('WR', pool['WR'][1]),
              ('TE', pool['TE'][0]), ('FLEX', fl), ('K', pool['K'][0]), ('DEF', pool['DEF'][0])]
    return round(sum(x[1][0] for x in lineup), 2), lineup

if __name__ == '__main__':
    out = {}
    for w in range(1, WEEK + 1):
        KO = kickoffs(w)
        ms = matchups(w)
        opp = {}
        for a, b in pairs(w):
            opp[a['roster_id']], opp[b['roster_id']] = b, a
        teams = {}
        for t in ms:
            b, pick = best_lineup(w, t, KO)
            o = opp[t['roster_id']]
            teams[t['roster_id']] = dict(scored=t['points'], best=b, left=round(b - t['points'], 2),
                                         flip=t['points'] < o['points'] and b > o['points'])
        nb, _ = nobody(w)
        thirty = sorted(((p, pname(pid), NICK[t['roster_id']]) for t in ms for pid, p in t['players_points'].items() if pid in t['starters'] and p >= 30), reverse=True)
        top = max(ms, key=lambda t: t['points'])
        out[w] = dict(left_total=round(sum(v['left'] for v in teams.values()), 2), teams=teams, nobody=nb,
                      top=(top['points'], NICK[top['roster_id']]), thirty=thirty, flips=[NICK[r] for r, v in teams.items() if v['flip']])
        print(w, 'left', out[w]['left_total'], 'nobody', nb, 'top', out[w]['top'], 'thirty', len(thirty), 'flips', out[w]['flips'])
    json.dump(out, open(os.path.join(D, f'season{WEEK}.json'), 'w'), indent=1)
    # published on the Week 8 page
    PUB_LEFT = {1: 181.08, 2: 127.68, 3: 177.28, 4: 202.46, 5: 75.96, 6: 123.24, 7: 170.60, 8: 130.90, 9: 108.36}
    PUB_NB = {1: 175.64, 2: 190.38, 3: 178.76, 4: 212.18, 5: 176.08, 6: 197.06, 7: 194.38, 8: 203.14, 9: 206.86}
    PUB_W8 = {'Jake': 126.28, 'Hegs': 175.10, 'Dano': 115.76, 'Ian': 94.72, 'Gorvel': 139.38, 'Dara': 119.48, 'Conor': 115.78, 'Scody': 157.04, 'Jack': 158.16, 'Tom': 124.66}
    for w in PUB_LEFT:
        print('week', w, 'left', out[w]['left_total'], 'published', PUB_LEFT[w], 'OK' if abs(out[w]['left_total'] - PUB_LEFT[w]) < 0.005 else 'DIFF',
              '| nobody', out[w]['nobody'], PUB_NB[w], 'OK' if abs(out[w]['nobody'] - PUB_NB[w]) < 0.005 else 'DIFF')
    for rid, v in out[8]['teams'].items():
        if abs(v['best'] - PUB_W8[NICK[rid]]) > 0.005:
            print('W8 best DIFF', NICK[rid], v['best'], PUB_W8[NICK[rid]])
