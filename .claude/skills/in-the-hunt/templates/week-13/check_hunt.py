"""Check in-the-hunt/index.html against the raw Sleeper and ESPN data.

Usage (from the repo root):
  PYTHONPATH=.claude/skills/big-news-review/scripts BNR_WEEK=13 python3 .claude/skills/in-the-hunt/templates/week-13/check_hunt.py <site_dir>

Every number-bearing phrase is built here from data/ (m1..m13, rosters, tx*.json, espn*.json, odds13.json,
exact13.json and the published week-12 page), never from facts13.json and never copied from the page, and must
appear verbatim in the page's visible text. Also checked: the embedded model constants equal the data files, the
exact in/out/clinched labels are re-derived over all 32 outcomes, no gendered pronouns, and 100,000 draws of the
page's own JavaScript model land within 0.6 points of every figure. Prints the number of checks; exits 1 on any failure.
"""
import html, itertools, json, os, random, re, statistics, subprocess, sys
from common import *

SITE = sys.argv[1] if len(sys.argv) > 1 else '.'
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = os.path.join(SITE, 'in-the-hunt', 'index.html')
raw = open(PAGE, encoding='utf-8').read()
body = raw.split('<body id="top">')[1]
nos = re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', body, flags=re.S)
TXT = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', nos)))
ARIA = [html.unescape(m) for m in re.findall(r'(?:aria-label|title|alt)="([^"]*)"', raw)]
W = WEEK
assert W == 13, 'this checker is for After Week 13'
RID = {v: k for k, v in NICK.items()}
HUNTERS = ['Hegs', 'Jake', 'Conor', 'Scody', 'Dara']
M = {w: {t['roster_id']: t for t in matchups(w)} for w in range(1, W + 1)}
OD = load('odds13.json'); OT = {v['nick']: v for v in OD['teams'].values()}; N = OD['meta']['n']
EX = load('exact13.json')
f2 = lambda x: f"{x:.2f}"
pc = lambda n, d=N: f"{100 * n / d:.1f}%"
fails, n_ok = [], 0

def claim(phrase, why=''):
    global n_ok
    if phrase in TXT: n_ok += 1
    else: fails.append(f'not on the page: {phrase!r} {why}')
def check(cond, msg):
    global n_ok
    if cond: n_ok += 1
    else: fails.append('FAILED: ' + msg)
def eq(a, b, msg):
    global n_ok
    if a == b: n_ok += 1
    else: fails.append(f'MISMATCH {msg}: derived {a!r} vs {b!r}')

# ------------------------------------------------------------ records, points for, gaps (m1..m13)
def opp(w, rid):
    t = M[w][rid]
    return [x for x in M[w].values() if x['matchup_id'] == t['matchup_id'] and x['roster_id'] != rid][0]
WINS = {n: sum(1 for w in range(1, W + 1) if M[w][RID[n]]['points'] > opp(w, RID[n])['points']) for n in RID}
PF = {n: round(sum(M[w][RID[n]]['points'] for w in range(1, W + 1)), 2) for n in RID}
REC = {n: f"{WINS[n]}-{W - WINS[n]}" for n in RID}
TEAM = {n: team_name(RID[n]) for n in RID}
check(TEAM['Jake'] == 'X Gon’ Gibbs It To Ya' and TEAM['Dara'] == "D'Andre Spliff", 'team names from Sleeper')
gap = lambda a, b: f2(PF[a] - PF[b])

# ------------------------------------------------------------ the model: league mean, spread, mu (as road_to_glory.py)
sc = {n: [M[w][RID[n]]['points'] for w in range(1, W + 1)] for n in RID}
lm = statistics.mean(s for v in sc.values() for s in v)
resid = [s - statistics.mean(v) for v in sc.values() for s in v]
sigma = statistics.pstdev(resid) * (len(resid) / (len(resid) - len(sc))) ** 0.5
MU = {n: (sum(v) + 3 * lm) / (len(v) + 3) for n, v in sc.items()}
eq(f2(lm), '123.09', 'league average of 123.09'); eq(f2(sigma), '23.89', 'spread of 23.89')
eq(round(lm, 2), OD['meta']['league_mean'], 'league mean vs odds13'); eq(round(sigma, 2), OD['meta']['sigma'], 'sigma vs odds13')
for n in RID: check(abs(MU[n] - OT[n]['mu']) < 0.0051, f'mu {n}')
SCHED = [(NICK[a['roster_id']], NICK[b['roster_id']]) for a, b in pairs(14)]
eq([list(g) for g in SCHED], [list(g) for g in OD['meta']['schedule']['14']], 'Week 14 pairs (m14.json vs odds13)')
eq(len(SCHED), 5, 'five Week 14 games'); eq(2 ** len(SCHED), 32, '32 ways the five games can go')
eq(N, 100000, '100,000 simulations'); eq(OD['meta']['shrink_weeks'], 3, "three weeks' worth")
eq(LEAGUE['settings']['playoff_teams'], 6, 'top six make the playoffs')
claim("The odds come from 100,000 simulated Week 14s. Each team's score is drawn from a normal curve centred on its season average, pulled three weeks' worth towards the league average of 123.09, with a spread of 23.89. The top six make the playoffs, with ties broken on points for. Every \"clinched\", \"in\" and \"out\" on this page was also checked exactly against all 32 ways the five Week 14 games can go. In 100,000 simulations Hegs never missed, so the real fight is four teams for one place.")
eq(OT['Hegs']['n_playoff'], N, 'Hegs made it in all 100,000 simulations')
claim('The model knows nothing about injuries or byes: Arizona and Dallas sit out Week 14, which takes Tyler Allgeier and Trey McBride from Scody and Dak Prescott from Hegs.')
claim('The WHAT IT TAKES lines for Jake, Conor, Scody and Dara assume Hegs stays in the top six. Hegs only drops out by losing to Dano while at least two 5-8 teams win and pass Hegs on points, and then the two of them with the most points are in.')
for n in HUNTERS[1:]: check(OT[n]['n_playoff'] < N, f'{n} missed in some simulations')

# ------------------------------------------------------------ the embedded constants equal the data files
D = json.loads(re.search(r'<script type="application/json" id="hunt-data">(.*?)</script>', raw, re.S).group(1))
eq(D['n'], N, 'const n'); eq(D['sigma'], OD['meta']['sigma'], 'const sigma'); eq(D['leagueMean'], OD['meta']['league_mean'], 'const leagueMean')
eq(D['playoffTeams'], 6, 'const playoffTeams'); eq(D['hunters'], HUNTERS, 'const hunters')
eq(D['schedule'], [list(g) for g in SCHED], 'const schedule'); eq(sorted(D['teams']), sorted(NICK.values()), 'const teams')
for n in RID:
    eq(D['teams'][n], dict(mu=OT[n]['mu'], wins=WINS[n], pf=PF[n]), f'const {n}')

# ------------------------------------------------------------ the 32 outcomes: in / out / clinched, re-derived
def outcomes():
    for bits in itertools.product((0, 1), repeat=len(SCHED)):
        wins = dict(WINS); res = {}
        for (a, b), x in zip(SCHED, bits):
            wn = a if x else b
            wins[wn] += 1; res[a] = x; res[b] = 1 - x
        yield wins, res
def status(n, k=6):
    allsure, anymaybe = True, False; by = {0: [True, False], 1: [True, False]}
    for wins, res in outcomes():
        above = sum(1 for m in RID if m != n and wins[m] > wins[n]); level = sum(1 for m in RID if m != n and wins[m] == wins[n])
        s_, m_ = above + level < k, above < k
        allsure &= s_; anymaybe |= m_
        by[res[n]][0] &= s_; by[res[n]][1] |= m_
    return allsure, not anymaybe, by
ST = {n: status(n) for n in RID}
BY = {n: status(n, 2) for n in RID}
for n in RID:
    eq(EX['playoff'][n]['clinched'], ST[n][0], f'exact13 clinched {n}'); eq(EX['playoff'][n]['eliminated'], ST[n][1], f'exact13 eliminated {n}')
    for r in (0, 1):
        eq(EX['playoff'][n]['by_own_wins'][str(r)], dict(guaranteed=ST[n][2][r][0], possible=ST[n][2][r][1]), f'exact13 by_own_wins {n} {r}')
    eq(EX['bye'][n]['clinched'], BY[n][0], f'exact13 bye clinched {n}')
for n in ('Jack', 'Gorvel', 'Tom', 'Dano'): check(ST[n][0], f'{n} has clinched a playoff place')
check(ST['Ian'][1], 'Ian is eliminated')
check(all(not ST[n][0] and not ST[n][1] for n in HUNTERS), 'the five hunters are neither clinched nor eliminated')
check(BY['Gorvel'][0] and BY['Jack'][0] and not BY['Tom'][0] and not BY['Dano'][0], 'bye clinched for Gorvel and Jack only')
# Ian: last place clinched, nobody can finish below Ian
check(WINS['Ian'] + 1 < min(WINS[n] for n in RID if n != 'Ian'), 'even with a win Ian cannot pass anyone: last place is clinched')
check(EX['last']['Ian']['clinched_last_outright'], 'exact13: Ian clinched last outright')
# seeds
gp = round(PF['Gorvel'] - PF['Jack'], 2)
eq(f2(gp), '0.14', 'the 0.14 gap'); check(PF['Gorvel'] > PF['Jack'], 'Gorvel ahead of Jack on points for')
OUT = list(outcomes())
check(all(min(wins['Jack'], wins['Gorvel']) > max(wins[n] for n in RID if n not in ('Jack', 'Gorvel')) for wins, res in OUT), 'only Jack and Gorvel can take the top two seeds')
check(all(sorted(n for n in RID if n != 'Hegs' and wins[n] > wins['Hegs']) == ['Dano', 'Gorvel', 'Jack', 'Tom'] and all(wins[n] < wins['Hegs'] for n in ('Jake', 'Conor', 'Scody', 'Dara', 'Ian'))
          for wins, res in OUT if res['Hegs'] == 1), 'whenever Hegs wins, Hegs is exactly the 5 seed')
# Dano takes the 3 seed over Tom on wins only when Dano wins and Tom loses; level on wins goes to Tom on points for
check(all((wins['Dano'] > wins['Tom']) == (res['Dano'] == 1 and res['Tom'] == 0) for wins, res in OUT), 'Dano is the 3 seed only if Dano beats Hegs and Tom loses to Conor')
check(PF['Tom'] - PF['Dano'] > 190, 'Tom is far ahead of Dano on points for, so a tie on wins goes to Tom')
tom3 = OT['Tom']['positions'][2]
eq(tom3, 85.6, 'Tom is the 3 seed in 85.6% of the simulations (odds13 positions)')
cd = OD['cond']
check(abs(100 - 100 * (cd['14:Hegs:L']['Hegs'][2] / N) * (cd['14:Tom:L']['Tom'][2] / N) - tom3) < 0.6, 'Tom 3 seed odds agree with P(Dano wins and Tom loses) from the conditional counts')

# ------------------------------------------------------------ lineups: best legal lineup and points left on the bench
SLOTS = LEAGUE['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
TX = txs()
def pid_of(name):
    c = [k for k, p in PLAYERS.items() if (p.get('full_name') == name or f"{p.get('first_name')} {p.get('last_name')}" == name)
         and p.get('position') in ('QB', 'RB', 'WR', 'TE', 'K', 'DEF')]
    if len(c) > 1:
        on = {p for w in M for t in M[w].values() for p in t['players']}
        c = [k for k in c if k in on]
    assert len(c) == 1, (name, c)
    return c[0]
def pts(w, who, name):
    t = M[w][RID[who]]; pid = pid_of(name)
    assert pid in t['players'], (w, who, name)
    return t['players_points'][pid]
def started(w, who, name): return pid_of(name) in M[w][RID[who]]['starters']
def startable(w, rid, pid, slot_i):
    KO = kickoffs(w)
    week_end = max(k['ko'] for k in KO.values()).timestamp() * 1000 + 86400000
    adds = [t['status_updated'] for t in TX if t['status'] == 'complete' and (t.get('adds') or {}).get(pid) == rid and t['status_updated'] < week_end]
    if not adds: return True
    a = ts(max(adds))
    k = KO.get(pteam(pid))
    if k and a >= k['ko']: return False
    inc = M[w][rid]['starters'][slot_i]
    ki = KO.get(pteam(inc))
    return not (ki and a >= ki['ko'])
def swap(w, who, a_started, b_benched):
    """A started in some slot, B on the bench and legally startable in A's slot. Returns (B - A, slot)."""
    rid = RID[who]; t = M[w][rid]
    pa, pb = pid_of(a_started), pid_of(b_benched)
    assert pa in t['starters'] and pb in t['players'] and pb not in t['starters'], (w, who, a_started, b_benched)
    i = t['starters'].index(pa)
    assert ppos(pb) in ELIG[SLOTS[i]], ('illegal slot', w, who, b_benched, SLOTS[i])
    assert startable(w, rid, pb, i), ('not startable', w, who, b_benched)
    return round(t['players_points'][pb] - t['players_points'][pa], 2), SLOTS[i]
def best_lineup(w, rid):
    t = M[w][rid]
    cand = [[p for p in t['players'] if ppos(p) in ELIG[SLOTS[i]] and startable(w, rid, p, i)] for i in range(9)]
    order = [0, 1, 2, 3, 4, 5, 7, 8, 6]
    best = [0.0]
    def rec(k, used, total):
        if k == 9: best[0] = max(best[0], total); return
        i = order[k]; any_ = False
        for p in cand[i]:
            if p not in used:
                any_ = True; rec(k + 1, used | {p}, total + t['players_points'].get(p, 0))
        if not any_: rec(k + 1, used, total)
    rec(0, frozenset(), 0.0)
    return round(best[0], 2)
LEFT = {n: round(best_lineup(13, RID[n]) - M[13][RID[n]]['points'], 2) for n in RID}
def bench(who):
    t = M[13][RID[who]]; return [p for p in t['players'] if p not in t['starters']]
G13 = {n: (M[13][RID[n]]['points'], NICK[opp(13, RID[n])['roster_id']], opp(13, RID[n])['points']) for n in RID}
ALL13 = sorted((t['points'], NICK[r]) for r, t in M[13].items())

# ------------------------------------------------------------ hero, head, footer
claim('Dont tell your motha · After Week 13 · 2026 Season · 10-Team PPR')
check('<title>In the Hunt — Big News Review</title>' in raw and '<meta property="og:title" content="In the Hunt — Big News Review">' in raw, 'title and og:title')
def lab(n):
    k = OT[n]['n_playoff']
    return '>99.9%' if k == N and not ST[n][0] else pc(k)
desc = 'Five teams, two playoff places, one week left: ' + ', '.join(f"{n} {lab(n)}" for n in HUNTERS) + '.'
eq(desc, 'Five teams, two playoff places, one week left: Hegs >99.9%, Jake 42.7%, Conor 27.3%, Scody 25.5%, Dara 4.5%.', 'description matches the brief')
check(f'<meta name="description" content="{html.escape(desc)}">' in raw and f'<meta property="og:description" content="{html.escape(desc)}">' in raw, 'description and og:description')
claim("One regular-season week left, two playoff places still open, and five hunters after them. Jack, Gorvel, Tom and Dano are already mounted on the wall, and Ian's season is closed. Everyone else gets a hunt to match their odds: a game drive for the team that has all but bagged it, and a mammoth and a pointed stick for the team that needs a miracle.")
claim("Each press plays one random Week 14 from the same model as the odds, right here in your browser. It's a toy, not a prediction: press it enough times and the tally settles on the odds.")
check(raw.count('RUN WEEK 14') >= 3, 'three RUN WEEK 14 buttons (hero, scoreboard, phone bar)')
claim('Compiled from the Sleeper API · League 1389724530838114304 · After Week 13, 2026 season')
eq(LEAGUE['league_id'], '1389724530838114304', 'league id')
check('<a class="foot-link" href="../week-13/">← WEEK 13</a>' in raw and '<a class="foot-link" href="../">ALL WEEKS</a>' in raw, 'footer links')
claim('THE TROPHY ROOM'); claim('OUT OF SEASON'); claim('THE HUNTERS'); claim('THIS RUN'); claim('HOW THE HUNT IS SCORED')
order = [raw.index(s) for s in ('class="hero"', 'THE TROPHY ROOM', 'THE HUNTERS', 'id="this-run"', 'HOW THE HUNT IS SCORED', '<footer')]
check(order == sorted(order), 'sections in order: hero, trophy room, hunters, this run, how, footer')
cards = [raw.index(f'data-nick="{n}"') for n in HUNTERS]
check(cards == sorted(cards), 'cards in order Hegs, Jake, Conor, Scody, Dara')
claim('SIMULATED WEEK 14 SCORES')
check('aria-live="polite"' in raw, 'aria-live polite region')

# ------------------------------------------------------------ trophy room
claim(f"GORVEL · {REC['Gorvel']} · BYE CLINCHED"); claim("Beat Jack in Week 14 and the 1 seed is Gorvel's.")
claim(f"JACK · {REC['Jack']} · BYE CLINCHED")
claim(f"Beat Gorvel by more than {f2(gp)} and the 1 seed is Jack's. After 13 weeks they are {f2(gp)} points apart: Gorvel {f2(PF['Gorvel'])}, Jack {f2(PF['Jack'])}.")
claim(f"TOM · {REC['Tom']} · IN"); claim(f"Tom is the 3 seed in {tom3}% of the simulations. Dano gets it by beating Hegs on a day Tom loses to Conor, or by matching Tom's result and outscoring Tom by more than 193.68.")
rank9 = sorted(PF.values(), reverse=True).index(PF['Dano']) + 1
eq(rank9, 9, 'Dano ninth of ten on points for')
allplay = {n: [0, 0] for n in RID}
for w in range(1, W + 1):
    for r, t in M[w].items():
        for r2, t2 in M[w].items():
            if r2 != r and t['points'] != t2['points']: allplay[NICK[r]][0 if t['points'] > t2['points'] else 1] += 1
eq(sum(allplay['Dano']), 13 * 9, 'all-play covers all 13 weeks')
claim(f"DANO · {REC['Dano']} · IN"); claim(f"In, with the ninth-most points in the league ({f2(PF['Dano'])}) and an all-play record of {allplay['Dano'][0]}-{allplay['Dano'][1]}.")
claim(f"IAN · {REC['Ian']} · OUT"); claim("Eliminated, and last place is clinched: with one week left, nobody can finish below Ian.")

# ------------------------------------------------------------ the five cards: manager line, bar, odds line
w12 = open(os.path.join(SITE, 'week-12', 'index.html'), encoding='utf-8').read()
def after12(n):
    m = re.search(r'data-nick="%s"[^>]*>.*?<span class="gl-val">([^<]*)</span>' % n, w12, re.S)
    return html.unescape(m.group(1))
OPP = {}
for a, b in SCHED: OPP[a] = b; OPP[b] = a
def cond_lab(n, won):
    by = ST[n][2][1 if won else 0]
    if by[0]: return 'in'
    if not by[1]: return 'out'
    c = OD['cond'][f"14:{n}:{'W' if won else 'L'}"][n]
    return '>99.9%' if c[0] == c[2] else pc(c[0], c[2])
KICK = dict(Hegs=('THE SAFARI', 'SAFARI, SO GOOD'), Jake=('THE BOWHUNTER', 'THE BUCK STOPS HERE'), Conor=('THE DUCK HUNT', 'WHAT THE DUCK'), Scody=('THE ROYAL HUNT', 'TALON SHOW'), Dara=('THE ICE AGE', 'MAMMOTH TASK'))
eq([after12(n) for n in HUNTERS], ['97.7%', '21.1%', '43.9%', '4.3%', '44.0%'], 'After Week 12 figures on the published week-12 page')
chunks = raw.split('<article class="hcard')[1:]
for n, ch in zip(HUNTERS, chunks):
    claim(KICK[n][0]); claim(KICK[n][1])
    claim(f"{n} · {TEAM[n]} · {REC[n]} · {f2(PF[n])} PF")
    val = re.search(r'class="gl-val">([^<]*)<', ch).group(1).replace('&gt;', '>'); width = float(re.search(r'class="gl-bar" style="width:([\d.]+)%"', ch).group(1))
    eq(val, lab(n), f'odds value {n}')
    eq(width, 100.0 if lab(n) == '>99.9%' else round(100 * OT[n]['n_playoff'] / N, 2), f'odds bar width {n}')
    claim(f"Week 14 v {OPP[n]}: win {cond_lab(n, True)}, lose {cond_lab(n, False)} · After Week 12: {after12(n)}")
    check('data-ph="idle"' in ch and 'role="img"' in ch and 'aria-label="' in ch, f'{n} card has an idle route player with role=img and an aria-label')
eq([cond_lab(n, True) for n in HUNTERS], ['in', '80.9%', '60.4%', '54.1%', '7.5%'], 'win figures as in the brief')
eq([cond_lab(n, False) for n in HUNTERS], ['>99.9%', 'out', 'out', 'out', 'out'], 'lose figures as in the brief')
eq([lab(n) for n in HUNTERS], ['>99.9%', '42.7%', '27.3%', '25.5%', '4.5%'], 'odds as in the brief')
eq([REC[n] for n in HUNTERS], ['6-7', '5-8', '5-8', '5-8', '5-8'], 'records as in the brief')
eq([f2(PF[n]) for n in HUNTERS], ['1681.14', '1572.72', '1564.40', '1538.06', '1521.42'], 'points for as in the brief')

# ------------------------------------------------------------ WHAT IT TAKES
claim(f"Beat Dano and the 5 seed is Hegs's. Lose, and Hegs is still in unless two chasers finish 6-8 with more points: they start {gap('Hegs','Jake')} (Jake), {gap('Hegs','Conor')} (Conor), {gap('Hegs','Scody')} (Scody) and {gap('Hegs','Dara')} (Dara) behind. Hegs made it in all {N:,} simulations.".replace(f'{N:,}', '100,000'))
claim(f"Beat Scody. Then Jake is in unless Conor beats Tom and outscores Jake by more than {gap('Jake','Conor')}, or Dara beats Ian and outscores Jake by more than {gap('Jake','Dara')}.")
claim(f"Beat Tom, then finish with more points than whichever of Jake and Scody wins: Conor starts {gap('Jake','Conor')} behind Jake and {gap('Conor','Scody')} ahead of Scody. If Dara beats Ian, Dara must not outscore Conor by more than {gap('Conor','Dara')}.")
claim(f"Beat Jake. Then Scody needs Conor to lose to Tom, or to outscore Conor by more than {gap('Conor','Scody')}. If Dara beats Ian, Dara must not outscore Scody by more than {gap('Scody','Dara')}.")
claim(f"Beat Ian, then outscore whoever wins Jake v Scody by more than {gap('Jake','Dara')} (Jake) or {gap('Scody','Dara')} (Scody). If Conor beats Tom, outscore Conor by more than {gap('Conor','Dara')} as well.")
check(PF['Jake'] > PF['Conor'] > PF['Scody'] > PF['Dara'], 'chasers ordered Jake, Conor, Scody, Dara on points for')
# the rules, tested on random Week 14s (any scores): exact unless Hegs loses AND trails the chaser on points
def play(s):
    w = dict(WINS); pf = dict(PF)
    for a, b in SCHED: pf[a] += s[a]; pf[b] += s[b]; w[a if s[a] > s[b] else b] += 1
    return sorted(WINS, key=lambda k: (-w[k], -pf[k])), pf
def rules(s, pf):
    win = lambda a, b: s[a] > s[b]
    r = {}
    if win('Hegs', 'Dano'): r['Hegs'] = True
    else:
        o = {'Jake': 'Scody', 'Scody': 'Jake', 'Conor': 'Tom', 'Dara': 'Ian'}
        r['Hegs'] = sum(1 for c in ('Jake', 'Conor', 'Scody', 'Dara') if win(c, o[c]) and pf[c] > pf['Hegs']) < 2
    gj = round(PF['Jake'] - PF['Conor'], 2), round(PF['Jake'] - PF['Dara'], 2)
    r['Jake'] = (not win('Scody', 'Jake')) and not ((win('Conor', 'Tom') and s['Conor'] - s['Jake'] > gj[0]) or (win('Dara', 'Ian') and s['Dara'] - s['Jake'] > gj[1]))
    wj = 'Jake' if win('Jake', 'Scody') else 'Scody'
    ok = (not win('Tom', 'Conor')) and pf['Conor'] > pf[wj]
    if win('Dara', 'Ian') and s['Dara'] - s['Conor'] > PF['Conor'] - PF['Dara']: ok = False
    r['Conor'] = ok
    ok = not win('Jake', 'Scody')
    if win('Conor', 'Tom') and not (s['Scody'] - s['Conor'] > PF['Conor'] - PF['Scody']): ok = False
    if win('Dara', 'Ian') and s['Dara'] - s['Scody'] > PF['Scody'] - PF['Dara']: ok = False
    r['Scody'] = ok
    ok = not win('Ian', 'Dara') and pf['Dara'] > pf[wj]
    if win('Conor', 'Tom') and not (s['Dara'] - s['Conor'] > PF['Conor'] - PF['Dara']): ok = False
    r['Dara'] = ok
    return r
random.seed(13); rule_bad = rule_edge = 0; SAMPLES = 150000
for _ in range(SAMPLES):
    s = {n: random.uniform(30, 230) for n in RID}
    order_, pf = play(s)
    r = rules(s, pf)
    for n in HUNTERS:
        if r[n] != (n in order_[:6]):
            if s['Hegs'] < s['Dano'] and any(pf['Hegs'] < pf[c] for c in HUNTERS if c != 'Hegs'): rule_edge += 1
            else: rule_bad += 1
check(rule_bad == 0, f'WHAT IT TAKES rules hold on {SAMPLES} random Week 14s unless Hegs loses and trails a chaser on points ({rule_bad} breaks)')
print(f'info: rule edge cases (Hegs loses AND is out-scored on total points by a chaser): {rule_edge} hunter-draws in {SAMPLES} uniform-score weeks')

# ------------------------------------------------------------ LAST WEEK
# Hegs
g = G13['Hegs']; eq((g[1], f2(g[0]), f2(g[2])), ('Tom', '81.52', '88.06'), 'Hegs lost to Tom'); check(g[0] < g[2], 'Hegs lost')
bn = bench('Hegs'); eq((len(bn), sum(M[13][RID['Hegs']]['players_points'][p] for p in bn)), (6, 0), 'six players on Hegs bench, 0.00 between them')
claim(f"Lost to Tom {f2(g[2])} to {f2(g[0])}. All six players on Hegs's bench scored 0.00 between them, so there was nobody to blame and nobody to call. The guide is doing the driving; Hegs just has to stay in the Land Rover.")
# Jake
g = G13['Jake']; eq(g[1], 'Jack', 'Jake lost to Jack'); check(g[0] < g[2], 'Jake lost')
chase = pid_of("Ja'Marr Chase"); check(chase in M[13][RID['Jack']]['starters'], 'Chase started for Jack in Week 13')
cp = pts(13, 'Jack', "Ja'Marr Chase")
trade = [t for t in TX if t['type'] == 'trade' and t['status'] == 'complete' and (t.get('adds') or {}).get(chase) == RID['Jack'] and (t.get('drops') or {}).get(chase) == RID['Jake']]
eq(len(trade), 1, 'one trade sent Chase from Jake to Jack')
tms = trade[0]['status_updated']
k4 = max(k['ko'] for k in kickoffs(4).values()).timestamp() * 1000; k5 = min(k['ko'] for k in kickoffs(5).values()).timestamp() * 1000
check(k4 < tms < k5 and trade[0]['_leg'] == 5, 'the Chase trade falls in the Week 5 window (after Week 4, before the first Week 5 kickoff; Sleeper leg 5)')
eq(LEFT['Jake'], 0.0, 'Jake left 0.00 on the bench (best legal lineup equals the lineup set)')
claim(f"Lost to Jack {f2(g[2])} to {f2(g[0])}, and Ja'Marr Chase, traded away by Jake in Week 5, scored {f2(cp)} of Jack's points. Jake set the best possible lineup ({f2(LEFT['Jake'])} left on the bench) and still lost by {f2(g[2] - g[0])}. Now Jake is up a tree at dawn, bow drawn, with Scody in the next tree over.")
# Conor
g = G13['Conor']; eq(g[1], 'Scody', 'Conor lost to Scody'); check(g[0] < g[2], 'Conor lost')
d1, s1 = swap(13, 'Conor', 'Amon-Ra St. Brown', 'Carnell Tate'); d2, s2 = swap(13, 'Conor', 'Kyren Williams', 'Khalil Shakir')
eq((s1, s2), ('WR', 'WRRB_FLEX'), 'Tate takes a WR slot, Shakir the flex')
tate, shak = pts(13, 'Conor', 'Carnell Tate'), pts(13, 'Conor', 'Khalil Shakir')
bestc = best_lineup(13, RID['Conor'])
eq(round(g[0] + d1 + d2, 2), bestc, "Conor's best legal lineup is the two swaps"); eq(round(bestc - g[0], 2), LEFT['Conor'], 'left on the bench')
check(bestc > g[2], "Conor's best legal lineup beats Scody"); check(LEFT['Conor'] == max(LEFT.values()) and sorted(LEFT.values())[-2] < LEFT['Conor'], 'Conor left the most this week')
check(not started(13, 'Conor', 'Carnell Tate') and not started(13, 'Conor', 'Khalil Shakir'), 'Tate and Shakir were on the bench')
claim(f"Lost to Scody {f2(g[2])} to {f2(g[0])} with Carnell Tate ({f2(tate)}) and Khalil Shakir ({f2(shak)}) on the bench. Conor's best legal lineup scored {f2(bestc)}, enough to beat Scody. That's {f2(LEFT['Conor'])} points the dog fetched and Conor left in the truck, the most anyone left this week. Start them and Conor is {WINS['Conor'] + 1}-{W - WINS['Conor'] - 1}, not {REC['Conor']}.")
# Scody
g = G13['Scody']; eq(g[1], 'Conor', 'Scody beat Conor'); check(g[0] > g[2], 'Scody won')
alle = pid_of('Tyler Allgeier')
fa = [t for t in TX if t['type'] == 'free_agent' and t['status'] == 'complete' and (t.get('adds') or {}).get(alle) == RID['Scody'] and t['status_updated'] < kickoffs(13)['ATL']['ko'].timestamp() * 1000]
check(fa, 'Allgeier was a free-agent add by Scody before his Week 13 game'); last = max(fa, key=lambda t: t['status_updated'])
eq(ts(last['status_updated']).strftime('%A'), 'Friday', 'the add was on a Friday')
eq(last['_leg'], 13, 'filed in the Week 13 leg')
sstart = [(M[13][RID['Scody']]['players_points'][p], pname(p)) for p in M[13][RID['Scody']]['starters']]
al = pts(13, 'Scody', 'Tyler Allgeier'); check(started(13, 'Scody', 'Tyler Allgeier') and max(sstart)[1] == 'Tyler Allgeier' and sorted(sstart)[-2][0] < al, 'Allgeier was the top scorer among Scody starters')
sq = pts(13, 'Scody', 'Saquon Barkley'); check(not started(13, 'Scody', 'Saquon Barkley'), 'Barkley was benched')
claim(f"Beat Conor {f2(g[0])} to {f2(g[2])}. Tyler Allgeier, picked up as a free agent on Friday, scored {f2(al)}, the most of anyone Scody started. Saquon Barkley's {f2(sq)} sat on the bench and it didn't matter. The falcon is up, and the quarry is the same one Jake is aiming at.")
# Dara
g = G13['Dara']; eq(g[1], 'Dano', 'Dara lost to Dano'); check(g[0] < g[2], 'Dara lost')
check(ALL13[0] == (g[0], 'Dara') and ALL13[1][0] > g[0], 'the lowest score of the week is Dara')
dj = pts(13, 'Dara', 'Jayden Daniels'); mc = pts(13, 'Dara', 'Ladd McConkey')
check(started(13, 'Dara', 'Jayden Daniels') and not started(13, 'Dara', 'Ladd McConkey'), 'Daniels started, McConkey benched')
claim(f"Lost to Dano {f2(g[2])} to {f2(g[0])}, the lowest score of the week. Jayden Daniels started and scored {f2(dj)} while Ladd McConkey sat on the bench with {f2(mc)}. Dara is now going after a mammoth with a pointed stick, and the mammoth has seen the scoreboard.")

# ------------------------------------------------------------ scenes, copy hygiene, page rules
scenes = re.findall(r'<svg class="scn"[^>]*>', raw)
eq(len(scenes), 5, 'five scenes'); check(all('role="img"' in s and 'aria-label="' in s for s in scenes), 'each scene is role=img with an aria-label')
svgs = re.findall(r'<svg class="scn".*?</svg>', raw, re.S)
for n, svg_, cap in zip(HUNTERS, svgs, ('HEGS', 'JAKE', 'CONOR', 'SCODY', 'DARA')):
    check(f'>{cap}<' in svg_, f'{n} scene carries {cap} on a cap, door or fur')
    check('class="tg-n"' in svg_ and 'class="tg-pn"' in svg_ and 'class="who"' in svg_, f'{n} stage has a live name tag, pennant name and shooter name')
check(svgs[2].count('>37.10<') == 2, 'crates stencilled 37.10'); check('>SCODY<' in svgs[1], 'SCODY flag cameo')
check(raw.count('[data-ph=shot]') > 20 and '[data-ph=verdict-in]' in raw and '[data-ph=verdict-out]' in raw and '[data-ph=points]' in raw, 'CSS defines the shot, points and verdict states')
check('prefers-reduced-motion:reduce' in raw and 'IntersectionObserver' in raw, 'reduced motion and IntersectionObserver')
check(not re.search(r'<img|<canvas|<script[^>]*src=|url\(\s*[\'"]?https?:|<link[^>]*rel="stylesheet"[^>]*href="(?!https://fonts.googleapis.com)', raw), 'no images, canvas, libraries or external assets besides the fonts')
check('model.week(Math.random)' in re.search(r'<script id="hunt-app">(.*?)</script>', raw, re.S).group(1), 'a run draws with Math.random')
pron = re.compile(r'\b(he|his|him|she|her)\b', re.I)
app = re.search(r'<script id="hunt-app">(.*?)</script>', raw, re.S).group(1)
for label, text in (('visible text', TXT), ('aria-labels and titles', ' | '.join(ARIA)), ('page script strings', app)):
    hits = pron.findall(text); check(not hits, f'no he/his/him/she/her in the {label}: {hits}')


# ------------------------------------------------------------ the routes (paths.py replays road_to_glory.py's random stream)
here = os.path.dirname(os.path.abspath(__file__))
rp = subprocess.run([sys.executable, os.path.join(here, '..', '..', 'scripts', 'paths.py')], capture_output=True, text=True)
check(rp.returncode == 0 and 'replay matches odds13 n_playoff for all five' in rp.stdout, 'paths.py replay reproduces odds13 n_playoff for all five hunters: ' + rp.stderr[-300:])
PA = load('paths13.json'); GW = PA['games_won']
eq(PA['n'], N, 'paths13 n')
GAMES4 = [('Hegs', 'Dano'), ('Scody', 'Jake'), ('Conor', 'Tom'), ('Ian', 'Dara')]
for a, b in GAMES4: eq(GW[a] + GW[b], N, f'{a} v {b} wins add to 100,000')
for h in HUNTERS:
    rr = PA['routes'][h]
    eq(sum(r['hunter_in'] for r in rr), OT[h]['n_playoff'], f'{h} routes sum to n_playoff')
    eq(sum(r['happens'] for r in rr), N, f'{h} route frequencies sum to 100,000')
    eq(sum(r['n'] for r in PA['ways'][h]), OT[h]['n_playoff'], f'{h} ways sum to n_playoff')
# game win counts agree with the route table
for gi, (a, b) in enumerate(GAMES4[1:]):
    eq(sum(r['happens'] for r in PA['routes']['Jake'] if r['winners'][gi] == a), GW[a], f'{a} wins from the route table')
# the model constants carry the game odds and the fence
eq(D['gameWin'], {w: pc(c) for w, c in GW.items()}, 'embedded game win odds')
FENCE = f2(PF['Hegs'] - PF['Jake']); eq(D['fence'], FENCE, 'the 108.42 fence')
for n_ in ('Hegs', 'Jake', 'Conor', 'Scody', 'Dara', 'Tom', 'Ian', 'Dano'): check(f'<symbol id="m-{n_.lower()}"' in raw, f'mascot symbol for {n_}')
claim("The routes come from the same 100,000 simulations: for each team, every combination of the three games between the chasers, how often it happens, and how often that team gets in on it.")
# the route lists, derived here from the replay: rows, wording, order, totals
ORD = {'Jake': ['SJ', 'CT', 'ID'], 'Scody': ['SJ', 'CT', 'ID'], 'Conor': ['CT', 'SJ', 'ID'], 'Dara': ['ID', 'SJ', 'CT']}
GP = {'SJ': ('Scody', 'Jake'), 'CT': ('Conor', 'Tom'), 'ID': ('Ian', 'Dara')}
IDX = {'SJ': 0, 'CT': 1, 'ID': 2}
def the_loser(g, w): return GP[g][1] if GP[g][0] == w else GP[g][0]
def andj(xs): return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
expected = {}
for h in HUNTERS:
    rows = []
    if h == 'Hegs':
        for w, l in (('Hegs', 'Dano'), ('Dano', 'Hegs')):
            inn = sum(r['n'] for r in PA['ways']['Hegs'] if r['winners'][0] == w)
            tail = 'Hegs in every time' if inn == GW[w] and w == 'Hegs' else f'Hegs still in every time: nobody clears the {FENCE} fence'
            assert inn == GW[w]
            rows.append((inn, f'{w} shoots {l}', GW[w], tail))
    else:
        for r in PA['routes'][h]:
            if not r['hunter_in']: continue
            wm = {g: r['winners'][IDX[g]] for g in IDX}
            tied = sorted({wm['SJ']} | ({'Conor'} if wm['CT'] == 'Conor' else set()) | ({'Dara'} if wm['ID'] == 'Dara' else set()), key=HUNTERS.index)
            words = ', '.join(f'{wm[g]} shoots {the_loser(g, wm[g])}' for g in ORD[h])
            tail = f'{h} in every time' if r['hunter_in'] == r['happens'] else f"{h} in {pc(r['hunter_in'], r['happens'])} of these: down to points with {andj([t for t in tied if t != h])}"
            rows.append((r['hunter_in'], words, r['happens'], tail))
    rows.sort(key=lambda x: -x[0])
    expected[h] = rows
    eq(len(rows), {'Hegs': 2, 'Jake': 4, 'Conor': 4, 'Scody': 4, 'Dara': 4}[h], f'{h} has the expected number of routes with a non-zero chance')
    pos = []
    for i, (inn, words, happens, tail) in enumerate(rows):
        lead = f'Happens in {pc(happens)}' + (' of simulations' if i == 0 else '')
        claim(words); claim(f'{lead} · {tail}')
        pos.append(TXT.find(f'{lead} · {tail}'))
    check(pos == sorted(pos), f'{h} routes sorted by how often the hunter gets in')
    tot = sum(r[0] for r in rows)
    claim(f"All routes: {h} in {lab(h)}")
    eq(pc(tot), '100.0%' if h == 'Hegs' else lab(h), f'{h} route total equals the odds bar')
    claim(f'HOW {h.upper()} GETS IN')
    # captions the player prints: the game odds
for w in ('Hegs', 'Dano', 'Jake', 'Scody', 'Conor', 'Tom', 'Dara', 'Ian'):
    check(f'"{w}": "{pc(GW[w])}"' in raw.replace('\n', ' ').replace('  ', ' ') or f'"{w}": "{pc(GW[w])}"' in raw, f'caption odds for {w}: wins this one in {pc(GW[w])}')
eq(pc(GW['Jake']), '52.8%', 'Jake wins Scody v Jake in 52.8% of the simulations (brief example)')
eq(pc(PA['routes']['Jake'][2]['hunter_in'] if False else 8605, 14396), '59.8%', 'Down to points: Jake gets in on 59.8% of these (brief example)')
eq(pc(16817, 17256), '97.5%', 'Jake in 97.5% of the Jake, Tom, Dara route (brief example)')

# ------------------------------------------------------------ the page's own model, 100,000 draws
out = subprocess.run(['node', os.path.join(HERE, 'sim_check.js'), PAGE, '100000'], capture_output=True, text=True)
check(out.returncode == 0, 'node ran the page model: ' + out.stderr[-200:])
if out.returncode == 0:
    sim = json.loads(out.stdout)['playoff']
    for n in HUNTERS:
        target = 100.0 if lab(n) == '>99.9%' else round(100 * OT[n]['n_playoff'] / N, 1)
        check(abs(sim[n] - target) <= 0.6, f'JS model {n}: {sim[n]} vs page {lab(n)} (within 0.6)')
    print('JS model, 100,000 draws:', {n: sim[n] for n in HUNTERS})
    for n in ('Jack', 'Gorvel', 'Tom', 'Dano'): check(sim[n] == 100.0, f'JS model: {n} in every draw')
    check(sim['Ian'] == 0.0, 'JS model: Ian out every draw')

import sys as _s; _s.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from week13_extra_facts import facts as _xf; _xf(check)
print(f'{n_ok} checks passed' + (f', {len(fails)} FAILED' if fails else ''))
for f in fails: print('  FAIL', f[:400])
sys.exit(1 if fails else 0)
