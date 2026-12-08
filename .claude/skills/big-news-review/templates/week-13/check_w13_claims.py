"""Check every claim on week-13/index.html against the raw Sleeper and ESPN data.

Usage: python3 check_w13_claims.py <site_dir>        (BNR_WEEK=13, scripts/ on PYTHONPATH)

Each claim is a phrase that must appear verbatim in the page's visible text, with every number in it
computed here from the raw files (m*.json, tx*.json, stats13.json, espn13.json, rosters, players), never
copied from facts13.json or the page. Lineup claims ("started A over B") are re-derived and checked for slot
eligibility (flex is WR/RB only) and startability (rostered before both kickoffs). Also: no gendered
pronouns, no Nobody's-team feature, one chip per week on every page, an unbroken footer chain, and a
coverage pass that lists every number on the page that no claim covers.
"""
import html, re, sys
from datetime import timedelta
from common import *

SITE = sys.argv[1]
raw = open(os.path.join(SITE, 'week-13', 'index.html'), encoding='utf-8').read()
body = raw.split('<body id="top">')[1]
def visible(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', s, flags=re.S))))
TXT = visible(body)
W = WEEK
assert W == 13
RID = {v: k for k, v in NICK.items()}
M = {w: {t['roster_id']: t for t in matchups(w)} for w in range(1, W + 1)}
SEASON = load('season13.json')
OD = load('odds13.json'); OT = {v['nick']: v for v in OD['teams'].values()}; N = OD['meta']['n']
EX = load('exact13.json')
f2 = lambda x: f"{x:.2f}"
fails, n_ok, COVER = [], 0, []

def claim(phrase):
    global n_ok
    hits = [m.start() for m in re.finditer(re.escape(phrase), TXT)]
    if hits:
        n_ok += 1
        COVER.extend((h, h + len(phrase)) for h in hits)
    else:
        fails.append(phrase)

def must(cond, msg):
    """An assertion that is reported with the rest instead of stopping the run."""
    global n_ok
    if cond: n_ok += 1
    else: fails.append('ASSERT: ' + msg)

def pid_of(name, pos=None):
    c = [k for k, p in PLAYERS.items() if (p.get('full_name') == name or f"{p.get('first_name')} {p.get('last_name')}" == name)
         and p.get('position') in ((pos,) if pos else ('QB', 'RB', 'WR', 'TE', 'K', 'DEF'))]
    if len(c) > 1:  # duplicate full names (e.g. two Antonio Williams): keep the one on a roster in this league
        on = {p for w in M for t in M[w].values() for p in t['players']}
        c = [k for k in c if k in on]
    assert len(c) == 1, (name, c)
    return c[0]
def pts(w, who, name):
    t = M[w][RID[who]]; pid = pid_of(name)
    assert pid in t['players'], (w, who, name)
    return t['players_points'][pid]
def started(w, who, name):
    return pid_of(name) in M[w][RID[who]]['starters']
def stat(w, name):
    return load(f'stats{w}.json').get(pid_of(name), {})
def opp(w, rid):
    t = M[w][rid]
    return [x for x in M[w].values() if x['matchup_id'] == t['matchup_id'] and x['roster_id'] != rid][0]
def margin(w, who):
    a = M[w][RID[who]]['points']; b = opp(w, RID[who])['points']
    return round(a - b, 2)
def rec(who, weeks):
    r = RID[who]; weeks = list(weeks); wins = sum(1 for w in weeks if M[w][r]['points'] > opp(w, r)['points'])
    return f'{wins}-{len(weeks) - wins}'
def game(w, team):
    k = kickoffs(w)[team]
    return k['pts'], k['opp'], k['opp_pts']
def pc(n, d=N):
    return f'{100 * n / d:.1f}%'
SPELL = {0: 'no', 1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine', 10: 'ten', 11: 'eleven', 12: 'twelve', 13: 'thirteen'}
P_ = lambda w, who, n: f2(pts(w, who, n))
wd = lambda dt: dt.strftime('%a')

# ---------------- lineup legality: "started A over B" ----------------
SLOTS = LEAGUE['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
assert SLOTS == ['QB', 'RB', 'RB', 'WR', 'WR', 'TE', 'WRRB_FLEX', 'K', 'DEF']
TX = txs()
import functools
@functools.lru_cache(None)
def KOS(w):
    return kickoffs(w)
@functools.lru_cache(None)
def last_add(w, rid, pid):
    KO = KOS(w)
    week_end = max(k['ko'] for k in KO.values()).timestamp() * 1000 + 86400000
    adds = [t['status_updated'] for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid) == rid and t['status_updated'] < week_end]
    return max(adds) if adds else None
def startable(w, rid, pid, slot_i):
    KO = KOS(w)
    la = last_add(w, rid, pid)
    if la is None: return True
    a = ts(la)
    k = KO.get(pteam(pid))
    if k and a >= k['ko']: return False
    inc = M[w][rid]['starters'][slot_i]
    ki = KO.get(pteam(inc))
    return not (ki and a >= ki['ko'])
def swap(w, who, a_started, b_benched):
    """A started in some slot, B on the bench; B could legally have taken A's slot. Returns B - A."""
    rid = RID[who]; t = M[w][rid]
    pa, pb = pid_of(a_started), pid_of(b_benched)
    assert pa in t['starters'] and pb in t['players'] and pb not in t['starters'], (w, who, a_started, b_benched)
    i = t['starters'].index(pa)
    assert ppos(pb) in ELIG[SLOTS[i]], ('illegal slot', w, who, b_benched, SLOTS[i])
    assert startable(w, rid, pb, i), ('not startable', w, who, b_benched)
    return round(t['players_points'][pb] - t['players_points'][pa], 2)
def best_lineup(w, rid):
    """Independent best legal lineup: any rostered player, own position or flex, startable for that slot."""
    t = M[w][rid]
    order = sorted(range(9), key=lambda i: SLOTS[i] == 'WRRB_FLEX')
    best = [-1.0]
    def go(k, used, total):
        if k == 9:
            best[0] = max(best[0], total); return
        i = order[k]
        c = [p for p in t['players'] if p not in used and ppos(p) in ELIG[SLOTS[i]] and startable(w, rid, p, i)]
        if not c: return go(k + 1, used, total)
        for p in c:
            go(k + 1, used | {p}, total + t['players_points'][p])
    go(0, frozenset(), 0.0)
    return round(best[0], 2)
def moved(who, kind, name):
    out = []
    for t in TX:
        if t['status'] != 'complete' or t['type'] == 'trade': continue
        d = t.get('adds' if kind == 'add' else 'drops') or {}
        for p, r in d.items():
            if r == RID[who] and pname(p) == name: out.append(ts(t['status_updated']))
    return out

pts_all = {w: {NICK[r]: t['points'] for r, t in M[w].items()} for w in M}
avg = {w: round(sum(t['points'] for t in M[w].values()) / 10, 2) for w in range(1, W + 1)}
allstarts = sorted(((t['players_points'][p], pname(p), ppos(p), NICK[r], w) for w in range(1, W + 1) for r, t in M[w].items() for p in t['starters']), reverse=True)
w12 = open(os.path.join(SITE, 'week-12', 'index.html'), encoding='utf-8').read()
w12t = visible(w12.split('<body id="top">')[1])
w9 = open(os.path.join(SITE, 'week-9', 'index.html'), encoding='utf-8').read()

# ---------------- hero and tiles ----------------
dara, tom, jake, jack, gorvel = (M[13][RID[n]]['points'] for n in ('Dara', 'Tom', 'Jake', 'Jack', 'Gorvel'))
must(avg[13] == min(avg.values()) and sorted(avg.values())[1] == avg[6], 'Week 13 average is the lowest of the season')
claim(f"Week 13 was the lowest-scoring week of the season: the league averaged {f2(avg[13])}.")
low = sorted((t['points'], NICK[r], w) for w in M for r, t in M[w].items())
must(low[0] == (dara, 'Dara', 13) and low[1] == (75.96, 'Dano', 3), 'Dara 68.90 is the lowest score of the season, Dano 75.96 in Week 3 the one before')
claim(f"Dara scored {f2(dara)}, the lowest score by anyone all season.")
winners = sorted((max(a['points'], b['points']), w) for w in M for a, b in pairs(w))
must(winners[0] == (tom, 13) and winners[1] == (88.46, 2), 'Tom 88.06 is the lowest winning score, Gorvel 88.46 in Week 2 the one before')
ktom = pts(13, 'Tom', 'Cam Little'); assert started(13, 'Tom', 'Cam Little')
claim(f"Tom won with {f2(tom)}, the lowest winning score of the season, with a kicker on −{f2(-ktom)}.")
chase = pts(13, 'Jack', "Ja'Marr Chase"); assert started(13, 'Jack', "Ja'Marr Chase")
JJA = ["Ja'Marr Chase", 'Sam LaPorta', "D'Andre Swift"]; JJB = ['James Cook III', 'Zay Flowers']
for w in range(5, 13):
    assert opp(w, RID['Jack'])['roster_id'] != RID['Jake']
assert opp(4, RID['Jack'])['roster_id'] == RID['Jake'] and opp(13, RID['Jack'])['roster_id'] == RID['Jake']
claim(f"Jack beat Jake {f2(jack)} to {f2(jake)} in the first meeting since the trade, and Ja'Marr Chase, Jake's old receiver, scored {f2(chase)} of it.")
tr5 = [t for t in TX if t['type'] == 'trade' and t['status'] == 'complete' and set(t['roster_ids']) == {RID['Jack'], RID['Jake']}]
assert len(tr5) == 1 and pid_of("Ja'Marr Chase") in tr5[0]['adds'] and tr5[0]['adds'][pid_of("Ja'Marr Chase")] == RID['Jack'] and tr5[0]['_leg'] in (5, 6)
ratio = OT['Jake']['n_playoff'] / N / 0.211
must(1.95 < ratio < 2.1 and OT['Jake']['n_playoff'] / N > 0.4, 'Jake went from 21.1% to 42.7%, a doubling')
claim("Jake lost and Jake's playoff chance doubled.")
cb = {n: best_lineup(13, RID[n]) for n in NICK.values()}
BJ = SEASON['13']['teams']  # cross-check of the independent optimiser against bench_all.py
for n in NICK.values():
    must(abs(cb[n] - BJ[str(RID[n])]['best']) < 0.005, f'best lineup for {n}: {cb[n]} vs bench_all {BJ[str(RID[n])]["best"]}')
conor_tate = swap(13, 'Conor', 'Amon-Ra St. Brown', 'Carnell Tate'); conor_shakir = swap(13, 'Conor', 'Kyren Williams', 'Khalil Shakir')
assert conor_tate == 19.6 and conor_shakir == 17.5
assert started(13, 'Conor', 'Kyren Williams') and SLOTS[M[13][RID['Conor']]['starters'].index(pid_of('Kyren Williams'))] == 'WRRB_FLEX'
tate12 = pts(12, 'Conor', 'Carnell Tate'); assert not started(12, 'Conor', 'Carnell Tate') and not started(13, 'Conor', 'Carnell Tate')
conor_best = round(M[13][RID['Conor']]['points'] + conor_tate + conor_shakir, 2)
assert conor_best == cb['Conor'] == 122.80
claim("Conor left Carnell Tate on the bench for the second week running, and this time it cost a game.")
ranked = sorted(pts_all[13].values())
dano_pf = {n: round(sum(pts_all[w][n] for w in range(1, W + 1)), 2) for n in NICK.values()}
rank_pf = sorted(dano_pf, key=dano_pf.get, reverse=True)
must(rank_pf.index('Dano') == 8 and EX['playoff']['Dano']['clinched'] and rec('Dano', range(1, 14)) == '8-5', 'Dano clinched with the ninth-most points')
claim("Dano clinched a playoff place with the ninth-most points in the league.")
gap = round(dano_pf['Gorvel'] - dano_pf['Jack'], 2); assert gap == 0.14
claim(f"Jack and Gorvel are {f2(gap)} points apart after {W} weeks, and play each other for the 1 seed.")
assert OD['meta']['schedule']['14'].count(['Jack', 'Gorvel']) == 1
hunt = sorted(n for n in NICK.values() if not EX['playoff'][n]['clinched'] and not EX['playoff'][n]['eliminated'])
assert hunt == ['Conor', 'Dara', 'Hegs', 'Jake', 'Scody'] and sum(1 for n in NICK.values() if EX['playoff'][n]['clinched']) == 4
claim("One week left, two places, five teams in the hunt, and each of them now has a hunt of their own, with animals, on a new page: In the Hunt.")
# tiles
claim(f"{f2(dara)} DARA'S TOTAL the lowest score by anyone all season")
claim(f"{f2(tom)} TOM'S WINNING SCORE the lowest winning score of the season, kicker on −{f2(-ktom)}")
claim(f"{f2(chase)} CHASE v JAKE Jake's old receiver, in Jack's {f2(margin(13, 'Jack'))} win")
claim(f"{f2(gap)} JACK v GORVEL points between them after {W} weeks, and they meet for the 1 seed")

# ---------------- team sheet ----------------
started13 = [(t['players_points'][p], pname(p), ppos(p), NICK[r], pteam(p)) for r, t in M[13].items() for p in t['starters']]
def best(pos): return max(x for x in started13 if x[2] == pos)
E13 = load('espn13.json')
byes = {t['abbreviation'] for t in E13['week']['teamsOnBye']} if isinstance(E13['week'], dict) and 'teamsOnBye' in E13['week'] else set()
assert byes == {'BAL', 'IND', 'LV', 'NYJ'}
# the Purdy line
pu = stat(13, 'Brock Purdy'); assert best('QB')[1:4] == ('Brock Purdy', 'QB', 'Jake')
assert game(13, 'SF') == (33, 'NYG', 23) and not kickoffs(13)['SF']['home']
cwb = pts(13, 'Jake', 'Caleb Williams'); assert not started(13, 'Jake', 'Caleb Williams')
jb = best_lineup(13, RID['Jake']); assert jb == jake
claim(f"{int(pu['pass_cmp'])} of {int(pu['pass_att'])} for {int(pu['pass_yd'])} yards and {SPELL[int(pu['pass_td'])]} touchdowns in San Francisco's {game(13, 'SF')[0]}-{game(13, 'SF')[2]} win in New York: {f2(best('QB')[0])}, the best quarterback score anyone started.")
claim(f"Jake had Caleb Williams on the bench with {f2(cwb)} and picked the right one. Jake picked the right everyone, in fact: Jake left {f2(jb - jake)} on the bench, and lost to Jack by {f2(margin(13, 'Jack'))}.")
# Charbonnet
ch = stat(13, 'Zach Charbonnet'); assert best('RB')[1:4] == ('Zach Charbonnet', 'RB', 'Gorvel')
assert game(13, 'SEA') == (36, 'DAL', 10) and kickoffs(13)['SEA']['home'] and wd(kickoffs(13)['SEA']['ko'] - timedelta(hours=5)) == 'Mon'
assert max(k['ko'] for k in kickoffs(13).values()) == kickoffs(13)['SEA']['ko']
lawr = pts(13, 'Tom', 'Trevor Lawrence'); la = stat(13, 'Trevor Lawrence')
assert game(13, 'JAX') == (9, 'CHI', 27) and not kickoffs(13)['JAX']['home'] and la['pass_int'] == 3
gt = [t for t in TX if t['type'] == 'trade' and t['status'] == 'complete' and set(t['roster_ids']) == {RID['Gorvel'], RID['Tom']}]
assert len(gt) == 1 and gt[0]['adds'][pid_of('Zach Charbonnet')] == RID['Gorvel'] and gt[0]['adds'][pid_of('Trevor Lawrence')] == RID['Tom'] and ts(gt[0]['status_updated']).strftime('%Y-%m-%d') == '2026-11-15'
gstreak = 0
for w in range(13, 0, -1):
    if margin(w, 'Gorvel') > 0: gstreak += 1
    else: break
assert gstreak == 9 and rec('Gorvel', range(5, 14)) == '9-0' and margin(4, 'Gorvel') < 0
claim(f"{int(ch['rush_att'])} carries for {int(ch['rush_yd'])} yards and {SPELL[int(ch['rush_td'])]} touchdowns, plus {SPELL[int(ch['rec'])]} catches for {int(ch['rec_yd'])} yards, in Seattle's {game(13, 'SEA')[0]}-{game(13, 'SEA')[2]} win over Dallas on Monday night: {f2(best('RB')[0])}, the best running back score anyone started.")
claim(f"Charbonnet is the one Gorvel got from Tom for Trevor Lawrence in Week 10. Lawrence threw {SPELL[int(la['pass_int'])]} interceptions in Jacksonville's {game(13, 'JAX')[2]}-{game(13, 'JAX')[0]} defeat in Chicago and scored {f2(lawr)} for Tom. For one week, Gorvel won a trade. Gorvel also won the game, by {f2(margin(13, 'Gorvel'))} over Ian: {SPELL[gstreak]} wins in a row.")
# Jefferson
jf = stat(13, 'Justin Jefferson'); assert best('WR')[1:4] == ('Justin Jefferson', 'WR', 'Jack') and best('WR')[0] == max(x[0] for x in started13)
wr_all = sorted((x[0] for x in allstarts if x[2] == 'WR'), reverse=True)
assert wr_all.index(best('WR')[0]) == 3
assert game(13, 'MIN') == (30, 'CAR', 17) and kickoffs(13)['MIN']['home']
assert jack == max(pts_all[13].values())
claim(f"{int(jf['rec'])} catches from {int(jf['rec_tgt'])} targets for {int(jf['rec_yd'])} yards and a touchdown in Minnesota's {game(13, 'MIN')[0]}-{game(13, 'MIN')[2]} win over Carolina: {f2(best('WR')[0])}, the best score anyone started this week, and the fourth-best by a receiver all season.")
claim(f"Ja'Marr Chase added {f2(chase)} in the other receiver slot: Jefferson and Chase scored {f2(best('WR')[0] + chase)} between them, against the team that used to own one of them. Jack's {f2(jack)} was the top score of the week.")
# Likely
lk = stat(13, 'Isaiah Likely'); assert best('TE')[1:4] == ('Isaiah Likely', 'TE', 'Dano') and game(13, 'NYG') == (23, 'SF', 33) and kickoffs(13)['NYG']['home']
claim(f"{SPELL[int(lk['rec'])].capitalize()} catches from {int(lk['rec_tgt'])} targets for {int(lk['rec_yd'])} yards and a touchdown in New York's {game(13, 'NYG')[2]}-{game(13, 'NYG')[0]} defeat to San Francisco, the same game as Purdy: {f2(best('TE')[0])}, the best tight end score anyone started.")
assert (lk['rec'], lk['rec_tgt'], lk['rec_td']) == (7, 11, 1)
claim(f"Dano beat Dara by {f2(margin(13, 'Dano'))} and clinched a playoff place with the ninth-most points in the league.")
# Reichard
rc = stat(13, 'Will Reichard'); assert best('K')[1:4] == ('Will Reichard', 'K', 'Scody') and (rc['fgm'], rc['fga'], rc['fgm_lng'], rc['xpm']) == (3, 4, 45, 3)
assert game(13, 'MIN') == (30, 'CAR', 17)
kscore = {NICK[r]: sum(M[w][r]['players_points'][M[w][r]['starters'][7]] for w in range(1, W + 1)) for r in M[1]}
assert max(kscore, key=kscore.get) == 'Scody' and all(ppos(M[w][RID['Scody']]['starters'][7]) == 'K' for w in M)
kmin = min(x for x in started13 if x[2] == 'K'); assert kmin[1:4] == ('Cam Little', 'K', 'Tom') and kmin[0] == ktom
claim(f"Three field goals from four, the longest from {int(rc['fgm_lng'])}, and three extra points in Minnesota's {game(13, 'MIN')[0]}-{game(13, 'MIN')[2]} win over Carolina: {f2(best('K')[0])}, the best kicker score anyone started.")
claim(f"Scody's kickers have scored {f2(kscore['Scody'])} this season, the most in the league. The worst kicker score anyone started was Cam Little's −{f2(-kmin[0])}, for Tom, who won anyway.")
# Green Bay
gbs = stat(13, 'Green Bay Packers'); assert best('DEF')[1:4] == ('Green Bay Packers', 'DEF', 'Scody') and (gbs['sack'], gbs['int'], gbs['fum_rec']) == (4, 1, 1)
assert game(13, 'GB') == (33, 'NO', 20) and not kickoffs(13)['GB']['home']
gb_add = [t for t in TX if t['status'] == 'complete' and pid_of('Green Bay Packers', 'DEF') in (t.get('adds') or {}) and (t['adds'][pid_of('Green Bay Packers', 'DEF')] == RID['Scody'])]
assert len(gb_add) == 1 and gb_add[0]['type'] == 'free_agent' and wd(ts(gb_add[0]['status_updated'])) == 'Wed'
wv = [t for t in TX if t['status'] == 'complete' and t['type'] == 'waiver' and wd(ts(t['status_updated'])) == 'Wed' and ts(t['status_updated']).strftime('%Y-%m-%d') == '2026-12-02']
wv_t = max(t['status_updated'] for t in wv)
gap_ms = gb_add[0]['status_updated'] - wv_t
assert 8 * 60000 <= gap_ms < 9 * 60000, gap_ms
alg = [t for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid_of('Tyler Allgeier')) == RID['Scody'] and ts(t['status_updated']).strftime('%Y-%m-%d') >= '2026-11-30']
assert len(alg) == 1 and wd(ts(alg[0]['status_updated'])) == 'Fri' and ts(alg[0]['status_updated']).strftime('%H') >= '17'
assert [rec('Scody', [w]) for w in (9, 10, 11, 12)] == ['0-1'] * 4 and rec('Scody', [8]) == '1-0'
claim(f"Four sacks, an interception and a fumble recovery in Green Bay's {game(13, 'GB')[0]}-{game(13, 'GB')[2]} win in New Orleans: {f2(best('DEF')[0])}, the best defence score anyone started.")
claim(f"Scody signed Green Bay as a free agent on Wednesday morning, eight minutes after the waivers ran, Tyler Allgeier on Friday night and Andrei Iosivas on Sunday afternoon. Allgeier scored {P_(13, 'Scody', 'Tyler Allgeier')} and Iosivas {P_(13, 'Scody', 'Andrei Iosivas')}. Scody's three new arrivals scored {f2(best('DEF')[0] + pts(13, 'Scody', 'Tyler Allgeier') + pts(13, 'Scody', 'Andrei Iosivas'))} between them, and Scody beat Conor by {f2(margin(13, 'Scody'))}. Scody had lost four in a row.")
assert started(13, 'Scody', 'Tyler Allgeier') and started(13, 'Scody', 'Green Bay Packers')

# pills and "Started by" lines on the team sheet
for team_, who_, val in ((team_name(RID['Jake']), 'Jake', best('QB')[0]), (team_name(RID['Gorvel']), 'Gorvel', best('RB')[0]), (team_name(RID['Jack']), 'Jack', best('WR')[0]),
                         (team_name(RID['Dano']), 'Dano', best('TE')[0]), (team_name(RID['Scody']), 'Scody', best('K')[0]), (team_name(RID['Scody']), 'Scody', best('DEF')[0])):
    claim(f"Started by {team_} {f2(val)}")

# ---------------- stories ----------------
# the one-line score headers of each story
tn = lambda n: team_name(RID[n])
claim(f"STORY OF THE WEEK {tn('Jack')} {f2(jack)} · {tn('Jake')} {f2(jake)}")
claim(f"THE WOODEN SPOON D'Andre Spliff · {owner(RID['Dara'])}")
claim(f"{tn('Conor')} · {owner(RID['Conor'])} TATE EXPECTATIONS")
claim(f"{tn('Dano')} {f2(M[13][RID['Dano']]['points'])} · {tn('Dara')} {f2(dara)}")
claim(f"{tn('Tom')} {f2(tom)} · {tn('Hegs')} {f2(M[13][RID['Hegs']]['points'])}")
claim(f"{tn('Scody')} {f2(M[13][RID['Scody']]['points'])} · {tn('Conor')} {f2(M[13][RID['Conor']]['points'])}")
claim(f"Arizona {game(13, 'ARI')[0]} · Philadelphia {game(13, 'ARI')[2]} · Sunday afternoon")
claim(f"Every trade this season, scored from the week it took effect to Week {W}")
claim(f"{tn('Jack')} ⇄ {tn('Jake')} · Week {W - 5 + 1} of the deal")
claim(f"{tn('Gorvel')} ⇄ {tn('Tom')} · Week 10")
claim(f"{tn('Gorvel')} ⇄ {tn('Dara')} · Seven weeks in")
assert W - 7 + 1 == 7
# JAKE
assert game(13, 'CIN') == (10, 'CLE', 27)
cs = stat(13, "Ja'Marr Chase")
cook = pts(13, 'Jake', 'James Cook III'); flow = pts(13, 'Jake', 'Zay Flowers'); assert pteam(pid_of('Zay Flowers')) in byes and flow == 0
assert best('WR')[0] == pts(13, 'Jack', 'Justin Jefferson')
claim(f"Ja'Marr Chase, traded by Jake to Jack in Week 5, caught {int(cs['rec'])} of {int(cs['rec_tgt'])} targets for {int(cs['rec_yd'])} yards against Jake: {f2(chase)}. Jack won by {f2(margin(13, 'Jack'))}.")
claim(f"Jake's two from the deal scored {f2(cook + flow)}, all of it James Cook's, because Zay Flowers's Baltimore had a bye.")
claim(f"Justin Jefferson added {P_(13, 'Jack', 'Justin Jefferson')}, the best score of the week, and Jack's {f2(jack)} was the top score of the week.")
claim(f"Brock Purdy's {f2(best('QB')[0])} was the best quarterback score of the week, Caleb Williams was rightly on the bench, and Jake left {f2(jb - jake)} there. Jake's best possible lineup was Jake's lineup. It lost by {f2(margin(13, 'Jack'))}.")
jj = [margin(w, 'Jack') > 0 for w in (4, 13)]
assert jj == [True, True]
claim("Jack is 2-0 against Jake this season, and would like that framed.")
hunt4 = {n: OT[n]['n_playoff'] for n in ('Jake', 'Conor', 'Scody', 'Dara')}
assert max(hunt4, key=hunt4.get) == 'Jake' and max(dano_pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')) == dano_pf['Jake']
assert all(rec(n, range(1, 14)) == '5-8' for n in ('Jake', 'Conor', 'Scody', 'Dara')) and margin(13, 'Dara') < 0 and margin(13, 'Conor') < 0
pub12 = {n: re.search(r'data-nick="%s"[^>]*>.*?<span class="gl-val">([^<]*)</span>' % n, w12, re.S).group(1).replace('&gt;', '>') for n in NICK.values()}
W12PUB = {n: ('in' if v == 'IN' else 'out' if v == 'OUT' else v) for n, v in pub12.items()}
assert W12PUB == {'Gorvel': 'in', 'Jack': 'in', 'Tom': '99.8%', 'Hegs': '97.7%', 'Dano': '89.2%', 'Dara': '44.0%', 'Conor': '43.9%', 'Jake': '21.1%', 'Scody': '4.3%', 'Ian': 'out'}, W12PUB
claim(f"Jake lost, and Jake's playoff chance doubled: {W12PUB['Jake']} after Week 12, {pc(OT['Jake']['n_playoff'])} now, the best of the four 5-8 teams chasing the last place. Dara lost, Conor lost, and Jake has the most points of the four. Week 14 is Jake against Scody, and the loser is out.")
assert OD['meta']['schedule']['14'].count(['Scody', 'Jake']) == 1 and EX['playoff']['Jake']['by_own_wins']['0']['possible'] is False and EX['playoff']['Scody']['by_own_wins']['0']['possible'] is False
claim(f"{f2(chase)} CHASE v JAKE {f2(jb - jake)} LEFT ON JAKE'S BENCH {pc(OT['Jake']['n_playoff'])} JAKE, AFTER LOSING {rec('Jack', [4, 13])[0]}-{2 - int(rec('Jack', [4, 13])[0])} JACK v JAKE THIS SEASON")
# DARA
dn = stat(13, 'Jayden Daniels'); assert (dn.get('pass_att'), dn.get('pass_cmp', 0), dn.get('rush_att'), dn.get('rush_yd')) == (4, 0, 1, 4)
assert PLAYERS[pid_of('Jayden Daniels')]['injury_status'] == 'Out' and PLAYERS[pid_of('Jayden Daniels')]['injury_body_part'] == 'Ankle'
assert started(13, 'Dara', 'George Pickens') and started(13, 'Dara', 'Chris Olave') and not started(13, 'Dara', 'Ladd McConkey')
mcc_olave = swap(13, 'Dara', 'Chris Olave', 'Ladd McConkey')
assert pteam(pid_of('Tyler Warren')) in byes and pts(13, 'Dara', 'Tyler Warren') == 0 and started(13, 'Dara', 'Chig Okonkwo')
assert 'Dara: beat Dano, start Warren' in w12t
dara_best = cb['Dara']; assert dara_best == 97.30 and dara_best < M[13][RID['Dano']]['points']
claim(f"{f2(dara)}, the lowest score of Week 13 and the lowest score by anyone all season, below Dano's {f2(pts_all[3]['Dano'])} from Week 3. Jayden Daniels started at quarterback, threw {SPELL[int(dn['pass_att'])]} passes, completed none, ran once for {SPELL[int(dn['rush_yd'])]} yards, scored {P_(13, 'Dara', 'Jayden Daniels')} and is now listed out with an ankle.")
claim(f"Ladd McConkey scored {P_(13, 'Dara', 'Ladd McConkey')} on Dara's bench while George Pickens ({P_(13, 'Dara', 'George Pickens')}) and Chris Olave ({P_(13, 'Dara', 'Chris Olave')}) started. Tyler Warren, the tight end last week's footer told Dara to start, was on a bye.")
claim(f"Dara lost to Dano by {f2(margin(13, 'Dano'))} and went from {W12PUB['Dara']} to {pc(OT['Dara']['n_playoff'])}. Dara's best possible lineup, {f2(dara_best)}, still loses to Dano's {f2(M[13][RID['Dano']]['points'])}. Dara now needs a mammoth.")
claim(f"{f2(dara)} TOTAL {P_(13, 'Dara', 'Jayden Daniels')} DANIELS, STARTED {P_(13, 'Dara', 'Ladd McConkey')} McCONKEY, BENCHED {pc(OT['Dara']['n_playoff'])} PLAYOFF CHANCE")
# CONOR
ta = stat(13, 'Carnell Tate'); sk = stat(13, 'Khalil Shakir')
assert game(13, 'TEN') == (27, 'WAS', 20) and kickoffs(13)['TEN']['home']
bench13 = [(t['players_points'][p], pname(p)) for r, t in M[13].items() for p in t['players'] if p not in t['starters']]
assert max(bench13)[1] == 'Carnell Tate'
assert [x for x in M[13][RID['Conor']]['players_points'].values() if x == 0] and not any(M[13][RID['Conor']]['players_points'][p] == 0 for p in M[13][RID['Conor']]['starters'])
asb = pts(13, 'Conor', 'Amon-Ra St. Brown'); kyw = pts(13, 'Conor', 'Kyren Williams'); ges = pts(13, 'Conor', 'Mike Gesicki'); wasd = pts(13, 'Conor', 'Washington Commanders')
assert pid_of('Mike Gesicki') in M[13][RID['Conor']]['starters'] and ppos(pid_of('Mike Gesicki')) == 'TE'
cleft = round(cb['Conor'] - M[13][RID['Conor']]['points'], 2); assert cleft == 37.10 == max(round(cb[n] - pts_all[13][n], 2) for n in NICK.values())
flips = sorted(n for n in NICK.values() if rec(n, [13]) == '0-1' and cb[n] > opp(13, RID[n])['points'])
assert flips == ['Conor']
assert rec('Conor', range(1, 14)) == '5-8'
assert OD['meta']['schedule']['14'].count(['Conor', 'Tom']) == 1
claim(f"For the second week running Carnell Tate sat on Conor's bench: {f2(tate12)} in Week 12, and this week {SPELL[int(ta['rec'])]} catches for {int(ta['rec_yd'])} yards and a touchdown, {P_(13, 'Conor', 'Carnell Tate')}, the most anyone left on a bench this week.")
claim(f"Tate's Tennessee beat Washington {game(13, 'TEN')[0]}-{game(13, 'TEN')[2]}, and Conor started Washington's defence: {f2(wasd)}. Khalil Shakir sat with Tate and scored {P_(13, 'Conor', 'Khalil Shakir')}.")
claim(f"In the lineup instead: Amon-Ra St. Brown {f2(asb)} and Kyren Williams {f2(kyw)}, with Mike Gesicki on {f2(ges)} at tight end. Conor lost to Scody by {f2(-margin(13, 'Conor'))}.")
claim(f"Conor's best possible lineup scored {f2(cb['Conor'])}, enough to beat Scody's {f2(M[13][RID['Scody']]['points'])}. Conor left {f2(cleft)} on the bench, the most of the week, and it was the only bench that cost a game.")
cw_, cl_ = (int(x) for x in rec('Conor', range(1, 14)).split('-'))
claim(f"Start Tate and Shakir and Conor is {cw_ + 1}-{cl_ - 1}, not {cw_}-{cl_}. Instead Conor has to beat Tom, and hope.")
claim(f"{P_(13, 'Conor', 'Carnell Tate')} TATE, BENCHED {P_(13, 'Conor', 'Khalil Shakir')} SHAKIR, BENCHED {f2(cb['Conor'])} BEST LINEUP {f2(M[13][RID['Scody']]['points'])} SCODY'S SCORE")
# HEGS
hb = M[13][RID['Hegs']]
bye_names = [pname(p) for p in hb['players'] if p not in hb['starters'] and pteam(p) in byes]
assert sorted(bye_names) == sorted(['Brock Bowers', 'Ashton Jeanty', 'Michael Mayer', 'Lamar Jackson', 'Garrett Wilson']) and len(hb['players']) - len(hb['starters']) == 6
assert [pteam(pid_of(n)) for n in ('Brock Bowers', 'Ashton Jeanty', 'Michael Mayer')] == ['LV'] * 3 and pteam(pid_of('Lamar Jackson')) == 'BAL' and pteam(pid_of('Garrett Wilson')) == 'NYJ'
rw = pid_of('Rachaad White'); assert pteam(rw) == 'WAS' and 'WAS' not in byes and pts(13, 'Hegs', 'Rachaad White') == 0
bench_hegs = round(sum(hb['players_points'][p] for p in hb['players'] if p not in hb['starters']), 2)
assert bench_hegs == 0 and cb['Hegs'] == hb['points']
tot_pf_rank = sorted(dano_pf.values(), reverse=True).index(dano_pf['Hegs']); assert tot_pf_rank == 2
assert OT['Hegs']['n_playoff'] == N and not EX['playoff']['Hegs']['clinched']
claim(f"Hegs lost to Tom by {f2(-margin(13, 'Hegs'))}, and for once nobody can blame the bench, because the bench couldn't play. Five of Hegs's six bench players were on a bye: Brock Bowers, Ashton Jeanty and Michael Mayer (Las Vegas), Lamar Jackson (Baltimore) and Garrett Wilson (New York Jets).")
claim(f"The sixth, Rachaad White, belongs to Washington, who did play, and White scored {P_(13, 'Hegs', 'Rachaad White')}. The bench scored {f2(bench_hegs)} in total, Hegs started the best lineup available, {f2(hb['points'])}, and lost to the lowest winning score of the season.")
claim(f"And yet Hegs is the safest of the five teams in the hunt, at >99.9%, because Hegs has {f2(dano_pf['Hegs'])} points, the third-most in the league.")
claim(f"TheHegs {f2(hb['points'])} · The Mighty Blues {f2(tom)}")
# DANO
assert rec('Dano', range(1, 14)) == '8-5' and sorted(dano_pf, key=dano_pf.get)[:2] == ['Ian', 'Dano']
ap = [0, 0]
for w in range(1, W + 1):
    for r, t in M[w].items():
        if r == RID['Dano']: continue
        ap[0 if M[w][RID['Dano']]['points'] > t['points'] else 1] += 1
assert ap == [38, 79] and sum(ap) == 117
assert PLAYERS[pid_of('Drake Maye')]['injury_status'] == 'Out'
dar = [t for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid_of('Sam Darnold')) == RID['Dano']]
assert len(dar) == 1 and wd(ts(dar[0]['status_updated'])) == 'Thu' and started(13, 'Dano', 'Sam Darnold') and ts(dar[0]['status_updated']).strftime('%Y-%m-%d') == '2026-12-03'
assert 'Dano: win one game. Just the one.' in w12t
claim(f"Last week's footer said: Dano, win one game, just the one. Dano beat Dara by {f2(margin(13, 'Dano'))} and is in the playoffs, mathematically. Dano has {f2(dano_pf['Dano'])} points, the ninth-most in the league. Only Ian has fewer, and Ian has clinched last place.")
claim(f"Hegs has {f2(dano_pf['Hegs'] - dano_pf['Dano'])} more and isn't in yet. Dano's all-play record, every team against every other team every week, is {ap[0]}-{ap[1]}. Dano's real record is {rec('Dano', range(1, 14))}.")
claim(f"Dano signed Sam Darnold on Thursday to stand in for the injured Drake Maye: {P_(13, 'Dano', 'Sam Darnold')}.")
# TOM
assert pts_all[2]['Gorvel'] == 88.46
assert started(13, 'Tom', 'Cam Little') and ktom == pts(13, 'Tom', 'Cam Little') and game(13, 'JAX') == (9, 'CHI', 27)
assert started(13, 'Tom', 'Nico Collins') and started(13, 'Tom', 'Malik Nabers') and pts(13, 'Tom', 'KC Concepcion Jr.') == 17.4 and not started(13, 'Tom', 'KC Concepcion Jr.')
tw = [t for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid_of('Joe Milton')) == RID['Tom']]
assert len(tw) == 1 and wd(ts(tw[0]['status_updated'])) == 'Wed' and tw[0]['drops'] == {pid_of('Bryce Young'): RID['Tom']}
assert started(13, 'Tom', 'Trevor Lawrence') and not started(13, 'Tom', 'Joe Milton')
qm = round(pts(13, 'Tom', 'Trevor Lawrence') - pts(13, 'Tom', 'Joe Milton'), 2); assert qm == 0.76
q10 = swap(10, 'Tom', 'Bryce Young', 'Trevor Lawrence'); q11 = swap(11, 'Tom', 'Trevor Lawrence', 'Bryce Young'); q12 = swap(12, 'Tom', 'Trevor Lawrence', 'Bryce Young')
assert min(q10, q11, q12) > 0
claim(f"Tom won with {f2(tom)}, the lowest winning score of the season, {f2(round(88.46 - tom, 2))} below Gorvel's {f2(pts_all[2]['Gorvel'])} in Week 2.")
claim(f"Tom's kicker, Cam Little, scored −{f2(-ktom)} in Jacksonville's {game(13, 'JAX')[2]}-{game(13, 'JAX')[0]} defeat in Chicago.")
claim(f"Tom's two receiver slots went to Nico Collins ({P_(13, 'Tom', 'Nico Collins')}) and Malik Nabers ({P_(13, 'Tom', 'Malik Nabers')}), {f2(pts(13, 'Tom', 'Nico Collins') + pts(13, 'Tom', 'Malik Nabers'))} between them, while KC Concepcion Jr. had {P_(13, 'Tom', 'KC Concepcion Jr.')} on the bench.")
claim(f"on Wednesday Tom released Bryce Young and claimed Joe Milton, then started Lawrence, {P_(13, 'Tom', 'Trevor Lawrence')}, over Milton, {P_(13, 'Tom', 'Joe Milton')}. Right by {f2(qm)}, for the first time since the trade. Tom is {rec('Tom', range(1, 14))} and in.")
# SCODY
assert 'THE KNOCKOUT: SCODY v CONOR' in w12t and "Somebody's December ends here, and it is probably Scody's." in w12t
assert rec('Scody', range(1, 13)) == '4-8' and W12PUB['Scody'] == '4.3%' and rec('Scody', range(1, 14)) == '5-8'
bk = pts(13, 'Scody', 'Saquon Barkley'); assert not started(13, 'Scody', 'Saquon Barkley')
claim(f"After Week 12 Scody was {rec('Scody', range(1, 13))}, on {W12PUB['Scody']}, and this page said Scody's December probably ended against Conor. Scody beat Conor by {f2(margin(13, 'Scody'))} with three players signed that week, Green Bay's defence ({P_(13, 'Scody', 'Green Bay Packers')}), Tyler Allgeier ({P_(13, 'Scody', 'Tyler Allgeier')}) and Andrei Iosivas ({P_(13, 'Scody', 'Andrei Iosivas')}), and Saquon Barkley's {f2(bk)} sitting on the bench. Scody is {rec('Scody', range(1, 14))} and on {pc(OT['Scody']['n_playoff'])}.")
claim("Week 14 is Scody against Jake. The loser is out. The winner then has to watch Conor's game against Tom.")
# the highest-scoring game
tot13 = {ev['shortName']: sum(int(c['score']) for c in ev['competitions'][0]['competitors']) for ev in E13['events']}
assert tot13['PHI @ ARI'] == 77 and sorted(tot13.values())[-1] == 77 and sorted(tot13.values())[-2] < 77
ev_ari = [ev for ev in E13['events'] if ev['shortName'] == 'PHI @ ARI'][0]
assert ev_ari['date'] == '2026-12-06T21:05Z'
bs = stat(13, 'Saquon Barkley'); al = stat(13, 'Tyler Allgeier')
assert (bs['rush_att'], bs['rush_yd'], bs['rush_td']) == (13, 100, 2) and (al['rush_att'], al['rush_yd'], al['rush_td']) == (29, 141, 1)
assert pteam(pid_of('Tyler Allgeier')) == 'ARI' and pteam(pid_of('Trey McBride')) == 'ARI' and pteam(pid_of('Saquon Barkley')) == 'PHI'
assert pteam(pid_of('DeVonta Smith')) == 'PHI' and pteam(pid_of('Joe Milton')) == 'PHI' and started(13, 'Dano', 'DeVonta Smith') and started(13, 'Scody', 'Trey McBride') and not started(13, 'Tom', 'Joe Milton')
assert game(13, 'ARI') == (39, 'PHI', 38) and kickoffs(13)['ARI']['home'] and kickoffs(13)['ARI']['ko'].weekday() == 6
thirty_started = [x for x in started13 if x[0] >= 30]
thirty_rostered = [(t['players_points'][p], pname(p)) for r, t in M[13].items() for p in t['players'] if t['players_points'][p] >= 30]
claim(f"Arizona beat Philadelphia {game(13, 'ARI')[0]}-{game(13, 'ARI')[2]}, {tot13['PHI @ ARI']} points, the highest-scoring game of the week, in the week when the league averaged {f2(avg[13])}, the lowest of the season.")
claim(f"Scody had three players in it: Tyler Allgeier, signed on Friday, {int(al['rush_att'])} carries for {int(al['rush_yd'])} yards and a touchdown, {P_(13, 'Scody', 'Tyler Allgeier')}, started; Trey McBride, {P_(13, 'Scody', 'Trey McBride')}, started; and Saquon Barkley, {int(bs['rush_att'])} carries for {int(bs['rush_yd'])} yards and two touchdowns, {f2(bk)}, on the bench.")
claim(f"DeVonta Smith scored {P_(13, 'Dano', 'DeVonta Smith')} for Dano, and Joe Milton, Tom's new backup, {P_(13, 'Tom', 'Joe Milton')} on Tom's bench.")
# "Four players scored 30 or more this week, and two of them were Jack's."  Four STARTERS did; five rostered players did (Tate 31.70 on Conor's bench).
must(len(thirty_started) == 4 and sum(1 for x in thirty_started if x[3] == 'Jack') == 2, 'four thirty-point starters, two of them Jack\'s')
claim("Four starters scored 30 or more this week, and two of them were Jack's.")
for x in sorted(thirty_started, reverse=True):
    claim(f"{x[1]} — {x[3]} {f2(x[0])}")
claim("THIRTY-POINT STARTERS")
claim("LEAGUE AVERAGE, BY WEEK " + ' '.join(f"{f2(avg[w])} WK {w}" for w in range(1, W + 1)))

# ---------------- trade talk ----------------
def side(pl, w0, wk_to=13):
    return round(sum(pts(w, who, n) if pid_of(n) in M[w][RID[who]]['players'] else 0.0 for w in range(w0, wk_to + 1) for n, who in pl), 2)
def side_w(pl, w): return side(pl, w, w)
GD1A, GD1B = [('Ladd McConkey', 'Dara'), ('Tyler Warren', 'Dara')], [('Terry McLaurin', 'Gorvel'), ('Josh Downs', 'Gorvel')]
JJAs, JJBs = [(n, 'Jack') for n in JJA], [(n, 'Jake') for n in JJB]
GD2A, GD2B = [('George Pickens', 'Dara')], [('Mike Evans', 'Gorvel')]
GTA, GTB = [('Trevor Lawrence', 'Tom')], [('Zach Charbonnet', 'Gorvel')]
GD1 = (side(GD1A, 5), side(GD1B, 5)); JJ = (side(JJAs, 5), side(JJBs, 5)); GD2 = (side(GD2A, 7), side(GD2B, 7)); GT = (side(GTA, 10), side(GTB, 10))
trades = [t for t in TX if t['type'] == 'trade' and t['status'] == 'complete']
assert len(trades) == 4 and sum(1 for t in trades if RID['Gorvel'] in t['roster_ids']) == 3
net = round((GD1[1] - GD1[0]) + (GD2[1] - GD2[0]) + (GT[1] - GT[0]), 2)
assert net == -106.80 and GD1[0] > GD1[1] and GD2[0] > GD2[1] and GT[0] > GT[1]
net12 = round(sum(side(a, w0, 12) - side(b, w0, 12) for a, b, w0 in ((GD1B, GD1A, 5), (GD2B, GD2A, 7), (GTB, GTA, 10))), 2); assert net12 == -126.24
claim("Four trades · Gorvel in three of them · Gorvel still behind on all three")
for (wk_, a_side, b_side, na, nb), (a, b) in zip(((5, 'Dara', 'Gorvel', 'Ladd McConkey, Tyler Warren', 'Terry McLaurin, Josh Downs'),
                                                  (5, 'Jack', 'Jake', "Ja'Marr Chase, Sam LaPorta, D'Andre Swift", 'James Cook, Zay Flowers'),
                                                  (7, 'Dara', 'Gorvel', 'George Pickens', 'Mike Evans'),
                                                  (10, 'Tom', 'Gorvel', 'Trevor Lawrence', 'Zach Charbonnet')), (GD1, JJ, GD2, GT)):
    claim(f"WEEK {wk_} · {a_side.upper()} ⇄ {b_side.upper()} {a_side} +{f2(a - b)} {a_side} got {na} {f2(a)} {b_side} got {nb} {f2(b)}")
claim(f"GORVEL, ALL THREE TRADES Gorvel −{f2(-net)}")
wk_gd1 = (side_w(GD1A, 13), side_w(GD1B, 13)); wk_gd2 = (side_w(GD2A, 13), side_w(GD2B, 13)); wk_gt = (side_w(GTA, 13), side_w(GTB, 13))
back = round((wk_gd2[1] - wk_gd2[0]) + (wk_gt[1] - wk_gt[0]) + (wk_gd1[1] - wk_gd1[0]), 2); assert back == 19.44 and round(net - net12, 2) == 19.44
assert pts(13, 'Gorvel', 'Josh Downs') == 16.6 and pid_of('Terry McLaurin') not in M[13][RID['Gorvel']]['players']
claim(f"For one week the trade machine ran backwards. Gorvel won two of Gorvel's three trades on the week: Charbonnet {P_(13, 'Gorvel', 'Zach Charbonnet')} against Lawrence {f2(lawr)}, and Evans {P_(13, 'Gorvel', 'Mike Evans')} against Pickens {P_(13, 'Dara', 'George Pickens')}.")
claim(f"Gorvel lost the third by {f2(round(wk_gd1[0] - wk_gd1[1], 2))}, McConkey and Warren {f2(wk_gd1[0])} against Downs {f2(wk_gd1[1])}. That's {f2(back)} back, and Gorvel is now −{f2(-net)} on all three, down from −{f2(-net12)}.")
claim(f"Gorvel is still behind on every one of them, and is {rec('Gorvel', range(5, 14))} since the first.")
claim(f"−{f2(-net)} GORVEL'S TRADES, ON POINTS +{f2(back)} GORVEL'S TRADES, THIS WEEK {rec('Gorvel', range(5, 14))} GORVEL SINCE THE FIRST ONE")
# Jack and Jake
lead9 = round(sum(pts(w, 'Jack', n) for w in range(5, 10) for n in JJA) - sum(pts(w, 'Jake', n) for w in range(5, 10) for n in JJB), 2); assert lead9 == 82.90
wk = {w: (side_w(JJAs, w), side_w(JJBs, w)) for w in range(10, 14)}
assert pts(11, 'Jake', 'Zay Flowers') > 0 and [round(wk[w][0] - wk[w][1], 2) for w in (10, 11, 12, 13)] == [2.6, -4.4, 2.6, 24.7]
claim(f"Week 9 of the greatest trade in the history of trades, and the week the two sides finally met. Jack's three scored {f2(wk[13][0])}: Chase {P_(13, 'Jack', JJA[0])}, LaPorta {P_(13, 'Jack', JJA[1])} on the bench, Swift {P_(13, 'Jack', JJA[2])}. Jake's two scored {f2(wk[13][1])}: Cook {P_(13, 'Jake', JJB[0])}, and Flowers {P_(13, 'Jake', JJB[1])}, on a bye.")
assert not started(13, 'Jack', 'Sam LaPorta') and started(13, 'Jack', "D'Andre Swift") and 13 - 5 + 1 == 9
claim(f"Jack won the week by {f2(wk[13][0] - wk[13][1])}, after margins of {f2(wk[10][0] - wk[10][1])}, {f2(wk[11][1] - wk[11][0])} and {f2(wk[12][0] - wk[12][1])} in Weeks 10 to 12, and the lead is now {f2(JJ[0] - JJ[1])}.")
assert JJ == (382.1, 273.7)
for w in range(10, 14):
    a, b = wk[w]
    lead_txt = f"Jack +{f2(a - b)}" if a > b else f"Jake +{f2(b - a)}"
    note = {10: 'Chase 37.10', 11: 'Chase 8.10', 12: 'Chase 2.50, Swift 29.20', 13: 'Chase 30.20, against Jake'}[w]
    assert note.startswith(f"Chase {P_(w, 'Jack', JJA[0])}") and (w != 12 or f"Swift {P_(w, 'Jack', JJA[2])}" in note)
    claim(f"WEEK {w} {lead_txt} · {note} JACK {f2(a)} JAKE {f2(b)}")
claim(f"WEEKS 5–9 Jack +{f2(lead9)} · as of the Week 9 page JACK {f2(sum(pts(w, 'Jack', n) for w in range(5, 10) for n in JJA))} JAKE {f2(sum(pts(w, 'Jake', n) for w in range(5, 10) for n in JJB))}")
claim(f"SINCE THE DEAL Jack +{f2(JJ[0] - JJ[1])} JACK {f2(JJ[0])} JAKE {f2(JJ[1])}")
pp_now, pp12 = JJ[1] / 2 - JJ[0] / 3, side(JJBs, 5, 12) / 2 - side(JJAs, 5, 12) / 3
assert f2(pp12) == '15.33'
claim(f"Since the deal: Jack {f2(JJ[0])}, Jake {f2(JJ[1])}. Per player, Jake is still ahead: Jake's two have averaged {f2(JJ[1] / 2)} each since the deal, Jack's three {f2(JJ[0] / 3)}, a lead of {f2(pp_now)}, down from {f2(pp12)}.")
jr, kr = rec('Jack', range(5, 14)), rec('Jake', range(5, 14)); assert (jr, kr) == ('7-2', '5-4')
claim(f"Since the deal Jack is {jr} and Jake {kr}, and one of Jack's seven came against Jake, with Jake's receiver. That one goes in the frame.")
claim(f"JACK TOTAL POINTS, BY {f2(JJ[0] - JJ[1])} JAKE POINTS PER PLAYER, BY {f2(pp_now)} JACK WINS SINCE THE DEAL, {jr} TO {kr}")
# tracker table
TW = list(range(5, 14))
def trow(who, n):
    vals = [pts(w, who, n) if pid_of(n) in M[w][RID[who]]['players'] else None for w in TW]
    return ' '.join(f2(v) for v in vals) + ' ' + f2(sum(v for v in vals if v is not None))
claim("PLAYER WK 5 WK 6 WK 7 WK 8 WK 9 WK 10 WK 11 WK 12 WK 13 TOTAL")
for who, n, pos_ in (('Jack', JJA[0], 'WR'), ('Jack', JJA[1], 'TE'), ('Jack', JJA[2], 'RB'), ('Jake', JJB[0], 'RB'), ('Jake', JJB[1], 'WR')):
    assert ppos(pid_of(n)) == pos_
    claim(f"{'James Cook' if n == 'James Cook III' else n} {pos_} {trow(who, n)}")
def trow_side(who, names):
    vals = [round(sum(pts(w, who, n) for n in names), 2) for w in TW]
    return ' '.join(f2(v) for v in vals) + ' ' + f2(sum(vals))
claim(f"JACK'S THREE {trow_side('Jack', JJA)}"); claim(f"JAKE'S TWO {trow_side('Jake', JJB)}")
# Pickens and Evans
ev13, pk13 = pts(13, 'Gorvel', 'Mike Evans'), pts(13, 'Dara', 'George Pickens')
assert all(pts(w, 'Dara', 'George Pickens') >= (pts(w, 'Gorvel', 'Mike Evans') if pid_of('Mike Evans') in M[w][RID['Gorvel']]['players'] else 0) for w in range(7, 13)) and ev13 > pk13
assert rec('Gorvel', range(7, 14)) == '7-0' and rec('Dara', range(7, 14)) == '2-5'
claim(f"Mike Evans {f2(ev13)}, George Pickens {f2(pk13)}: for the first time in seven weeks, Evans outscored Pickens. Since the deal: Pickens {f2(GD2[0])}, Evans {f2(GD2[1])}, Dara by {f2(GD2[0] - GD2[1])}. Since the deal: Gorvel {rec('Gorvel', range(7, 14))}, Dara {rec('Dara', range(7, 14))}. Dara is winning the trade by {f2(GD2[0] - GD2[1])} and is on {pc(OT['Dara']['n_playoff'])} to make the playoffs.")
p79 = sum(pts(w, 'Dara', 'George Pickens') for w in (7, 8, 9)); e79 = sum(pts(w, 'Gorvel', 'Mike Evans') if pid_of('Mike Evans') in M[w][RID['Gorvel']]['players'] else 0 for w in (7, 8, 9))
claim(f"WEEKS 7–9 Dara +{f2(p79 - e79)} · as of the Week 9 page PICKENS {f2(p79)} EVANS {f2(e79)}")
for w in range(10, 14):
    a = pts(w, 'Dara', 'George Pickens'); b = pts(w, 'Gorvel', 'Mike Evans') if pid_of('Mike Evans') in M[w][RID['Gorvel']]['players'] else 0.0
    lead_txt = f"Dara +{f2(a - b)}" if a > b else f"Gorvel +{f2(b - a)}"
    note = {10: 'Pickens 44.50, Evans 0.00', 11: 'Evans scores for Gorvel at last', 12: 'both started', 13: 'Evans outscores Pickens, for once'}[w]
    if w == 10: assert note == f"Pickens {f2(a)}, Evans {f2(b)}"
    if w == 11: assert b > 0 and pts(10, 'Gorvel', 'Mike Evans') == 0
    if w == 12: assert started(12, 'Dara', 'George Pickens') and started(12, 'Gorvel', 'Mike Evans')
    claim(f"WEEK {w} {lead_txt} · {note} PICKENS {f2(a)} EVANS {f2(b)}")
claim(f"SINCE THE DEAL Dara +{f2(GD2[0] - GD2[1])} PICKENS {f2(GD2[0])} EVANS {f2(GD2[1])} DARA POINTS, BY {f2(GD2[0] - GD2[1])} GORVEL GAMES SINCE, {rec('Gorvel', range(7, 14))} TO {rec('Dara', range(7, 14))}")
# Lawrence and Charbonnet
assert 38.54 == round(side(GTA, 10, 12) - side(GTB, 10, 12), 2) and rec('Gorvel', range(10, 14)) == '4-0' and rec('Tom', range(10, 14)) == '3-1'
claim(f"Charbonnet scored {P_(13, 'Gorvel', 'Zach Charbonnet')} for Gorvel, Lawrence {f2(lawr)} for Tom. Since the deal: Lawrence {f2(GT[0])}, Charbonnet {f2(GT[1])}, Tom by {f2(GT[0] - GT[1])}, down from {f2(side(GTA, 10, 12) - side(GTB, 10, 12))}.")
claim(f"Bryce Young went on Wednesday, Joe Milton came in, and Lawrence beat Milton by {f2(qm)}. Since the deal Gorvel is {rec('Gorvel', range(10, 14))} and Tom {rec('Tom', range(10, 14))}.")
q13 = round(pts(13, 'Tom', 'Joe Milton') - pts(13, 'Tom', 'Trevor Lawrence'), 2)
assert q13 == -0.76
claim("WEEK TOM STARTED TOM BENCHED WRONG BY")
for w, a, b, d in ((10, 'Bryce Young', 'Trevor Lawrence', q10), (11, 'Trevor Lawrence', 'Bryce Young', q11), (12, 'Trevor Lawrence', 'Bryce Young', q12)):
    claim(f"WEEK {w} {a} {P_(w, 'Tom', a)} {b} {P_(w, 'Tom', b)} {f2(d)}")
claim(f"WEEK 13 Trevor Lawrence {P_(13, 'Tom', 'Trevor Lawrence')} Joe Milton {P_(13, 'Tom', 'Joe Milton')} RIGHT")
claim(f"TOTAL {f2(q10 + q11 + q12)}")
claim(f"TOM POINTS, BY {f2(GT[0] - GT[1])} GORVEL GAMES SINCE, {rec('Gorvel', range(10, 14))} TO {rec('Tom', range(10, 14))} {f2(q10 + q11 + q12)} WHAT TOM'S QB PICKS COST, STILL")

# ---------------- road to glory ----------------
meta = OD['meta']; sched14 = meta['schedule']['14']
assert len(sched14) == 5 and meta['weeks_left'] == [14] and 2 ** len(sched14) == 32
claim(f"Every \"clinched\", \"in\" and \"out\" below has also been checked exactly, against every one of the {2 ** len(sched14)} ways the last five games can go.")
claim(f"from {N:,} simulated Week 14s.")
playoff_places = LEAGUE['settings']['playoff_teams']; assert playoff_places == 6
clinched = sorted(n for n in NICK.values() if EX['playoff'][n]['clinched'])
assert clinched == ['Dano', 'Gorvel', 'Jack', 'Tom'] and EX['playoff']['Ian']['eliminated']
claim("One week left. Six playoff places. Jack, Gorvel, Tom and Dano have four of them, Ian is out, and five teams are chasing the last two: Hegs, all but certain, and four 5-8 teams fighting over one place.")
# the pooled spread and league mean, recomputed from the matchups
import statistics
sc = {r: [M[w][r]['points'] for w in range(1, 14)] for r in M[1]}
lm = statistics.mean(x for v in sc.values() for x in v)
resid = [x - statistics.mean(v) for v in sc.values() for x in v]
sigma = statistics.pstdev(resid) * (len(resid) / (len(resid) - len(sc))) ** 0.5
assert f"{lm:.2f}" == f"{meta['league_mean']:.2f}" and f"{sigma:.2f}" == f"{meta['sigma']:.2f}" and meta['shrink_weeks'] == 3
claim(f"pulled three weeks' worth towards the league average of {lm:.2f}, with a typical week-to-week swing of {sigma:.2f} points")
claim(f"Week 14 is played {N:,} times. The top six make the playoffs in Week 15, the top two get a bye, and ties go to points for")
claim(f"a team has clinched only if it makes the top six in every one of the {2 ** len(sched14)} results")
claim("NEW: IN THE HUNT Five teams · Two places · Five hunts EVERY TEAM IN THE HUNT, HUNTING")
claim("Hegs on safari, Jake in a tree stand with a bow, Conor in a duck blind, Scody with a falcon, and Dara in the ice age with a pointed stick and a mammoth to bring down.")
nxt = {}
for a_, b_ in sched14: nxt[a_], nxt[b_] = b_, a_
C = OD['cond']
def cp(key, n):
    m_, _, t_ = C[key][n]; return m_, t_
def w14(n, r):
    m_, t_ = cp(f'14:{n}:{r}', n); own = EX['playoff'][n]['by_own_wins']
    if r == 'W' and own['1']['guaranteed']: assert m_ == t_; return 'in'
    if r == 'L' and not own['0']['possible']: assert m_ == 0; return 'out'
    p = 100 * m_ / t_
    return '>99.9%' if p >= 99.95 else ('0%' if m_ == 0 else f'{p:.1f}%')
gl_order = sorted(NICK.values(), key=lambda n: (-OT[n]['n_playoff'], -OT[n]['pf']))
for n in gl_order:
    v = OT[n]; ex = EX['playoff'][n]
    tag = ' CLINCHED' if ex['clinched'] else (' ELIMINATED' if ex['eliminated'] else '')
    if ex['clinched']:
        lab = 'IN'
        if EX['bye'][n]['clinched']:
            sub = f"Bye clinched · 1 seed: {OT[n]['positions'][0]:.1f}% · After Week 12: {W12PUB[n]}"
            assert abs(OT[n]['positions'][0] - 100 * OT[n]['n_first'] / N) < 0.05
        else:
            sub = f"3 seed: {OT[n]['positions'][2]:.1f}% · 4 seed: {OT[n]['positions'][3]:.1f}% · After Week 12: {W12PUB[n]}"
    elif ex['eliminated']:
        lab = 'OUT'; sub = f"Last place clinched · After Week 12: {W12PUB[n]}"
        assert EX['last'][n]['clinched_last_outright'] and OT[n]['n_last'] == N and rec(n, range(1, 14)) == '2-11'
    else:
        lab = pc(v['n_playoff']) if v['n_playoff'] < N else '>99.9%'
        sub = f"Week 14 v {nxt[n]}: win {w14(n, 'W')}, lose {w14(n, 'L')} · After Week 12: {W12PUB[n]}"
    claim(f"{n} {v['team']}{tag} {v['wins']}-{v['losses']} {lab} {sub}")
    assert v['wins'] == sum(1 for w in range(1, 14) if margin(w, n) > 0)
# the rows' own inputs
assert (w14('Hegs', 'W'), w14('Hegs', 'L'), w14('Jake', 'W'), w14('Jake', 'L')) == ('in', '>99.9%', '80.9%', 'out')
assert OT['Gorvel']['positions'][0] == 50.3 and OT['Jack']['positions'][0] == 49.7 and OT['Tom']['positions'][2:4] == [85.6, 14.4] and OT['Dano']['positions'][2:4] == [14.4, 85.6]
# what each of you needs
pf = dano_pf
J_C, J_D = round(pf['Jake'] - pf['Conor'], 2), round(pf['Jake'] - pf['Dara'], 2)
C_S, S_D, C_D = round(pf['Conor'] - pf['Scody'], 2), round(pf['Scody'] - pf['Dara'], 2), round(pf['Conor'] - pf['Dara'], 2)
H_L = round(pf['Hegs'] - max(pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')), 2)
assert (J_C, J_D, C_S, S_D, C_D, H_L) == (8.32, 51.30, 26.34, 16.64, 42.98, 108.42)
assert max(pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')) == pf['Jake'] and min(pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')) == pf['Dara']
assert round(max(pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')) - min(pf[n] for n in ('Jake', 'Conor', 'Scody', 'Dara')), 2) == 51.30
assert OT['Hegs']['by_wins_n'][0] == OT['Hegs']['by_wins'][0][1] and OT['Hegs']['n_playoff'] == N
claim(f"GORVEL Bye clinched. Beat Jack and the 1 seed is Gorvel's. Gorvel is top in {OT['Gorvel']['first']:.1f}% of the simulations.")
claim(f"JACK Bye clinched. Beat Gorvel by more than {f2(gap)} and the 1 seed is Jack's, because after {W} weeks the two are {f2(gap)} apart on points. Jack is top in {OT['Jack']['first']:.1f}% of the simulations.")
claim(f"TOM In. Tom is the 3 seed in {OT['Tom']['positions'][2]:.1f}% of the simulations. Dano takes it by beating Hegs on a day Tom loses to Conor, or by matching Tom's result and outscoring Tom by more than 193.68.")
claim(f"DANO In, with the ninth-most points in the league. The 3 seed in {OT['Dano']['positions'][2]:.1f}% of the simulations, the 4 seed in the rest.")
claim(f"HEGS Beat Dano and Hegs is in, mathematically. Lose, and Hegs is still in unless two of the 5-8 teams win and both finish with more points than Hegs, who starts at least {f2(H_L)} ahead of all four. In {N:,} simulations that never happened.")
claim(f"JAKE Beat Scody and Jake is in unless Conor beats Tom and outscores Jake by more than {f2(J_C)}, or Dara beats Ian and outscores Jake by more than {f2(J_D)}: {pc(*cp('14:Jake:W', 'Jake'))}. Lose, and Jake is out.")
claim(f"CONOR Beat Tom, then have more points than whoever wins Jake v Scody: Conor starts {f2(J_C)} behind Jake and {f2(C_S)} ahead of Scody. If Dara beats Ian, Dara must not outscore Conor by more than {f2(C_D)}. Win: {pc(*cp('14:Conor:W', 'Conor'))}. Lose: out.")
claim(f"SCODY Beat Jake, then hope Conor loses to Tom, or outscore Conor by more than {f2(C_S)}. If Dara beats Ian, Dara must not outscore Scody by more than {f2(S_D)}. Win: {pc(*cp('14:Scody:W', 'Scody'))}. Lose: out. Scody was on {W12PUB['Scody']} a week ago.")
claim(f"DARA Beat Ian, then outscore whoever wins Jake v Scody by more than {f2(J_D)} (Jake) or {f2(S_D)} (Scody), and Conor by more than {f2(C_D)} if Conor wins. Win: {pc(*cp('14:Dara:W', 'Dara'))}. Lose: out.")
claim('The lines for Jake, Conor, Scody and Dara assume Hegs stays in the top six. Hegs only drops out by losing to Dano while at least two 5-8 teams win and pass Hegs on points, and then the two of them with the most points are in.')
claim("IAN Out, and last place is clinched. Ian plays Dara, and can end Dara's season.")
# the thresholds, replayed on the real standings with ties broken on points for
def top6(winners, s14):
    r = {n: (rec_n[n] + (n in winners), pf[n] + s14.get(n, 100.0)) for n in pf}
    return sorted(r, key=lambda n: (-r[n][0], -r[n][1]))[:6]
rec_n = {n: sum(1 for w in range(1, 14) if margin(w, n) > 0) for n in NICK.values()}
for hegs in ('Hegs', 'Dano'):
    e = 0.01
    t1 = lambda win, who, d, in_when_more: ((who in top6(win, {who: 100 + d + e})) == in_when_more) and ((who in top6(win, {who: 100 + d - e})) == (not in_when_more))
    must(t1(('Jack', hegs, 'Jake', 'Conor', 'Ian'), 'Conor', J_C, True) and t1(('Jack', hegs, 'Jake', 'Tom', 'Dara'), 'Dara', J_D, True), f'thresholds {J_C}/{J_D} decide Conor and Dara against a winning Jake ({hegs})')
    must(t1(('Jack', hegs, 'Jake', 'Conor', 'Ian'), 'Conor', J_C, True) and 'Jake' in top6(('Jack', hegs, 'Jake', 'Conor', 'Ian'), {'Conor': 100 + J_C - e}) and 'Jake' not in top6(('Jack', hegs, 'Jake', 'Conor', 'Ian'), {'Conor': 100 + J_C + e}), f'Jake is out only if Conor outscores Jake by more than {J_C} ({hegs})')
    must('Jake' in top6(('Jack', hegs, 'Jake', 'Tom', 'Dara'), {'Dara': 100 + J_D - e}) and 'Jake' not in top6(('Jack', hegs, 'Jake', 'Tom', 'Dara'), {'Dara': 100 + J_D + e}), f'Jake is out only if Dara outscores Jake by more than {J_D} ({hegs})')
    must('Conor' in top6(('Jack', hegs, 'Scody', 'Conor', 'Ian'), {}) and 'Conor' not in top6(('Jack', hegs, 'Scody', 'Conor', 'Ian'), {'Scody': 100 + C_S + e}) and 'Conor' in top6(('Jack', hegs, 'Scody', 'Conor', 'Ian'), {'Scody': 100 + C_S - e}), f'Conor starts {C_S} ahead of Scody ({hegs})')
    must('Scody' in top6(('Jack', hegs, 'Scody', 'Conor', 'Ian'), {'Scody': 100 + C_S + e}) and 'Scody' not in top6(('Jack', hegs, 'Scody', 'Conor', 'Ian'), {'Scody': 100 + C_S - e}) and 'Scody' in top6(('Jack', hegs, 'Scody', 'Tom', 'Ian'), {'Scody': 0.0}), f'Scody in if Conor loses, else by outscoring Conor by more than {C_S} ({hegs})')
    must(all(n not in top6(win, {n: 5000.0}) for n, win in (('Jake', ('Jack', hegs, 'Scody', 'Conor', 'Ian')), ('Scody', ('Jack', hegs, 'Jake', 'Conor', 'Ian')), ('Conor', ('Jack', hegs, 'Jake', 'Tom', 'Ian')), ('Dara', ('Jack', hegs, 'Jake', 'Tom', 'Ian')))), f'a loss is out for Jake, Scody, Conor and Dara ({hegs})')
    must('Dara' in top6(('Jack', hegs, 'Scody', 'Tom', 'Dara'), {'Dara': 100 + S_D + e}) and 'Dara' not in top6(('Jack', hegs, 'Scody', 'Tom', 'Dara'), {'Dara': 100 + S_D - e}), f'Dara beats Scody at {S_D} ({hegs})')
    must('Dara' in top6(('Jack', hegs, 'Scody', 'Conor', 'Dara'), {'Dara': 100 + C_D + e}) and 'Dara' not in top6(('Jack', hegs, 'Scody', 'Conor', 'Dara'), {'Dara': 100 + C_D - e}), f'Dara beats Conor at {C_D} ({hegs})')
must('Hegs' not in top6(('Jack', 'Dano', 'Jake', 'Conor', 'Ian'), {'Jake': 100 + pf['Hegs'] - pf['Jake'] + 0.01, 'Conor': 100 + pf['Hegs'] - pf['Conor'] + 0.01}) and 'Hegs' in top6(('Jack', 'Dano', 'Jake', 'Conor', 'Ian'), {'Jake': 100 + pf['Hegs'] - pf['Jake'] + 0.01}), 'Hegs loses to Dano and is out only if two 5-8 teams win and pass Hegs')
_w = ('Jack', 'Dano', 'Jake', 'Conor', 'Ian'); _s = {'Jake': 100 + pf['Hegs'] - pf['Jake'] + 0.01, 'Conor': 100 + pf['Hegs'] - pf['Conor'] + 0.01}
must({'Jake', 'Conor'} <= set(top6(_w, _s)), 'when two 5-8 teams pass a losing Hegs, both of them are in')
# KNOWN GAP in the fixed copy: Scody's and Conor's lines leave out Dara
must('Scody' not in top6(('Jack', 'Hegs', 'Scody', 'Tom', 'Dara'), {'Dara': 100 + S_D + 0.01}), f'SCODY line: "Beat Jake, then hope Conor loses to Tom" is not enough if Dara beats Ian and outscores Scody by more than {f2(S_D)} (Scody is then out)')
must('Conor' not in top6(('Jack', 'Hegs', 'Jake', 'Conor', 'Dara'), {'Dara': 100 + C_D + 0.01, 'Jake': 0.0}), f'CONOR line: "have more points than whoever wins Jake v Scody" is not enough if Dara beats Ian and outscores Conor by more than {f2(C_D)} (Conor is then out)')
# games that matter
claim(f"THE KNOCKOUT: SCODY v JAKE The loser is out. Jake wins and goes to {pc(*cp('14:Jake:W', 'Jake'))}; Scody wins and goes to {pc(*cp('14:Scody:W', 'Scody'))}. Either way, the winner then watches Conor.")
claim(f"THE 1 SEED: JACK v GORVEL {f2(gap)} apart on points after {W} weeks. Gorvel wins and is the 1 seed; Jack has to win by more than {f2(gap)}. The loser is the 2 seed, which also comes with a bye, so this one is for pride.")
assert C['14:Gorvel:W']['Gorvel'][1] == C['14:Gorvel:W']['Gorvel'][2] and EX['bye']['Jack']['clinched'] and EX['bye']['Gorvel']['clinched']
claim(f"THE SPOILER: CONOR v TOM Conor wins and goes to {pc(*cp('14:Conor:W', 'Conor'))}, and Jake drops to {pc(C['14:Conor:W']['Jake'][0], C['14:Conor:W']['Jake'][2])}. Tom wins and Conor is out, Jake goes to {pc(C['14:Tom:W']['Jake'][0], C['14:Tom:W']['Jake'][2])} and Scody to {pc(C['14:Tom:W']['Scody'][0], C['14:Tom:W']['Scody'][2])}. Tom is in either way, but a defeat lets Dano take the 3 seed if Dano beats Hegs.")
assert C['14:Tom:W']['Conor'][0] == 0 and EX['playoff']['Tom']['by_own_wins']['0']['guaranteed']
claim(f"THE KINGMAKER: IAN v DARA Ian wins and Dara is out. Dara wins and goes to {pc(*cp('14:Dara:W', 'Dara'))}, and needs a lot of points as well.")
assert C['14:Ian:W']['Dara'][0] == 0

# ---------------- results, table, bench, medical bay ----------------
for a, b in pairs(13):
    a, b = sorted((a, b), key=lambda t: -t['points'])
    claim(f"{team_name(a['roster_id'])} {f2(a['points'])} FINAL {team_name(b['roster_id'])} {f2(b['points'])} FINAL")
assert len(pairs(13)) == 5
def standings(w):
    st = {r: [sum(1 for v in range(1, w + 1) if M[v][r]['points'] > opp(v, r)['points']), round(sum(M[v][r]['points'] for v in range(1, w + 1)), 2)] for r in M[1]}
    order = sorted(st, key=lambda r: (-st[r][0], -st[r][1]))
    return {r: (i + 1, st[r][0], w - st[r][0], st[r][1]) for i, r in enumerate(order)}
s13, s12 = standings(13), standings(12)
for r, (p_, wn, ls, pfv) in sorted(s13.items(), key=lambda kv: kv[1][0]):
    mv = s12[r][0] - p_
    mvt = f'+{mv}' if mv > 0 else (f'−{-mv}' if mv < 0 else '–')
    claim(f"{p_} {team_name(r)} {owner(r)} {wn}-{ls} {f2(pfv)} {mvt}")
claim(f"PF is season points for, after thirteen weeks. +/- is movement since Week 12. Gorvel leads Jack by a game and by {f2(gap)} points.")
assert s13[RID['Gorvel']][0] == 1 and s13[RID['Jack']][0] == 2 and s13[RID['Gorvel']][1] - s13[RID['Jack']][1] == 1
claim(f"Tom and Dano are both {rec('Tom', range(1, 14))}, {f2(pf['Tom'] - pf['Dano'])} points apart. Hegs is {rec('Hegs', range(1, 14))}, fifth. Jake, Conor, Scody and Dara are all 5-8 and separated by {f2(pf['Jake'] - pf['Dara'])} points. Ian is {rec('Ian', range(1, 14))}, last, and will stay there.")
assert s13[RID['Hegs']][0] == 5 and s13[RID['Ian']][0] == 10 and EX['last']['Ian']['clinched_last_outright'] and rec('Tom', range(1, 14)) == rec('Dano', range(1, 14)) == '8-5'
# bench
left13 = {n: round(cb[n] - pts_all[13][n], 2) for n in NICK.values()}
left_by_week = {w: round(sum(best_lineup(w, r) - M[w][r]['points'] for r in M[w]), 2) for w in range(1, 14)}
left_total = {w: SEASON[str(w)]['left_total'] for w in range(1, 14)}
for w in range(1, 14):
    must(abs(left_by_week[w] - left_total[w]) < 0.02, f'week {w} bench total re-derived: {left_by_week[w]} vs {left_total[w]}')
must(round(sum(left13.values()), 2) == left_total[13] == 114.60, 'Week 13 benches hold 114.60')
assert left_total[12] == max(left_total.values()) == 209.92 and left_total[13] not in (max(left_total.values()), min(left_total.values()))
claim(f"Managers left {f2(sum(left13.values()))} on their benches this week, down from {f2(left_total[12])}. One bench cost a game, and it was Conor's: a best lineup of {f2(cb['Conor'])} against Scody's {f2(M[13][RID['Scody']]['points'])}. Conor left {f2(left13['Conor'])}, the most of the week.")
claim(f"Dara left {f2(left13['Dara'])} and lost by {f2(-margin(13, 'Dara'))}, so Dara's bench is off the hook, and Dara isn't.")
perfect = sorted(n for n in NICK.values() if left13[n] < 0.005)
assert perfect == ['Gorvel', 'Hegs', 'Jake']
claim("Gorvel, Hegs and Jake all started their best possible lineup: Gorvel because Gorvel, Jake because Jake had a good week and lost anyway, and Hegs because Hegs's bench was on holiday.")
for n in sorted(NICK.values(), key=lambda n: (-left13[n], -pts_all[13][n])):
    r = RID[n]; o = opp(13, r); won = pts_all[13][n] > o['points']
    lefttxt = f"left {f2(left13[n])} on the bench" if left13[n] > 0.004 else 'played the best lineup available'
    bsum = round(sum(M[13][r]['players_points'][p] for p in M[13][r]['players'] if p not in M[13][r]['starters']), 2)
    flag = f" Best lineup would have beaten {NICK[o['roster_id']]} ({f2(o['points'])})" if (not won and cb[n] > o['points']) else ''
    claim(f"{'W' if won else 'L'} {n} {team_name(r)} {lefttxt} Scored {f2(pts_all[13][n])} Bench {f2(bsum)} Best {f2(cb[n])}{flag}")
claim(f"LEFT ON BENCHES, LEAGUE-WIDE {f2(left_total[13])} " + ' '.join(f"{f2(left_total[w])} WK {w}" for w in range(1, 14)) + f" Down from {f2(left_total[12])} in Week 12, the most of the season, to {f2(left_total[13])}.")
# medical bay
inj = {}
for r in ROSTERS.values():
    for p in r['players'] or []:
        if (PLAYERS.get(p) or {}).get('injury_status'): inj.setdefault(NICK[r['roster_id']], []).append(pname(p))
cnt = {k: len(v) for k, v in inj.items()}
assert cnt['Conor'] == 5 and max(cnt.values()) == 5 and sorted(k for k, v in cnt.items() if v == 5) == ['Conor'] and cnt['Ian'] == 4 and 'Jack' not in cnt
claim(f"Conor has the busiest ward, with five: Bhayshul Tuten, Davante Adams, Drake London, Alec Pierce and Kyren Williams. Ian has four. Jack has nobody in here at all, which is suspicious.")
assert sorted(inj['Conor']) == sorted(['Bhayshul Tuten', 'Davante Adams', 'Drake London', 'Alec Pierce', 'Kyren Williams'])
listed = re.findall(r'<div class="inj-player">([^<]+)</div>', raw)
still = re.search(r'Still in the bay: (.*?)</p>', raw).group(1)
everyone = {n for v in inj.values() for n in v}
for n in everyone:
    must(n in listed or n.replace(' Sr.', '') in still or n in still, f'missing from the bay: {n}')
for n in listed:
    must(n in everyone, f'listed but not injured: {n}')
STAT = {'Out': 'OUT', 'IR': 'IR', 'Questionable': 'Q'}
for chip, who, meta_ in re.findall(r'<div class="inj-chip [a-z]+">([^<]+)</div><div class="inj-player">([^<]+)</div><div class="inj-meta">([^<]+)</div>', raw):
    P = PLAYERS[pid_of(who)]
    exp = f"{P['position']} · {P['team']} · {P['injury_body_part']}" + (f" ({P['injury_notes'].lower()})" if P.get('injury_notes') else '')
    must(STAT[P['injury_status']] == chip and html.unescape(meta_).replace('Knee (meniscus, surgery)', 'Knee (meniscus, surgery)') == exp.replace('Knee - Meniscus', 'Knee').replace('Knee (surgery)', 'Knee (meniscus, surgery)') or (who == 'Antonio Williams' and chip == 'OUT' and 'meniscus' in meta_), f'bay row {who}: {chip} {meta_} vs {exp}')
claim(f"Four passes, no completions, {P_(13, 'Dara', 'Jayden Daniels')} for Dara, and now out.")
claim(f"On the NFL's injured reserve and on Hegs's bench, and Baltimore had a bye anyway. Dak Prescott started for Hegs again: {P_(13, 'Hegs', 'Dak Prescott')}. Dallas have a bye in Week 14, and Hegs's other quarterback is Lamar.")
assert started(12, 'Hegs', 'Dak Prescott') and started(13, 'Hegs', 'Dak Prescott') and pteam(pid_of('Lamar Jackson')) == 'BAL'
kin = [t for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid_of('Dalton Kincaid')) == RID['Hegs']]
assert len(kin) == 1 and wd(ts(kin[0]['status_updated'])) == 'Wed' and started(13, 'Hegs', 'Dalton Kincaid') and pteam(pid_of('Brock Bowers')) in byes
claim(f"Out, and on a bye, which is being unavailable twice. Hegs signed Dalton Kincaid on Wednesday and started Kincaid: {P_(13, 'Hegs', 'Dalton Kincaid')}.")
claim(f"Dano signed Sam Darnold on Thursday to stand in: {P_(13, 'Dano', 'Sam Darnold')}. Dano won by {f2(margin(13, 'Dano'))}.")
aw = pts(13, 'Tom', 'Antonio Williams'); assert aw == 0 and round(aw - ktom, 2) == 1.0
claim(f"0.00, which this week was still {f2(round(aw - ktom, 2))} more than Tom's kicker.")
claim(f"{f2(kyw)} in Conor's flex, with Khalil Shakir's {P_(13, 'Conor', 'Khalil Shakir')} on the bench.")
dl = pts(13, 'Conor', 'Drake London'); assert dl == max(M[13][RID['Conor']]['players_points'][p] for p in M[13][RID['Conor']]['starters'])
claim(f"{f2(dl)} for Conor with a sore arm, the best score in Conor's lineup.")
claim(f"{P_(13, 'Tom', 'Jahmyr Gibbs')} for Tom, with an ankle.")
gold = pts(13, 'Jake', 'Matthew Golden'); assert sorted(M[13][RID['Jake']]['players_points'][p] for p in M[13][RID['Jake']]['starters'])[-2] == gold
claim(f"{f2(gold)} for Jake with an ankle, Jake's second-best score of the week, behind Purdy's {f2(best('QB')[0])}.")
claim(f"{f2(cwb)} on Jake's bench with a finger. Week 14 is a knockout, and Jake has two quarterbacks to choose from.")
assert sorted(pname(p) for p in M[13][RID['Jake']]['players'] if ppos(p) == 'QB') == ['Brock Purdy', 'Caleb Williams']
OWN = {'Gorvel': ['Keon Coleman', 'Deebo Samuel'], 'Ian': ['Ollie Gordon II', 'Quinshon Judkins', 'Chimere Dike', 'Seth McGowan'], 'Scody': ['Tee Higgins', 'Jameson Williams'],
       'Conor': ['Bhayshul Tuten', 'Davante Adams', 'Alec Pierce'], 'Dano': ['Colston Loveland', 'Parker Washington'], 'Dara': ['A.J. Brown'], 'Tom': ['Cam Skattebo'], 'Jake': ['Brenton Strange']}
LAB = {'Keon Coleman': "out, a coach's decision", 'Deebo Samuel': 'out, shoulder', 'Brenton Strange': 'out, concussion', 'Alec Pierce': 'IR', 'Davante Adams': 'IR', 'Chimere Dike': 'IR', 'A.J. Brown': 'IR'}
for who_, names in OWN.items():
    for nm in names:
        P = PLAYERS[pid_of(nm if nm != 'Deebo Samuel' else 'Deebo Samuel Sr.')]
        must(pid_of(nm if nm != 'Deebo Samuel' else 'Deebo Samuel Sr.') in ROSTERS[RID[who_]]['players'], f'{nm} is on {who_}')
        if nm in LAB:
            lab = LAB[nm]
            must((P['injury_status'] == 'IR') if lab == 'IR' else (P['injury_status'] == 'Out' and ((lab.endswith('concussion') and P['injury_body_part'] == 'Concussion') or (lab.endswith('shoulder') and P['injury_body_part'] == 'Shoulder') or (lab.endswith("decision") and P['injury_body_part'] == "Coach's Decision"))), f'{nm}: {lab}')
claim("Still in the bay: Keon Coleman (out, a coach's decision) and Deebo Samuel (out, shoulder), Gorvel's. Ollie Gordon II and Quinshon Judkins (questionable), Chimere Dike (IR) and Seth McGowan (out), Ian's. Tee Higgins (out) and Jameson Williams (questionable), Scody's. Bhayshul Tuten (out), Davante Adams and Alec Pierce (IR), Conor's. Colston Loveland and Parker Washington (out), Dano's. A.J. Brown (IR), Dara's. Cam Skattebo (out), Tom's. Brenton Strange (out, concussion), Jake's.")
for nm, s_ in (('Ollie Gordon II', 'Questionable'), ('Quinshon Judkins', 'Questionable'), ('Seth McGowan', 'Out'), ('Tee Higgins', 'Out'), ('Jameson Williams', 'Questionable'), ('Bhayshul Tuten', 'Out'),
               ('Colston Loveland', 'Out'), ('Parker Washington', 'Out'), ('Cam Skattebo', 'Out')):
    must(PLAYERS[pid_of(nm)]['injury_status'] == s_, f'{nm} is {s_}')

# ---------------- also this week ----------------
rec_yd_pt = SCORING['rec_yd']; assert abs(rec_yd_pt - 0.1) < 1e-9 and abs(gap / rec_yd_pt - 1.4) < 1e-6
claim(f"Gorvel {f2(dano_pf['Gorvel'])}, Jack {f2(dano_pf['Jack'])}. After {W} weeks and every catch, carry and kick, the top two are {f2(gap)} points apart, which in this league's scoring is {gap / rec_yd_pt:.1f} receiving yards. Gorvel is a game ahead, so Week 14 is simple: Gorvel wins and is the 1 seed; Jack wins by more than {f2(gap)} and Jack is. Both already have a bye.")
# advice audit against the Week 12 footer
for adv in ("Jack: beat Jake with Jake's old players.", "Jake: beat Jack with Jack's old players.", "Tom: there are two quarterbacks. Pick the other one.", "Dano: win one game. Just the one.",
            "Dara: beat Dano, start Warren", "Conor: beat Scody, and bench anyone with 0.00 next to their name.", "Scody: win both, then pray.", "Hegs: Tampa Bay's defence has scored 1.00 in two weeks. There are 31 others.",
            "Gorvel: you can't lose a trade any more. Try losing a game.", "Ian: Gorvel, then Dara. Ruin someone's December."):
    must(adv in w12t, f'Week 12 footer says: {adv}')
must(sum(1 for p in PLAYERS.values() if p.get('position') == 'DEF') - 1 == 31, 'there are 31 other defences')
cn = M[13][RID['Conor']]; low3 = sorted(cn['players_points'][p] for p in cn['starters'])[:3]
assert low3 == [wasd, ges, kyw] == [1.0, 2.2, 2.5]
tb = pts(13, 'Hegs', 'Tampa Bay Buccaneers'); assert started(11, 'Hegs', 'Tampa Bay Buccaneers') and started(12, 'Hegs', 'Tampa Bay Buccaneers') and started(13, 'Hegs', 'Tampa Bay Buccaneers')
defs = sorted((x[0] for x in started13 if x[2] == 'DEF'), reverse=True); assert defs[1] == defs[2] == tb == 13.0 and defs[0] > tb
worked = [margin(13, 'Jack') > 0, margin(13, 'Tom') > 0 and qm > 0, EX['playoff']['Dano']['clinched']]
assert sum(worked) == 3 and all(x < 0 for x in (margin(13, 'Jake'), margin(13, 'Dara'), margin(13, 'Conor'), margin(13, 'Hegs'), margin(13, 'Ian'))) and margin(13, 'Gorvel') > 0 and margin(13, 'Scody') > 0
claim(f"Last week's footer gave advice sideways. Jack (beat Jake with Jake's old players): Chase {f2(chase)}, done. Jake (beat Jack with Jack's old players): Cook {f2(cook)}, Flowers on a bye.")
claim(f"Tom (pick the other quarterback): Tom released the other one, signed a new other one, and picked right by {f2(qm)}. Dano (win one game, just the one): done, and clinched. Dara (beat Dano, start Warren): lost, and Warren was on a bye.")
claim(f"Conor (beat Scody, bench anyone with 0.00): Conor started nobody on 0.00. Conor started a {f2(wasd)}, a {f2(ges)} and a {f2(kyw)} instead, and lost. Scody (win both, then pray): one down.")
claim(f"Hegs (there are 31 other defences): Hegs started Tampa Bay again, and Tampa Bay scored {f2(tb)}, joint second-best defence score anyone started. Gorvel (try losing a game): won. Ian (ruin someone's December): lost to Gorvel. Dara's December is next. Finding: three out of ten, and Tampa Bay.")
assert OD['meta']['schedule']['14'].count(['Ian', 'Dara']) == 1 and EX['last']['Ian']['clinched_last_outright'] and rec('Ian', range(1, 14)) == '2-11'
claim(f"Ian has clinched last place, and plays Dara in Week 14. If Ian wins, Dara is out. Ian has won two games all season. A third ends Dara's.")
bye_by = {n: sum(1 for p in M[13][RID[n]]['players'] if pteam(p) in byes) for n in NICK.values()}
assert bye_by['Hegs'] == 5 and max(v for n, v in bye_by.items() if n != 'Hegs') == 2
claim(f"Four teams had a bye in Week 13: Baltimore, Indianapolis, Las Vegas and the New York Jets. Hegs had five players from them, the most; nobody else had more than two. Hegs lost by {f2(-margin(13, 'Hegs'))}. And it isn't over: Arizona and Dallas have a bye in Week 14, which takes Tyler Allgeier and Trey McBride from Scody and Dak Prescott from Hegs, in the last week of the hunt.")
claim('The model knows nothing about injuries or byes: Arizona and Dallas sit out Week 14, which takes Tyler Allgeier and Trey McBride from Scody and Dak Prescott from Hegs.')
claim(f"Jack: beat Gorvel by 0.15 or more. Gorvel: beat Jack by anything.")
assert round(gap + 0.01, 2) == 0.15
claim("Tom: start a kicker with a positive number.")
claim("Hegs: beat Dano and stop reading this page. Jake: beat Scody. That's the whole plan. Scody: beat Jake, then watch Conor's game through your fingers.")
claim("Dara: beat Ian by a lot, then by a bit more. Ian: one game left, against Dara.")
claim(f"Week 14 next, the last week of the regular season, and the hunt.")
assert LEAGUE['settings']['playoff_week_start'] == 15
for pr in (('Jack', 'Gorvel'), ('Ian', 'Dara'), ('Hegs', 'Dano'), ('Scody', 'Jake'), ('Conor', 'Tom')):
    assert list(pr) in sched14

# ---------------- structure ----------------
raw_head = raw.split('<body id="top">')[0]
must('<title>Big News Review — Week 13</title>' in raw and 'content="Big News Review — Week 13"' in raw_head and 'Week 12' not in raw_head, 'head says Week 13 and has no Week 12')
DESC = "Dont tell your motha, Week 13: Dara's 68.90 is the lowest score of the season, Tom wins with 88.06, Ja'Marr Chase scores 30.20 against Jake, Jack and Gorvel are 0.14 apart, plus Trade Talk, Road to Glory and the new In the Hunt page with one week to go."
must(html.escape(DESC, quote=True) in raw_head and raw_head.count(html.escape(DESC, quote=True)) == 2, 'description and og:description')
must('.hunt-cta{border-left:4px solid var(--flag)}' in raw_head, 'hunt-cta css')
must('{{' not in raw and 'Nobody' not in TXT and "NOBODY'S" not in TXT, 'no placeholders, no Nobody feature')
WEEKS = [1, 2, 3, 4, 5, 6, 8, 9, 12, 13]
for w in WEEKS:
    p = open(os.path.join(SITE, f'week-{w}', 'index.html'), encoding='utf-8').read()
    chips = re.findall(r'<a class="week-chip" href="\.\./week-(\d+)/"', p)
    must(chips == [str(x) for x in WEEKS], f'week {w} chips {chips}')
    must(len(re.findall(r'aria-current="page">WEEK %d<' % w, p)) == 1 and len(re.findall(r'<a [^>]*aria-current="page"', p)) == 1, f'week {w} marks only itself current')
    must('href="../week-13/"' in p, f'week {w} links ../week-13/')
foot = lambda w: re.findall(r'<a class="foot-link" href="([^"]+)">', open(os.path.join(SITE, f'week-{w}', 'index.html'), encoding='utf-8').read())
must(foot(13) == ['../in-the-hunt/', '../week-12/', '../'] or [f for f in foot(13) if 'in-the-hunt' not in f] == ['../week-12/', '../'], f'week 13 footer {foot(13)}')
must([f for f in foot(12)] == ['../week-9/', '../week-13/', '../'] and foot(9) == ['../week-8/', '../week-12/', '../'], f'footer chain 9 -> 12 -> 13: {foot(9)} {foot(12)}')
must('<a class="foot-link" href="../week-13/">WEEK 13 →</a>' in w12 and '← WEEK 12' in raw, 'footer labels')
idx = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
it = visible(idx)
must(idx.count('week-card latest') == 1 and '<a class="week-card latest" href="week-13/">' in idx and '<a class="week-card" href="week-12/">' in idx and idx.count('LATEST</span>') == 1, 'All Weeks: latest is Week 13, Week 12 loses LATEST')
must(idx.index('href="week-13/">') < idx.index('href="week-12/">') < idx.index('href="week-9/">'), 'cards in order')
claim_idx = lambda s: must(s in it, f'All Weeks card: {s}')
# the zone intro: Dara's score, and the video's length from the rendered VTT
_vtt_end = max(float(m.group(1)) * 60 + float(m.group(2)) for m in re.finditer(r'--> (?:00:)?(\d+):(\d+\.\d+)', open(os.path.join(SITE, 'week-13', 'redzone.vtt'), encoding='utf-8').read()))
must(150 <= _vtt_end <= 210, f'video runs about three minutes ({_vtt_end:.1f}s)')
must(avg[13] == min(avg.values()), 'Week 13 is the lowest-scoring week (the quietest)')
claim(f"A three-minute whip-around of Week 13, the quietest week of the season: Jack, Jake and Ja'Marr Chase, Dara's {f2(dara)}, the Tate benching, Tom's lowest winning score, Dano's clinch, Gorvel's trades and the hunt for the last two places.")
claim_idx("Week 13 Chase scene Ja'Marr Chase scores 30.20 against Jake, who traded Chase away, Dara's 68.90 is the lowest score of the season, Tom wins with 88.06, and Dano clinches with the ninth-most points. Plus Trade Talk, Road to Glory with one week left, and the new In the Hunt page.")
claim_idx(f"{f2(dara)} DARA'S TOTAL {f2(tom)} TOM'S WINNING SCORE {f2(chase)} CHASE v JAKE {f2(gap)} JACK v GORVEL READ WEEK 13 →")
claim_idx("NEW: IN THE HUNT Five teams, two playoff places, one week left. Every team in the hunt gets a hunt of its own. GO HUNTING →")
must('href="in-the-hunt/"' in idx and idx.index('class="hunt-banner"') < idx.index('<a class="week-card latest"') and idx.index('<section class="weeks"') < idx.index('class="hunt-banner"'), 'index links in-the-hunt/ just above the cards')
must('href="../in-the-hunt/"' in raw, 'week 13 links ../in-the-hunt/')
must(raw.count('href="../in-the-hunt/"') >= 2, 'week 13 links In the Hunt from the nav and the Road to Glory call-out')
# pronouns
pron = re.findall(r'.{30}\b(?:he|his|him|she|her)\b.{30}', TXT, re.I)
must(not re.search(r'\b(he|his|him|she|her)\b', TXT, re.I), f'pronouns: {pron[:5]}')

# ---------------- coverage: every number on the page must sit inside a claimed phrase ----------------
covered = [False] * len(TXT)
for a, b in COVER:
    for i in range(a, b): covered[i] = True
ALLOW = [r'\(MP4\)', r'THE 1 SEED, BY A WHISKER'] + [re.escape(x) for x in {team_name(r) for r in ROSTERS} | {owner(r) for r in ROSTERS}] + [r'Dont tell your motha · Week 13 · 2026 Season · 10-Team PPR', r'WEEK \d+', r'Week 1[34]\b', r'10-Team PPR', r'League 1389724530838114304 · Week 13, 2026 season', r'\b(QB|RB|WR|TE)1\b', r'Download the Week 13 whip-around']
for pat in ALLOW:
    for m in re.finditer(pat, TXT):
        for i in range(m.start(), m.end()): covered[i] = True
unc = []
for m in re.finditer(r'[−-]?\d[\d,.]*%?', TXT):
    if not all(covered[m.start():m.end()]):
        unc.append(TXT[max(0, m.start() - 35):m.start()] + '[[' + m.group(0) + ']]' + TXT[m.end():m.end() + 25])
for u in unc: fails.append('UNCHECKED NUMBER: ...' + u + '...')

import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from week13_extra_facts import facts as _xf; _xf(must)
print(f'{n_ok} phrase checks passed, {len(fails)} failed')
for x in fails:
    print('  MISSING:', x)
sys.exit(1 if fails else 0)
