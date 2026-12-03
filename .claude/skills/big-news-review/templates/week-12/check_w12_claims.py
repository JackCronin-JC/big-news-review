"""Check every claim on week-12/index.html against the raw Sleeper and ESPN data.

Usage: python3 check_w12_claims.py <site_dir>

Each claim is a phrase that must appear verbatim in the page's visible text, with every number in it
computed here from data/ (never copied from the page). Lineup claims ("started A over B, wrong by d")
are re-derived and checked for slot eligibility (flex is WR/RB only) and startability (rostered before
both kickoffs). Also: no gendered pronouns, no Nobody's-team feature, one chip per week on every page.
"""
import html, re, sys
from datetime import timedelta
from common import *

SITE = sys.argv[1]
raw = open(os.path.join(SITE, 'week-12', 'index.html'), encoding='utf-8').read()
body = raw.split('<body id="top">')[1]
TXT = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', body, flags=re.S))))
W = WEEK
RID = {v: k for k, v in NICK.items()}
M = {w: {t['roster_id']: t for t in matchups(w)} for w in range(1, W + 1)}
F = {w: load(f'facts{w}.json') for w in (10, 11, 12)}
SEASON = load('season12.json')
OD = load('odds12.json'); OT = {v['nick']: v for v in OD['teams'].values()}; N = OD['meta']['n']
EX = load('exact12.json')
f2 = lambda x: f"{x:.2f}"
fails, n_ok = [], 0

def claim(phrase):
    global n_ok
    if phrase in TXT: n_ok += 1
    else: fails.append(phrase)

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
    r = RID[who]; wins = sum(1 for w in weeks if M[w][r]['points'] > opp(w, r)['points'])
    return f'{wins}-{len(list(weeks)) - wins}'
def game(w, team):
    k = kickoffs(w)[team]
    return k['pts'], k['opp'], k['opp_pts']
def pc(n, d=N):
    return f'{100 * n / d:.1f}%'
SPELL = {1: 'one', 2: 'two', 3: 'three', 4: 'four', 5: 'five', 6: 'six', 7: 'seven', 8: 'eight', 9: 'nine'}

# ---------------- lineup legality: "started A over B" ----------------
SLOTS = LEAGUE['roster_positions'][:9]
ELIG = {'QB': {'QB'}, 'RB': {'RB'}, 'WR': {'WR'}, 'TE': {'TE'}, 'WRRB_FLEX': {'WR', 'RB'}, 'K': {'K'}, 'DEF': {'DEF'}}
TX = txs()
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
    """A started in some slot, B on the bench; B could legally have taken A's slot. Returns B - A."""
    rid = RID[who]; t = M[w][rid]
    pa, pb = pid_of(a_started), pid_of(b_benched)
    assert pa in t['starters'] and pb in t['players'] and pb not in t['starters'], (w, who, a_started, b_benched)
    i = t['starters'].index(pa)
    assert ppos(pb) in ELIG[SLOTS[i]], ('illegal slot', w, who, b_benched, SLOTS[i])
    assert startable(w, rid, pb, i), ('not startable', w, who, b_benched)
    return round(t['players_points'][pb] - t['players_points'][pa], 2)

# ---------------- hero and tiles ----------------
gibbs = pts(12, 'Tom', 'Jahmyr Gibbs')
allstarts = sorted(((t['players_points'][p], pname(p), NICK[r], w) for w in range(1, W + 1) for r, t in M[w].items() for p in t['starters']), reverse=True)
assert allstarts[0][:3] == (gibbs, 'Jahmyr Gibbs', 'Tom') and allstarts[0][0] > allstarts[1][0]
assert all(pid_of('Jahmyr Gibbs') in M[w][RID['Tom']]['players'] for w in range(1, W + 1))
st = stat(12, 'Jahmyr Gibbs')
claim(f"Jahmyr Gibbs ran for {int(st['rush_yd'])} yards and {SPELL[int(st['rush_td'])]} touchdowns: {f2(gibbs)}, the biggest score by any starter in this league all season. For Tom.")
claim("Gibbs has been on Tom's roster every week of the season")
gorvel_streak = 0
for w in range(W, 0, -1):
    if margin(w, 'Gorvel') > 0: gorvel_streak += 1
    else: break
assert gorvel_streak == 8 and EX['bye']['Gorvel']['clinched'] and EX['playoff']['Jack']['clinched'] and EX['playoff']['Ian']['eliminated']
claim("has won eight games in a row, and has clinched a bye. Jack is in. Ian is out.")
claim(f"Jake has won three in a row and gone from 1.8% to {pc(OT['Jake']['n_playoff'])}.")
left = {w: SEASON[str(w)]['left_total'] for w in range(1, W + 1)}
assert left[12] == max(left.values()) and left[11] == min(left.values())
claim(f"benches held {f2(left[12])} points, the most of the season")
claim(f"{f2(gibbs)} GIBBS, FOR TOM the top score by any starter this season")
claim(f"{rec('Gorvel', range(5, 13))} GORVEL SINCE THE FIRST TRADE lost all three trades on points, clinched a bye anyway")
claim(f"{f2(left[12])} THE LEFTOVERS left on benches, the most of the season")
claim(f"{pc(OT['Jake']['n_playoff'])} JAKE'S PLAYOFF CHANCE up from 1.8% after Week 9")
w9 = open(os.path.join(SITE, 'week-9', 'index.html'), encoding='utf-8').read()
assert 'Jake X Gon’ Gibbs It To Ya 2-7 1.8%' in re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', w9)))

# ---------------- team sheet ----------------
started12 = [(t['players_points'][p], pname(p), ppos(p), NICK[r]) for r, t in M[12].items() for p in t['starters']]
def best(pos): return max(x for x in started12 if x[2] == pos)
cw = stat(12, 'Caleb Williams'); assert best('QB')[1:] == ('Caleb Williams', 'QB', 'Jake')
pf_, o_, op_ = game(12, 'CHI'); assert (pf_, o_, op_) == (39, 'DET', 35)
claim(f"{int(cw['pass_cmp'])} of {int(cw['pass_att'])} for {int(cw['pass_yd'])} yards and {SPELL[int(cw['pass_td'])]} touchdowns, plus a two-point conversion on foot, in Chicago's 39-35 win in Detroit on Thanksgiving: {f2(best('QB')[0])}, the best quarterback score anyone started.")
claim(f"Jake beat Conor by {f2(margin(12, 'Jake'))}, a third win in a row")
assert best('RB')[1:] == ('Jahmyr Gibbs', 'RB', 'Tom')
claim(f"{int(st['rush_att'])} carries for {int(st['rush_yd'])} yards and three touchdowns, plus {SPELL[int(st['rec'])]} catches for {int(st['rec_yd'])} yards, in Detroit's 39-35 defeat to Chicago: {f2(gibbs)}, the highest score by any starter in this league this season, beating Christian McCaffrey's {f2(allstarts[1][0])} for Dara in Week 10.")
assert allstarts[1][1:] == ('Christian McCaffrey', 'Dara', 10)
claim(f"Tom beat Dara by {f2(margin(12, 'Tom'))}, and Gibbs covered that alone with {f2(gibbs - margin(12, 'Tom'))} to spare.")
assert sum(1 for x in allstarts[:5] if x[2] == 'Tom') == 3
claim("Tom now has three of the five biggest starts of the season.")
ds = stat(12, 'DeVonta Smith'); assert best('WR')[1:] == ('DeVonta Smith', 'WR', 'Dano')
lamb = pts(12, 'Dano', 'CeeDee Lamb'); assert started(12, 'Dano', 'CeeDee Lamb') and pteam(pid_of('CeeDee Lamb')) == 'DAL'
assert game(12, 'PHI') == (39, 'DAL', 38)
claim(f"{int(ds['rec'])} catches from {int(ds['rec_tgt'])} targets, {int(ds['rec_yd'])} yards and two touchdowns in Philadelphia's 39-38 win in Dallas: {f2(best('WR')[0])}, the best receiver score of the week.")
claim(f"CeeDee Lamb, on the other side of the same game: {f2(lamb)}. That's {f2(best('WR')[0] + lamb)} from one Thanksgiving dinner, and Dano still lost, to Gorvel, by {f2(-margin(12, 'Dano'))}.")
assert 'Smith' in w9 and 'DeVonta Smith (out)' in re.sub(r'<[^>]+>', '', w9) and PLAYERS[pid_of('DeVonta Smith')]['injury_body_part'] == 'Back'
mb = stat(12, 'Trey McBride'); assert best('TE')[1:] == ('Trey McBride', 'TE', 'Scody')
mayer = pts(12, 'Hegs', 'Michael Mayer'); assert started(12, 'Hegs', 'Michael Mayer')
assert game(12, 'ARI') == (17, 'WAS', 27)
claim(f"Six catches from nine targets, {int(mb['rec_yd'])} yards and a touchdown in Arizona's 27-17 defeat to Washington: {f2(best('TE')[0])}, the best tight end score anyone started, {f2(best('TE')[0] - mayer)} ahead of Michael Mayer's {f2(mayer)} for Hegs")
claim(f"Scody lost to Hegs by {f2(margin(12, 'Hegs'))} anyway.")
fb = stat(12, "Ka'imi Fairbairn"); assert best('K')[1:] == ("Ka'imi Fairbairn", 'K', 'Ian')
assert (fb['fgm'], fb['fga'], fb['fgm_lng'], fb['xpm']) == (4, 5, 57, 2) and game(12, 'HOU') == (26, 'BAL', 23)
claim(f"Four field goals from five, the longest from 57, and two extra points in Houston's 26-23 win over Baltimore: {f2(best('K')[0])}, the best kicker score anyone started.")
k9 = {t['roster_id']: (t['players_points'][t['starters'][7]], pname(t['starters'][7])) for t in matchups(9)}
assert k9[RID['Ian']] == (best('K')[0], "Ka'imi Fairbairn") and max(v[0] for v in k9.values()) == best('K')[0]
claim(f"In Week 9 the best kicker score was also Fairbairn's, also for Ian, also {f2(best('K')[0])}. Ian lost this one, to Jack, by {f2(-margin(12, 'Ian'))}.")
was = stat(12, 'Washington Commanders'); assert best('DEF')[1:] == ('Washington Commanders', 'DEF', 'Conor')
assert (was['int'], was['fum_rec'], was['def_td']) == (4, 1, 1)
claim(f"Four interceptions, a fumble recovery and a touchdown in Washington's 27-17 win in Arizona: {f2(best('DEF')[0])}, the best defence score anyone started.")
def moved(who, kind, name, leg_week):
    out = []
    for t in TX:
        if t['status'] != 'complete' or t['type'] == 'trade': continue
        d = t.get('adds' if kind == 'add' else 'drops') or {}
        for p, r in d.items():
            if r == RID[who] and pname(p) == name: out.append(ts(t['status_updated']))
    return out
wed = lambda dt: dt.strftime('%a')
assert [wed(x) for x in moved('Conor', 'add', 'Washington Commanders', 12)] == ['Wed'] and [wed(x) for x in moved('Conor', 'drop', 'Buffalo Bills', 12)] == ['Wed']
bills = score(stat(12, 'Buffalo Bills')); pit = score(stat(12, 'Pittsburgh Steelers'))
st12 = load('stats12.json')
assert pit == max(score(v) for k, v in st12.items() if ppos(k) == 'DEF' and k in PLAYERS)
assert all(pid_of('Pittsburgh Steelers') not in t['players'] for t in M[12].values())
dara_pit = moved('Dara', 'drop', 'Pittsburgh Steelers', 12); assert [wed(x) for x in dara_pit[-1:]] == ['Wed']
pk = kickoffs(12)['PIT']; assert (pk['ko'] - dara_pit[-1]).days == 2 and (pk['pts'], pk['opp'], pk['opp_pts']) == (27, 'DEN', 5) and stat(12, 'Pittsburgh Steelers')['def_td'] == 2
nix = pts(12, 'Ian', 'Bo Nix'); assert started(12, 'Ian', 'Bo Nix')
claim(f"Conor claimed Washington on Wednesday and released Buffalo's ({f2(bills)}). On the same Wednesday Dara released Pittsburgh's defence, which two days later scored two touchdowns and {f2(pit)} in a 27-5 win over Denver, on nobody's roster in this league. Denver's quarterback was Bo Nix, started by Ian: {f2(nix)}. Conor still had the lowest score of the week.")
assert min(t['points'] for t in M[12].values()) == M[12][RID['Conor']]['points']

# ---------------- stories ----------------
claim(f"a {f2(margin(10, 'Jake'))} win over Dara in Week 10, a {f2(margin(11, 'Jake'))} win over Hegs in Week 11 and a {f2(margin(12, 'Jake'))} win over Conor this week.")
assert [opp(w, RID['Jake'])['roster_id'] for w in (10, 11, 12)] == [RID['Dara'], RID['Hegs'], RID['Conor']]
jres = ''.join('W' if margin(w, 'Jake') > 0 else 'L' for w in range(1, 13)); assert 'WWW' not in jres[:-3] and jres.endswith('WWW')
claim(f"So is Jake: {rec('Jake', range(1, 13))}, three wins in a row for the first time this season, and {pc(OT['Jake']['n_playoff'])}.")
JJA = ["Ja'Marr Chase", 'Sam LaPorta', "D'Andre Swift"]; JJB = ['James Cook III', 'Zay Flowers']
ja12 = round(sum(pts(12, 'Jack', n) for n in JJA), 2); jb12 = round(sum(pts(12, 'Jake', n) for n in JJB), 2)
claim(f"This week they scored {f2(ja12)} and {f2(jb12)}.")
assert [opp(w, RID['Jack'])['roster_id'] == RID['Jake'] for w in range(5, 13)] == [False] * 8 and opp(4, RID['Jack'])['roster_id'] == RID['Jake']
assert OD['meta']['schedule']['13'].count(['Jack', 'Jake']) + OD['meta']['schedule']['13'].count(['Jake', 'Jack']) == 1
claim(f"Road to Glory has Jake at {OT['Jake']['if_win']:.1f}% with a win and {OT['Jake']['if_loss']:.1f}% with a defeat, and out with two.")
assert EX['playoff']['Jake']['by_own_wins']['0']['possible'] is False
allen = pts(12, 'Jack', 'Josh Allen'); assert started(12, 'Jack', 'Josh Allen') and started(12, 'Jake', 'Kansas City Chiefs')
assert game(12, 'BUF')[1] == 'KC' and kickoffs(12)['BUF']['ko'].strftime('%a %H') in ('Fri 01',)
claim(f"On Thanksgiving night Jake's Kansas City defence held Jack's quarterback, Josh Allen, to {f2(allen)}.")
claim(f"1.8% JAKE, AFTER WEEK 9 {pc(OT['Jake']['n_playoff'])} JAKE, NOW {OT['Jake']['if_win']:.1f}% IF JAKE BEATS JACK {f2(allen)} JOSH ALLEN")
gb = F[12]['bench'][str(RID['Gorvel'])]
assert M[12][RID['Gorvel']]['points'] == max(t['points'] for t in M[12].values())
sv = stat(12, 'Rhamondre Stevenson'); assert (sv['rush_td'], sv.get('rec_td')) == (3, 1)
claim(f"Rhamondre Stevenson scored four touchdowns, three running and one catching: {f2(pts(12, 'Gorvel', 'Rhamondre Stevenson'))}. Bucky Irving {f2(pts(12, 'Gorvel', 'Bucky Irving'))}, the Vikings' defence {f2(pts(12, 'Gorvel', 'Minnesota Vikings'))}. Gorvel still left {f2(gb['left'])} on the bench, with Konata Mumpfield ({f2(pts(12, 'Gorvel', 'Konata Mumpfield'))}) and Deebo Samuel ({f2(pts(12, 'Gorvel', 'Deebo Samuel Sr.'))}) on it while Mike Evans ({f2(pts(12, 'Gorvel', 'Mike Evans'))}) and Josh Downs ({f2(pts(12, 'Gorvel', 'Josh Downs'))}) started.")
assert sorted(x[0] for x in gb['ins']) == ['Deebo Samuel Sr.', 'Konata Mumpfield'] and sorted(x[0] for x in gb['outs']) == ['Josh Downs', 'Mike Evans']
puka = pid_of('Puka Nacua'); assert PLAYERS[puka]['injury_status'] == 'IR' and all(puka not in (r['players'] or []) for r in ROSTERS.values())
assert [wed(x) for x in moved('Gorvel', 'drop', 'Puka Nacua', 12)] == ['Wed'] and [wed(x) for x in moved('Gorvel', 'add', 'Konata Mumpfield', 12)] == ['Wed']
assert pteam(pid_of('Konata Mumpfield')) == 'LAR' and not started(12, 'Gorvel', 'Konata Mumpfield')
kw = pid_of('Kenneth Walker III'); assert kw not in st12 and kw in M[12][RID['Gorvel']]['players'] and pts(12, 'Gorvel', 'Kenneth Walker III') == 0
claim(f"Gorvel did all that and won by {f2(margin(12, 'Gorvel'))}.")
claim(f"Gorvel is {rec('Gorvel', range(1, 13))}, has won eight in a row and has clinched a bye.")
claim(f"Kirk Cousins started at quarterback: {f2(pts(12, 'Dano', 'Kirk Cousins'))}.")
pf = {n: F[12]['table'][str(RID[n])]['pf'] for n in NICK.values()}
assert sorted(pf, key=pf.get)[:2] == ['Ian', 'Dano']
claim(f"Dano is 7-5 and fourth, with {f2(pf['Dano'])} points, the second-fewest in the league. Only Ian has fewer, and Ian is 2-10. Hegs, a game behind Dano at 6-6, has scored {f2(pf['Hegs'] - pf['Dano'])} more.")
assert EX['playoff']['Dano']['by_own_wins']['1']['guaranteed']
# Thanksgiving
e12 = load('espn12.json')
tot = {ev['shortName']: sum(int(c['score']) for c in ev['competitions'][0]['competitors']) for ev in e12['events']}
assert tot['PHI @ DAL'] == 77 and tot['CHI @ DET'] == 74 and sorted(tot.values())[-2:] == [74, 77]
claim(f"Two games on Thanksgiving, {77 + 74} points")
TG = {'PHI', 'DAL', 'CHI', 'DET'}
for who, name in (('Jack', 'Javonte Williams'), ('Hegs', 'Dak Prescott'), ('Dara', 'George Pickens'), ('Jack', "D'Andre Swift"), ('Ian', 'Rome Odunze'),
                  ('Conor', 'Amon-Ra St. Brown'), ('Scody', 'Jared Goff')):
    assert started(12, who, name) and pteam(pid_of(name)) in TG, name
    claim(f"{name} {f2(pts(12, who, name))} for {who}")
sb = stat(12, 'Saquon Barkley'); assert (sb['off_snp'], sb['rush_att'], sb['rush_yd']) == (10, 5, 7)
claim(f"Saquon Barkley, ten snaps, five carries, seven yards, {f2(pts(12, 'Scody', 'Saquon Barkley'))}, for Scody.")
mgrs = {NICK[r] for r, t in M[12].items() for p in t['starters'] if pteam(p) in TG}
assert len(mgrs) == 9 and 'Gorvel' not in mgrs
claim("Nine of the ten managers started someone in those two games. The tenth was Gorvel, who had the top score of the week.")
lv = stat(12, 'Colston Loveland'); assert (lv['rec'], lv['rec_yd'], lv['fum_lost']) == (1, 5, 1) and not started(12, 'Dano', 'Colston Loveland')
claim(f"lost a fumble and scored −{f2(-pts(12, 'Dano', 'Colston Loveland'))} on Dano's bench.")
# wooden spoon
cb = F[12]['bench'][str(RID['Conor'])]
tut = pid_of('Bhayshul Tuten'); assert tut not in st12 and started(12, 'Conor', 'Bhayshul Tuten')
assert kickoffs(12)['JAX']['pts'] == 37
claim(f"{f2(M[12][RID['Conor']]['points'])}, the lowest score of Week 12.")
claim(f"Carnell Tate ({f2(pts(12, 'Conor', 'Carnell Tate'))}) and Emeka Egbuka ({f2(pts(12, 'Conor', 'Emeka Egbuka'))})")
assert [wed(x) for x in moved('Tom', 'drop', 'Patrick Mahomes', 10)][-1:] == ['Wed']
claim(f"who scored {f2(pts(10, 'Conor', 'Patrick Mahomes'))} for Conor that week and {f2(pts(12, 'Conor', 'Patrick Mahomes'))} this one.")
claim(f"Mike Gesicki: {f2(pts(10, 'Conor', 'Mike Gesicki'))}, {f2(pts(11, 'Conor', 'Mike Gesicki'))} and {f2(pts(12, 'Conor', 'Mike Gesicki'))} in the last three weeks.")
claim(f"Conor's best possible lineup, {f2(cb['best'])}, still loses to Jake by {f2(M[12][RID['Jake']]['points'] - cb['best'])}.")
claim(f"lose and Conor drops to {OT['Conor']['if_loss']:.1f}%.")
claim(f"{f2(pts(12, 'Conor', 'Carnell Tate') + pts(12, 'Conor', 'Emeka Egbuka'))} TATE AND EGBUKA, BENCHED")
# Dara
assert [wed(x) for x in moved('Dara', 'drop', 'Michael Mayer', 12)][-1:] == ['Wed']
for n in ('Dalton Kincaid', 'Los Angeles Rams', 'New England Patriots'):
    assert [wed(x) for x in moved('Dara', 'add', n, 12)][-1:] == ['Wed'], n
kin = moved('Dara', 'drop', 'Dalton Kincaid', 12)[-1]; ok = moved('Dara', 'add', 'Chig Okonkwo', 12)[-1]
assert kin == ok and kin.strftime('%a %H') == 'Sun 00'
hm = moved('Hegs', 'add', 'Michael Mayer', 12)[-1]; lvk = kickoffs(12)['LV']['ko']
assert round((lvk - hm).total_seconds() / 60) == 91 and hm.strftime('%a') == 'Sun'
ms = stat(12, 'Michael Mayer'); assert (ms['rec'], ms['rec_tgt'], ms['rec_yd'], ms['rec_td']) == (5, 5, 73, 1)
claim(f"Mayer: five catches from five targets, 73 yards and a touchdown, {f2(mayer)}, for Hegs. Okonkwo: {f2(pts(12, 'Dara', 'Chig Okonkwo'))}, for Dara.")
claim(f"sat Tyler Warren, a tight end Dara already had, with {f2(pts(12, 'Dara', 'Tyler Warren'))}.")
claim(f"Dara lost to Tom by {f2(-margin(12, 'Dara'))}, is 5-7, and Road to Glory makes it {pc(OT['Dara']['n_playoff'])}.")
# lost episodes
avg = {w: round(sum(t['points'] for t in M[w].values()) / 10, 2) for w in range(1, 13)}
assert sorted(avg.values(), reverse=True)[1] == avg[10]
claim(f"WEEK 10. The league averaged {f2(avg[10])}, the second-highest average of the season.")
claim(f"WEEK 11. The league averaged {f2(avg[11])}.")
margins = sorted(abs(round(a['points'] - b['points'], 2)) for w in range(1, 13) for a, b in pairs(w))
assert margins[2] == 1.30 and margins[3] == 1.40
claim(f"Jake {f2(M[10][RID['Jake']]['points'])}, Dara {f2(M[10][RID['Dara']]['points'])}: by {f2(margin(10, 'Jake'))}, the third-closest game of the season.")
mc, pk10 = pts(10, 'Dara', 'Christian McCaffrey'), pts(10, 'Dara', 'George Pickens')
claim(f"Christian McCaffrey ({f2(mc)}) and George Pickens ({f2(pk10)}) scored {f2(mc + pk10)} for Dara between them.")
d10 = swap(10, 'Dara', 'A.J. Brown', 'Stefon Diggs')
claim(f"Stefon Diggs scored {f2(pts(10, 'Dara', 'Stefon Diggs'))} on Dara's bench while A.J. Brown ({f2(pts(10, 'Dara', 'A.J. Brown'))}) started. Swap those two and Dara wins by {f2(d10 + margin(10, 'Dara'))}.")
assert pid_of('Tyler Higbee') in M[10][RID['Tom']]['players'] and not started(10, 'Tom', 'Tyler Higbee')
assert [x.strftime('%a') for x in moved('Conor', 'add', 'Patrick Mahomes', 10)][-1:] == ['Thu']
claim(f"to claim Tyler Higbee ({f2(pts(10, 'Tom', 'Tyler Higbee'))}, on the bench). On Thursday Conor claimed Mahomes, who scored {f2(pts(10, 'Conor', 'Patrick Mahomes'))} for Conor in an {f2(margin(10, 'Conor'))} win over Hegs.")
trade_gt = [t for t in TX if t['type'] == 'trade' and set(t['roster_ids']) == {RID['Gorvel'], RID['Tom']}][0]
tg = ts(trade_gt['status_updated']); assert tg.strftime('%a') == 'Sun' and round((kickoffs(10)['JAX']['ko'] - tg).total_seconds() / 3600) == 5
q10 = swap(10, 'Tom', 'Bryce Young', 'Trevor Lawrence')
claim(f"then benched Lawrence: {f2(pts(10, 'Tom', 'Trevor Lawrence'))} on the bench, Bryce Young {f2(pts(10, 'Tom', 'Bryce Young'))} in the lineup. Tom left {f2(F[10]['bench'][str(RID['Tom'])]['left'])} on the bench, the most of the week, and still beat Ian by {f2(margin(10, 'Tom'))}.")
assert max(v['left'] for v in F[10]['bench'].values()) == F[10]['bench'][str(RID['Tom'])]['left']
ka = [t for t in TX if t['status'] == 'complete' and 'Alvin Kamara' in [pname(p) for p in (t.get('adds') or {})] and ts(t['status_updated']).strftime('%Y-%m-%d') == '2026-11-11']
kd = [t for t in TX if t['status'] == 'complete' and 'Alvin Kamara' in [pname(p) for p in (t.get('drops') or {})] and ts(t['status_updated']).strftime('%Y-%m-%d') == '2026-11-11']
assert ts(ka[0]['status_updated']).strftime('%H:%M') == '08:10' and ts(kd[0]['status_updated']).strftime('%H:%M') == '10:19'
assert all(pid_of('Alvin Kamara') not in t['players'] for t in M[10].values())
claim(f"Kamara scored {f2(score(stat(10, 'Alvin Kamara')))} for nobody. Estime scored {f2(pts(10, 'Gorvel', 'Audric Estime'))} on Gorvel's bench")
claim(f"Gorvel beat Scody by {f2(margin(10, 'Gorvel'))} anyway")
claim(f"Conor {f2(M[11][RID['Conor']]['points'])}, Jack {f2(M[11][RID['Jack']]['points'])}: by {f2(margin(11, 'Conor'))}, the fourth-closest game of the season and Jack's first defeat since Week 5.")
assert [w for w in range(1, 12) if margin(w, 'Jack') < 0][-2:] == [5, 11]
j11 = swap(11, 'Jack', 'Jordyn Tyson', 'Rico Dowdle')
claim(f"Jack started Jordyn Tyson ({f2(pts(11, 'Jack', 'Jordyn Tyson'))}) with Rico Dowdle ({f2(pts(11, 'Jack', 'Rico Dowdle'))}) on the bench, a {f2(j11)} mistake in a {f2(-margin(11, 'Jack'))} defeat.")
q11 = swap(11, 'Tom', 'Trevor Lawrence', 'Bryce Young')
assert not started(11, 'Tom', 'Antonio Williams')
claim(f"Gorvel beat Tom by {f2(margin(11, 'Gorvel'))}. This time Tom started Lawrence ({f2(pts(11, 'Tom', 'Trevor Lawrence'))}) and benched Young ({f2(pts(11, 'Tom', 'Bryce Young'))}), and left Antonio Williams ({f2(pts(11, 'Tom', 'Antonio Williams'))}) on the bench as well. Tom's best possible lineup, {f2(F[11]['bench'][str(RID['Tom'])]['best'])}, wins.")
assert F[11]['bench'][str(RID['Tom'])]['best'] > M[11][RID['Gorvel']]['points']
ev = {w: pts(w, 'Gorvel', 'Mike Evans') for w in range(7, 13)}
assert [w for w, v in ev.items() if v > 0] == [11, 12]
claim(f"Mike Evans scored for Gorvel for the first time, in the fifth week of the deal: {f2(ev[11])}.")
assert [x.strftime('%a') for x in moved('Scody', 'drop', 'T.J. Hockenson', 11)] == ['Wed'] and [x.strftime('%a') for x in moved('Scody', 'add', 'T.J. Hockenson', 11)][-1] == 'Sat'
assert all(pid_of('Dallas Goedert') not in t['players'] for t in M[11].values()) and not started(11, 'Scody', 'T.J. Hockenson')
claim(f"Hockenson scored {f2(pts(11, 'Scody', 'T.J. Hockenson'))} on Scody's bench and Goedert {f2(score(stat(11, 'Dallas Goedert')))} for nobody. Scody lost to Dara by {f2(margin(11, 'Dara'))}.")
assert [x.strftime('%a') for x in moved('Hegs', 'add', 'Tampa Bay Buccaneers', 11)] == ['Wed'] and started(11, 'Hegs', 'Tampa Bay Buccaneers') and started(12, 'Hegs', 'Tampa Bay Buccaneers')
claim(f"Hegs claimed Tampa Bay's defence on the Wednesday of Week 11 and started it: {f2(pts(11, 'Hegs', 'Tampa Bay Buccaneers'))}. Hegs started it again in Week 12: {f2(pts(12, 'Hegs', 'Tampa Bay Buccaneers'))}.")
perfect = sorted(NICK[int(r)] for r, v in F[11]['bench'].items() if v['left'] < 0.005)
assert perfect == sorted(['Gorvel', 'Ian', 'Hegs', 'Conor'])
claim(f"Benches held {f2(left[11])}, the least of the season, and four managers, Gorvel, Ian, Hegs and Conor, started their best possible lineup.")

# ---------------- trade talk ----------------
def side(pl, w0):
    return round(sum(pts(w, who, n) if pid_of(n) in M[w][RID[who]]['players'] else 0.0 for w in range(w0, 13) for n, who in pl), 2)
GD1 = (side([('Ladd McConkey', 'Dara'), ('Tyler Warren', 'Dara')], 5), side([('Terry McLaurin', 'Gorvel'), ('Josh Downs', 'Gorvel')], 5))
JJ = (side([(n, 'Jack') for n in JJA], 5), side([(n, 'Jake') for n in JJB], 5))
GD2 = (side([('George Pickens', 'Dara')], 7), side([('Mike Evans', 'Gorvel')], 7))
GT = (side([('Trevor Lawrence', 'Tom')], 10), side([('Zach Charbonnet', 'Gorvel')], 10))
trades = [t for t in TX if t['type'] == 'trade' and t['status'] == 'complete']
assert len(trades) == 4 and sum(1 for t in trades if RID['Gorvel'] in t['roster_ids']) == 3
net = round((GD1[1] - GD1[0]) + (GD2[1] - GD2[0]) + (GT[1] - GT[0]), 2)
for (wk_, a_side, b_side, na, nb), (a, b) in zip(((5, 'Dara', 'Gorvel', 'Ladd McConkey, Tyler Warren', 'Terry McLaurin, Josh Downs'),
                                                  (5, 'Jack', 'Jake', "Ja'Marr Chase, Sam LaPorta, D'Andre Swift", 'James Cook, Zay Flowers'),
                                                  (7, 'Dara', 'Gorvel', 'George Pickens', 'Mike Evans'),
                                                  (10, 'Tom', 'Gorvel', 'Trevor Lawrence', 'Zach Charbonnet')), (GD1, JJ, GD2, GT)):
    claim(f"WEEK {wk_} · {a_side.upper()} ⇄ {b_side.upper()} {a_side} +{f2(a - b)} {a_side} got {na} {f2(a)} {b_side} got {nb} {f2(b)}")
claim(f"GORVEL, ALL THREE TRADES Gorvel −{f2(-net)}")
claim(f"lost all three on points, by {f2(-net)} in total. Since the first of them, in Week 5, Gorvel has not lost a game: {rec('Gorvel', range(5, 13))}")
claim(f"−{f2(-net)} GORVEL'S TRADES, ON POINTS")
lead9 = round(sum(pts(w, 'Jack', n) for w in range(5, 10) for n in JJA) - sum(pts(w, 'Jake', n) for w in range(5, 10) for n in JJB), 2)
assert lead9 == 82.90
claim(f"The lead was {f2(lead9)} after Week 9. It is {f2(JJ[0] - JJ[1])} now. Three weeks, {f2(JJ[0] - JJ[1] - lead9)} of movement")
wk = {w: (round(sum(pts(w, 'Jack', n) for n in JJA), 2), round(sum(pts(w, 'Jake', n) for n in JJB), 2)) for w in (10, 11, 12)}
claim(f"Jack won Week 10 by {f2(wk[10][0] - wk[10][1])}, Jake won Week 11 by {f2(wk[11][1] - wk[11][0])}, Jack won Week 12 by {f2(wk[12][0] - wk[12][1])}.")
def three(who, n): return ', '.join(f2(pts(w, who, n)) for w in (10, 11, 12))
claim(f"Ja'Marr Chase went {three('Jack', JJA[0])}: Chase is chasing less.")
assert not started(10, 'Jack', "D'Andre Swift") and pts(10, 'Jack', "D'Andre Swift") == 0
claim(f"D'Andre Swift went 0.00 on the bench, {f2(pts(11, 'Jack', JJA[2]))}, then {f2(pts(12, 'Jack', JJA[2]))} on Thanksgiving.")
assert not any(started(w, 'Jack', 'Sam LaPorta') for w in (10, 11, 12))
lp = [f2(pts(w, 'Jack', 'Sam LaPorta')) for w in (10, 11, 12)]
claim(f"Sam LaPorta scored {lp[0]}, {lp[1]} and {lp[2]}, all on Jack's bench.")
claim(f"James Cook {three('Jake', JJB[0])}, and Zay Flowers {three('Jake', JJB[1])}.")
claim(f"Since the deal: Jack {f2(JJ[0])}, Jake {f2(JJ[1])}. Jack leads by {f2(JJ[0] - JJ[1])} on total points.")
claim(f"Jake's two have averaged {f2(JJ[1] / 2)} each since the deal and Jack's three {f2(JJ[0] / 3)}.")
claim(f"JAKE POINTS PER PLAYER, BY {f2(JJ[1] / 2 - JJ[0] / 3)}")
claim(f"JACK WINS SINCE THE DEAL, {rec('Jack', range(5, 13))} TO {rec('Jake', range(5, 13))}")
claim(f"Then George Pickens came back and scored {f2(pk10)} in Week 10, which on its own is more than Mike Evans has scored since the deal.")
assert pk10 > GD2[1]
claim(f"Evans came back in Week 11, the fifth week of the deal, with {f2(ev[11])}, then {f2(ev[12])}. Since the deal: Pickens {f2(GD2[0])}, Evans {f2(GD2[1])}, Dara by {f2(GD2[0] - GD2[1])}. Since the deal: Gorvel {rec('Gorvel', range(7, 13))}, Dara {rec('Dara', range(7, 13))}.")
claim(f"GORVEL GAMES SINCE, {rec('Gorvel', range(7, 13))} TO {rec('Dara', range(7, 13))}")
claim(f"Since then: Lawrence {f2(GT[0])} for Tom, Charbonnet {f2(GT[1])} for Gorvel, Tom by {f2(GT[0] - GT[1])}.")
q12 = swap(12, 'Tom', 'Trevor Lawrence', 'Bryce Young')
for w, q in ((10, q10), (11, q11), (12, q12)):
    claim(f"WEEK {w}")
    assert q > 0
claim(f"TOTAL {f2(q10 + q11 + q12)}")
claim(f"Tom won the trade by {f2(GT[0] - GT[1])} and has given {f2(q10 + q11 + q12)} of it back at the team sheet. Gorvel is {rec('Gorvel', range(10, 13))} since the deal, including a {f2(margin(11, 'Gorvel'))} win over Tom in Week 11. Tom is {rec('Tom', range(10, 13))}.")
for w, a, b, d in ((10, 'Bryce Young', 'Trevor Lawrence', q10), (11, 'Trevor Lawrence', 'Bryce Young', q11), (12, 'Trevor Lawrence', 'Bryce Young', q12)):
    claim(f"WEEK {w} {a} {f2(pts(w, 'Tom', a))} {b} {f2(pts(w, 'Tom', b))} {f2(d)}")

# ---------------- road to glory ----------------
claim(f"from {N:,} simulated finishes of Weeks 13 and 14.")
claim("against every one of the 1,024 ways the last ten games can go.")
assert len(OD['meta']['schedule']['13']) + len(OD['meta']['schedule']['14']) == 10
claim(f"pulled three weeks' worth towards the league average of {OD['meta']['league_mean']:.2f}, with a typical week-to-week swing of {OD['meta']['sigma']:.2f} points")
o = OT
claim(f"Gorvel finishes top in {o['Gorvel']['first']:.1f}% of the simulations, and Jack in the rest.")
assert o['Gorvel']['n_first'] + o['Jack']['n_first'] == N
claim(f"Lose both and Jack still gets the bye in {o['Jack']['bye_by_wins_n'][0]:,} of the {o['Jack']['by_wins'][0][1]:,} simulations where that happened.")
claim(f"Lose both and Tom is still in {pc(o['Tom']['by_wins_n'][0], o['Tom']['by_wins'][0][1])} of the time.")
claim(f"Win one and Hegs made it in all {o['Hegs']['by_wins'][1][1]:,} simulations where that happened")
for nick, ws in (('Hegs', (0,)), ('Dano', (0,)), ('Dara', (2, 1)), ('Conor', (2, 1)), ('Jake', (2, 1)), ('Scody', (2,))):
    for k in ws:
        claim(pc(o[nick]['by_wins_n'][k], o[nick]['by_wins'][k][1]))
claim(f"Ian finishes last in {o['Ian']['n_last']:,} of the {N:,} simulations. In the other {N - o['Ian']['n_last']:,}, Scody does.")
claim(f"Dara wins and goes to {o['Dara']['if_win']:.1f}%; Dara loses and drops to {o['Dara']['if_loss']:.1f}%, the biggest swing of the week.")
c = OD['cond']
jf = lambda key: f"{100 * c[key]['Jack'][1] / c[key]['Jack'][2]:.1f}%"
df = lambda key: f"{100 * c[key]['Dara'][0] / c[key]['Dara'][2]:.1f}%"
claim(f"If Gorvel wins in Week 13, Jack finishes top in {jf('13:Gorvel:W')} of the simulations; if Ian wins, {jf('13:Gorvel:L')}. If Dara wins in Week 14, Dara makes the playoffs in {df('14:Dara:W')} of them; if Ian wins, {df('14:Dara:L')}.")
assert OD['meta']['schedule']['13'].count(['Gorvel', 'Ian']) == 1 and OD['meta']['schedule']['14'].count(['Ian', 'Dara']) == 1
for nick in NICK.values():
    v = o[nick]
    lab = 'IN' if EX['playoff'][nick]['clinched'] else ('OUT' if EX['playoff'][nick]['eliminated'] else pc(v['n_playoff']))
    claim(f"{nick} {v['team']}{' CLINCHED' if lab == 'IN' else (' ELIMINATED' if lab == 'OUT' else '')} {v['wins']}-{v['losses']} {lab}")

cw13 = lambda n, r: OD['cond'][f'13:{n}:{r}'][n]
claim(f"Week 13 v Hegs: win in, lose {pc(cw13('Tom', 'L')[0], cw13('Tom', 'L')[2])}")
assert EX['playoff']['Tom']['by_own_wins']['1']['guaranteed'] and EX['playoff']['Tom']['by_own_wins']['2']['guaranteed']
assert cw13('Hegs', 'W')[0] == cw13('Hegs', 'W')[2] and not EX['playoff']['Hegs']['by_own_wins']['1']['guaranteed']
claim(f"Week 13 v Tom: win >99.9%, lose {pc(cw13('Hegs', 'L')[0], cw13('Hegs', 'L')[2])}")
claim(f"Week 13 v Conor: win {pc(cw13('Scody', 'W')[0], cw13('Scody', 'W')[2])}, lose out")
assert not EX['playoff']['Scody']['by_own_wins']['1']['possible']
for n_, o_ in (('Dara', 'Dano'), ('Conor', 'Scody'), ('Jake', 'Jack')):
    claim(f"Week 13 v {o_}: win {pc(cw13(n_, 'W')[0], cw13(n_, 'W')[2])}, lose {pc(cw13(n_, 'L')[0], cw13(n_, 'L')[2])}")

# ---------------- table, bench, medical bay ----------------
claim(f"Tom and Dano are both 7-5, {f2(pf['Tom'] - pf['Dano'])} points apart, more than anyone has scored in a single week this season.")
assert pf['Tom'] - pf['Dano'] > max(t['points'] for w in range(1, 13) for t in M[w].values())
assert max(pf[n] for n in NICK.values() if n not in ('Gorvel', 'Jack')) == pf['Hegs']
claim(f"Dara, Conor and Jake are all 5-7 and separated by {f2(max(pf['Dara'], pf['Conor'], pf['Jake']) - min(pf['Dara'], pf['Conor'], pf['Jake']))} points.")
assert all(F[w]['table'][str(RID['Ian'])]['pos'] == 10 and sum(1 for v in F[w]['table'].values() if v['w'] == F[w]['table'][str(RID['Ian'])]['w']) == 1 for w in (10, 11, 12))
ib = F[12]['bench'][str(RID['Ian'])]
claim(f"Ian's best lineup, {f2(ib['best'])}, beats Jack's {f2(M[12][RID['Jack']]['points'])} by {f2(ib['best'] - M[12][RID['Jack']]['points'])}.")
assert [NICK[int(r)] for r, v in F[12]['bench'].items() if v.get('would_have_beaten')] == ['Ian']
assert sorted(x[0] for x in ib['ins']) == ['Adonai Mitchell', 'Jordan Love', 'Omarion Hampton'] and sorted(x[0] for x in ib['outs']) == ['Bo Nix', 'Denzel Boston', 'Quinshon Judkins']
claim(f"Ian left {f2(ib['left'])}, the most of the week")
assert max(v['left'] for v in F[12]['bench'].values()) == ib['left']
co = stat(12, 'Blake Corum'); assert (co['rush_att'], co['rush_yd']) == (32, 184) and not started(12, 'Jack', 'Blake Corum') and started(12, 'Jack', "Ja'Marr Chase")
claim(f"Jack left {f2(F[12]['bench'][str(RID['Jack'])]['left'])}, with Blake Corum (32 carries, 184 yards, {f2(pts(12, 'Jack', 'Blake Corum'))}) on the bench and Ja'Marr Chase ({f2(pts(12, 'Jack', JJA[0]))}) in the lineup")
claim(f"Up from {f2(left[11])} in Week 11, the least of the season, to {f2(left[12])}, the most. Week 4's {f2(left[4])} had held the record for eight weeks.")
assert sorted(left.values())[-2] == left[4]
inj = {}
for r in ROSTERS.values():
    for p in r['players'] or []:
        if (PLAYERS.get(p) or {}).get('injury_status'): inj.setdefault(NICK[r['roster_id']], []).append(pname(p))
cnt = {k: len(v) for k, v in inj.items()}
assert sorted(k for k, v in cnt.items() if v == max(cnt.values())) == ['Dano', 'Ian', 'Scody'] and max(cnt.values()) == 5 and cnt['Jack'] == cnt['Dara'] == 1
listed = re.findall(r'<div class="inj-player">([^<]+)</div>', raw)
still = re.search(r'Still in the bay: (.*?)</p>', raw).group(1)
everyone = {n for v in inj.values() for n in v}
for n in everyone:
    assert n in listed or n.replace(' Sr.', '') in still or n in still, ('missing from the bay', n)
for n in listed:
    assert n in everyone or n == 'Puka Nacua', n
claim(f"Dak Prescott, the stand-in, has scored {f2(pts(11, 'Hegs', 'Dak Prescott'))} and {f2(pts(12, 'Hegs', 'Dak Prescott'))} in the last two weeks.")
claim(f"{f2(pts(11, 'Tom', 'Antonio Williams'))} on Tom's bench in Week 11, enough to have beaten Gorvel, then {f2(pts(12, 'Tom', 'Antonio Williams'))} on Tom's bench this week.")
assert M[11][RID['Tom']]['points'] + pts(11, 'Tom', 'Antonio Williams') - min(pts(11, 'Tom', n) for n in ('Nico Collins', 'Malik Nabers', 'Tetairoa McMillan')) > M[11][RID['Gorvel']]['points']
assert all(pts(w, 'Scody', 'Josh Jacobs') == 0 for w in (10, 11, 12))
assert pid_of('Brock Purdy') not in st12 and not started(12, 'Jake', 'Brock Purdy')

# ---------------- also this week ----------------
hs = stat(12, 'Chuba Hubbard'); ck = stat(12, 'Jalen Coker'); ml = stat(12, 'Chase McLaughlin')
assert game(12, 'CAR') == (38, 'TB', 20) and (hs['rush_yd'], hs['rush_td']) == (198, 3) and (ml['fga'], ml['fgmiss']) == (2, 2) and (ck['rec'], ck['rec_yd'], ck['rec_td']) == (6, 162, 1)
claim(f"Chuba Hubbard ran for 198 yards and three touchdowns: {f2(pts(12, 'Hegs', 'Chuba Hubbard'))}, started. Against Hubbard, Hegs started Tampa Bay's defence: {f2(pts(12, 'Hegs', 'Tampa Bay Buccaneers'))}.")
claim(f"Jalen Coker caught six for 162 yards and a touchdown, {f2(pts(12, 'Hegs', 'Jalen Coker'))}, on Hegs' bench.")
claim(f"Hegs won by {f2(margin(12, 'Hegs'))}. Hegs isn't a fantasy team any more.")
claim(f"Jake did, in Weeks 11 and 12, for {f2(pts(11, 'Jake', 'Kansas City Chiefs'))} and {f2(pts(12, 'Jake', 'Kansas City Chiefs'))}")
assert all(started(w, 'Jake', 'Kansas City Chiefs') for w in (11, 12)) and not any(started(w, 'Jack', 'Kansas City Chiefs') if pid_of('Kansas City Chiefs') in M[w][RID['Jack']]['players'] else False for w in (10, 11, 12))
claim(f"Flowers went {three('Jake', 'Zay Flowers')}, and Jake won all three.")
mw = moved('Hegs', 'drop', 'Michael Wilson', 12)[-1]; assert mw.strftime('%Y-%m-%d %H:%M') == '2026-11-26 00:08'
assert [pname(p) for p in M[12][RID['Gorvel']]['players'] if ppos(p) == 'TE'] == ['George Kittle']
assert 'Dallas Goedert' in [pname(p) for t in TX if ts(t['status_updated']).strftime('%Y-%m-%d') == '2026-11-11' and t['status'] == 'complete' for p, r in (t.get('drops') or {}).items() if r == RID['Gorvel']]
claim(f"Dano (score fewer points): {f2(M[10][RID['Dano']]['points'])}, {f2(M[11][RID['Dano']]['points'])}, {f2(M[12][RID['Dano']]['points'])}, and still fourth.")
assert rec('Ian', (10, 11, 12)) == '0-3'
P_ = lambda w, who, n: f2(pts(w, who, n))
d = swap(11, 'Scody', 'C.J. Stroud', 'Jared Goff')
claim(f"Scody started C.J. Stroud ({P_(11, 'Scody', 'C.J. Stroud')}) over Jared Goff ({P_(11, 'Scody', 'Jared Goff')}), wrong by {f2(d)}.")
d = swap(12, 'Scody', 'Jared Goff', 'C.J. Stroud')
claim(f"Scody started Goff ({P_(12, 'Scody', 'Jared Goff')}) over Stroud ({P_(12, 'Scody', 'C.J. Stroud')}), wrong by {f2(d)}.")
d = swap(10, 'Hegs', 'Jalen Coker', 'Garrett Wilson')
claim(f"Hegs started Jalen Coker ({P_(10, 'Hegs', 'Jalen Coker')}) over Garrett Wilson ({P_(10, 'Hegs', 'Garrett Wilson')}), wrong by {f2(d)}.")
d = swap(12, 'Hegs', 'Luther Burden III', 'Jalen Coker')
claim(f"Hegs benched Coker ({P_(12, 'Hegs', 'Jalen Coker')}) for Luther Burden III ({P_(12, 'Hegs', 'Luther Burden III')}), wrong by {f2(d)}.")
d = swap(12, 'Ian', 'Bo Nix', 'Jordan Love')
claim(f"Ian started Bo Nix ({P_(12, 'Ian', 'Bo Nix')}) over Jordan Love ({P_(12, 'Ian', 'Jordan Love')}): wrong by {f2(d)}.")
d = swap(12, 'Dara', 'Chig Okonkwo', 'Tyler Warren')
claim(f"Dara started Chig Okonkwo ({P_(12, 'Dara', 'Chig Okonkwo')}) over Tyler Warren ({P_(12, 'Dara', 'Tyler Warren')}): wrong by {f2(d)}.")
d = swap(12, 'Jack', 'Travis Kelce', 'Sam LaPorta')
claim(f"started Kelce ({P_(12, 'Jack', 'Travis Kelce')}) over LaPorta ({P_(12, 'Jack', 'Sam LaPorta')}): wrong by {f2(d)}.")
w9t = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', w9)))
assert 'Jack started Sam LaPorta (7.20) over Travis Kelce (17.30): wrong by 10.10' in w9t

# ---------------- page-wide checks ----------------
assert not re.search(r'\b(he|his|him|she|her)\b', TXT, re.I), re.findall(r'.{40}\b(?:he|his|him|she|her)\b.{40}', TXT, re.I)[:5]
assert 'Nobody' not in TXT and "NOBODY'S" not in TXT, 'Nobody team mentioned'
assert '{{' not in raw and 'Week 9</title>' not in raw and '<title>Big News Review — Week 12</title>' in raw
for w in (1, 2, 3, 4, 5, 6, 8, 9, 12):
    p = open(os.path.join(SITE, f'week-{w}', 'index.html'), encoding='utf-8').read()
    chips = re.findall(r'<a class="week-chip" href="\.\./week-(\d+)/"', p)
    assert chips == ['1', '2', '3', '4', '5', '6', '8', '9', '12'], (w, chips)
    assert len(re.findall(r'aria-current="page">WEEK %d<' % w, p)) == 1, w
w9f = re.findall(r'<a class="foot-link" href="([^"]+)">', w9)
assert w9f == ['../week-8/', '../week-12/', '../'], w9f
idx = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
assert idx.count('week-card latest') == 1 and 'href="week-12/">READ WEEK 12' in idx and '<a class="week-card latest" href="week-12/">' in idx

print(f'{n_ok} phrase checks passed, {len(fails)} failed')
for x in fails:
    print('  MISSING:', x)
sys.exit(1 if fails else 0)
