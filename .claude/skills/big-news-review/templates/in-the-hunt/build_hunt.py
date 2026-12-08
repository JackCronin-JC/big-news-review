"""Build in-the-hunt/index.html from the data files and the sources in src/ next to this script.

Run from the repo root:  PYTHONPATH=.claude/skills/big-news-review/scripts BNR_WEEK=13 python3 .claude/skills/big-news-review/templates/in-the-hunt/build_hunt.py
Every number the page computes (records, points for, model constants, odds, "After Week 12") comes from the
data files here; the checker re-derives them separately from the raw files.
"""
import html, json, os, re, sys
from common import *

ROOT = os.getcwd()
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')
OUT = os.path.join(ROOT, 'in-the-hunt', 'index.html')
HUNTERS = ['Hegs', 'Jake', 'Conor', 'Scody', 'Dara']
RID = {v: k for k, v in NICK.items()}
OD = load('odds13.json'); EX = load('exact13.json')
N = OD['meta']['n']
OT = {v['nick']: v for v in OD['teams'].values()}
W13 = {}
PF13 = {}
for w in range(1, WEEK + 1):
    for a, b in pairs(w):
        for x, y in ((a, b), (b, a)):
            n = NICK[x['roster_id']]
            W13[n] = W13.get(n, 0) + (1 if x['points'] > y['points'] else 0)
            PF13[n] = PF13.get(n, 0) + x['points']
REC = {n: f"{W13[n]}-{WEEK - W13[n]}" for n in W13}
PF = {n: f"{PF13[n]:.2f}" for n in PF13}
SCHED = OD['meta']['schedule']['14']

# ---------- the model constants (the one JSON block) ----------
CONST = dict(
    n=N, sigma=OD['meta']['sigma'], leagueMean=OD['meta']['league_mean'], shrinkWeeks=OD['meta']['shrink_weeks'],
    playoffTeams=LEAGUE['settings']['playoff_teams'],
    teams={NICK[r]: dict(mu=OT[NICK[r]]['mu'], wins=W13[NICK[r]], pf=round(PF13[NICK[r]], 2)) for r in sorted(NICK)},
    schedule=[list(g) for g in SCHED],
    hunters=HUNTERS,
)

# ---------- odds strings ----------
def pc(n, d=N): return f"{100 * n / d:.1f}%"
def odds_label(nick):
    t = OT[nick]
    if t['n_playoff'] == N and not EX['playoff'][nick]['clinched']: return '>99.9%'
    return pc(t['n_playoff'])
def cond_label(nick, won):
    by = EX['playoff'][nick]['by_own_wins']['1' if won else '0']
    if by['guaranteed']: return 'in'
    if not by['possible']: return 'out'
    c = OD['cond'][f"14:{nick}:{'W' if won else 'L'}"][nick]
    return '>99.9%' if c[0] == c[2] else pc(c[0], c[2])
w12 = open(os.path.join(ROOT, 'week-12', 'index.html'), encoding='utf-8').read()
def after12(nick):
    m = re.search(r'data-nick="%s"[^>]*>.*?<span class="gl-val">([^<]*)</span>' % nick, w12, re.S)
    return html.unescape(m.group(1))
OPP = {}
for a, b in SCHED: OPP[a] = b; OPP[b] = a

# ---------- copy (verbatim from the brief) ----------
HERO_INTRO = "One regular-season week left, two playoff places still open, and five hunters after them. Jack, Gorvel, Tom and Dano are already mounted on the wall, and Ian's season is closed. Everyone else gets a hunt to match their odds: a game drive for the team that has all but bagged it, and a mammoth and a pointed stick for the team that needs a miracle."
RUN_NOTE = "Each press plays one random Week 14 from the same model as the odds, right here in your browser. It's a toy, not a prediction: press it enough times and the tally settles on the odds."
HOW = ("The odds come from 100,000 simulated Week 14s. Each team's score is drawn from a normal curve centred on its season average, pulled three weeks' worth towards the league average of 123.09, with a spread of 23.89. "
       "The top six make the playoffs, with ties broken on points for. Every \"clinched\", \"in\" and \"out\" on this page was also checked exactly against all 32 ways the five Week 14 games can go. "
       "In 100,000 simulations Hegs never missed, so the real fight is four teams for one place. " "The model knows nothing about injuries or byes: Arizona and Dallas sit out Week 14, which takes Tyler Allgeier and Trey McBride from Scody and Dak Prescott from Hegs. " "The WHAT IT TAKES lines for Jake, Conor, Scody and Dara assume Hegs stays in the top six. Hegs only drops out by losing to Dano while at least two 5-8 teams win and pass Hegs on points, and then the two of them with the most points are in.")
HOW2 = "The routes come from the same 100,000 simulations: for each team, every combination of the three games between the chasers, how often it happens, and how often that team gets in on it."
CARDS = {
 'Hegs': dict(kick='THE SAFARI', head='SAFARI, SO GOOD',
   takes="Beat Dano and the 5 seed is Hegs's. Lose, and Hegs is still in unless two chasers finish 6-8 with more points: they start 108.42 (Jake), 116.74 (Conor), 143.08 (Scody) and 159.72 (Dara) behind. Hegs made it in all 100,000 simulations.",
   last="Lost to Tom 88.06 to 81.52. All six players on Hegs's bench scored 0.00 between them, so there was nobody to blame and nobody to call. The guide is doing the driving; Hegs just has to stay in the Land Rover."),
 'Jake': dict(kick='THE BOWHUNTER', head='THE BUCK STOPS HERE',
   takes="Beat Scody. Then Jake is in unless Conor beats Tom and outscores Jake by more than 8.32, or Dara beats Ian and outscores Jake by more than 51.30.",
   last="Lost to Jack 158.98 to 128.62, and Ja'Marr Chase, traded away by Jake in Week 5, scored 30.20 of Jack's points. Jake set the best possible lineup (0.00 left on the bench) and still lost by 30.36. Now Jake is up a tree at dawn, bow drawn, with Scody in the next tree over."),
 'Conor': dict(kick='THE DUCK HUNT', head='WHAT THE DUCK',
   takes="Beat Tom, then finish with more points than whichever of Jake and Scody wins: Conor starts 8.32 behind Jake and 26.34 ahead of Scody. If Dara beats Ian, Dara must not outscore Conor by more than 42.98.",
   last="Lost to Scody 117.92 to 85.70 with Carnell Tate (31.70) and Khalil Shakir (20.00) on the bench. Conor's best legal lineup scored 122.80, enough to beat Scody. That's 37.10 points the dog fetched and Conor left in the truck, the most anyone left this week. Start them and Conor is 6-7, not 5-8."),
 'Scody': dict(kick='THE ROYAL HUNT', head='TALON SHOW',
   takes="Beat Jake. Then Scody needs Conor to lose to Tom, or to outscore Conor by more than 26.34. If Dara beats Ian, Dara must not outscore Scody by more than 16.64.",
   last="Beat Conor 117.92 to 85.70. Tyler Allgeier, picked up as a free agent on Friday, scored 22.80, the most of anyone Scody started. Saquon Barkley's 25.80 sat on the bench and it didn't matter. The falcon is up, and the quarry is the same one Jake is aiming at."),
 'Dara': dict(kick='THE ICE AGE', head='MAMMOTH TASK',
   takes="Beat Ian, then outscore whoever wins Jake v Scody by more than 51.30 (Jake) or 16.64 (Scody). If Conor beats Tom, outscore Conor by more than 42.98 as well.",
   last="Lost to Dano 102.88 to 68.90, the lowest score of the week. Jayden Daniels started and scored 0.40 while Ladd McConkey sat on the bench with 18.20. Dara is now going after a mammoth with a pointed stick, and the mammoth has seen the scoreboard."),
}

def esc(s): return html.escape(s, quote=False)

# ---------- scenes ----------
def read(name):
    with open(os.path.join(SRC, name), encoding='utf-8') as f: return f.read()
def burst_css(m):
    """@@BURST:prefix:start:end@@ -> keyframes for the star burst of one scene (percent of the run)."""
    p, a, b = m.group(1), float(m.group(2)), float(m.group(3))
    return (f"@keyframes {p}-burst{{0%,{a}%{{opacity:0;transform:translate(0,0) scale(.2)}}"
            f"{a + 2}%{{opacity:1;transform:translate(calc(var(--dx)*.3),calc(var(--dy)*.3)) scale(1)}}"
            f"{b}%,100%{{opacity:0;transform:translate(var(--dx),var(--dy)) scale(1.1)}}}}")
# ---------- stages: themed backdrop + shooter (stageN.svg), shared layers added here ----------
STAR_DIRS = [(-30, -14), (30, -18), (-12, -34), (18, -36), (-38, 6), (40, 4)]
def common(m):
    cx, fy, vx, vy = (int(x) for x in m.groups())
    st = ''.join(f'<g class="tg-st" style="--dx:{dx}px;--dy:{dy}px"><use href="#star" x="-6" y="-6" width="12" height="12"/></g>' for dx, dy in STAR_DIRS)
    return (f'<g class="tg" transform="translate({cx},{fy})">'
            '<g class="tg-m"><g class="tg-mi"><use class="tg-use" href="#m-hegs" x="-40" y="-58" width="80" height="60"/></g></g>'
            '<g class="tg-tag"><rect class="o" x="-23" y="4" width="46" height="13.5" rx="2" fill="#fffbe6"/><text class="tg-n" x="0" y="14.4" font-size="11.5" fill="#14211B">NAME</text></g>'
            '<g class="tg-pen"><path class="ol" stroke-width="2.2" d="M0 0V-50"/><path class="o" fill="#B3261E" d="M0-50H52L43-37 52-24H0Z"/>'
            '<text class="tg-pl" x="23" y="-36.5" font-size="17" fill="#fff">L</text><text class="tg-pn" x="23" y="-27.4" font-size="8.6" fill="#fff">NAME</text></g>'
            f'<g class="tg-pf" transform="translate(0,-30)">{st}</g></g>'
            '<g class="ptsg"><rect x="8" y="8" width="304" height="164" rx="9" fill="#fffdf2" stroke="#2a1f16" stroke-width="2"/>'
            '<text class="pt-h" x="160" y="29" font-size="18" fill="#B3261E">DOWN TO POINTS</text><g class="pt-rows"></g></g>'
            f'<g transform="translate({vx},{vy})"><g class="vtk-in"><use href="#tkt" x="-39" y="-19.5" width="78" height="39"/>'
            '<use href="#star" x="-52" y="-24" width="11" height="11"/><use href="#star" x="42" y="-26" width="9" height="9"/><use href="#star" x="40" y="12" width="10" height="10"/><use href="#star" x="-50" y="10" width="8" height="8"/></g></g>'
            f'<g transform="translate({cx},{fy - 24})"><g class="vtk-out"><path class="ol" stroke-width="2" d="M-8 12L-12 24M8 12L12 24"/><use href="#tkt" x="-26" y="-13" width="52" height="26"/></g></g>')
SCENE_FILES = {'Hegs': 1, 'Jake': 2, 'Conor': 3, 'Scody': 4, 'Dara': 5}
scene_css, scenes = read('stage.css') + '\n' + burst_css(re.match(r'@@BURST:(\w+):([\d.]+):([\d.]+)@@', '@@BURST:tg:45:66@@')) + '\n', {}
for n, i in SCENE_FILES.items():
    scenes[n] = re.sub(r'@@COMMON:(\d+):(\d+):(\d+):(\d+)@@', common, read(f'stage{i}.svg'))
    scene_css += read(f'stage{i}.css') + '\n'
MASCOTS = read('mascots.svg')

# ---------- routes (paths13.json, a replay of the same 100,000 simulations) ----------
PA = load('paths13.json')
GW = PA['games_won']
CHASE = [('Scody', 'Jake'), ('Conor', 'Tom'), ('Ian', 'Dara')]
ORDER = {'Hegs': ['HD'], 'Jake': ['SJ', 'CT', 'ID'], 'Scody': ['SJ', 'CT', 'ID'], 'Conor': ['CT', 'SJ', 'ID'], 'Dara': ['ID', 'SJ', 'CT']}
GAMEPAIR = {'HD': ('Hegs', 'Dano'), 'SJ': ('Scody', 'Jake'), 'CT': ('Conor', 'Tom'), 'ID': ('Ian', 'Dara')}
CIDX = {'SJ': 0, 'CT': 1, 'ID': 2}
FENCE = f"{PF13['Hegs'] - PF13['Jake']:.2f}"
def loser_of(g, w): return GAMEPAIR[g][1] if GAMEPAIR[g][0] == w else GAMEPAIR[g][0]
def join_and(xs): return xs[0] if len(xs) == 1 else ', '.join(xs[:-1]) + ' and ' + xs[-1]
def route_rows(n):
    rows = []
    if n == 'Hegs':
        for w in ('Hegs', 'Dano'):
            inn = sum(r['n'] for r in PA['ways']['Hegs'] if r['winners'][0] == w)
            rows.append(dict(win=[w], happens=GW[w], inn=inn, shots=[(w, loser_of('HD', w))], tied=[]))
        rows.sort(key=lambda r: -r['inn'])
        return rows
    for r in PA['routes'][n]:
        if not r['hunter_in']: continue
        win = r['winners']
        wmap = {g: win[CIDX[g]] for g in CIDX}
        tied = sorted({wmap['SJ']} | ({'Conor'} if wmap['CT'] == 'Conor' else set()) | ({'Dara'} if wmap['ID'] == 'Dara' else set()), key=lambda x: HUNTERS.index(x))
        rows.append(dict(win=win, happens=r['happens'], inn=r['hunter_in'], shots=[(wmap[g], loser_of(g, wmap[g])) for g in ORDER[n]], tied=tied))
    return rows
def route_html(n):
    rows = route_rows(n); out = ''
    for i, r in enumerate(rows):
        every = r['inn'] == r['happens']
        words = ', '.join(f'{w} shoots {l}' for w, l in r['shots'])
        if n == 'Hegs':
            tail = f"{n} in every time" if r['shots'][0][0] == 'Hegs' else f"{n} still in every time: nobody clears the {FENCE} fence"
        else:
            others = [t for t in r['tied'] if t != n]
            tail = f"{n} in every time" if every else f"{n} in {pc(r['inn'], r['happens'])} of these: down to points with {join_and(others)}"
        lead = f"Happens in {pc(r['happens'])}" + (' of simulations' if i == 0 else '')
        if n == 'Hegs': sub = f"Down to points: Hegs stays in every time, nobody clears the {FENCE} fence" if r['shots'][0][0] == 'Dano' else ''; tied = ['Hegs'] + HUNTERS[1:] if sub else []
        else:
            tied = r['tied'] if not every else []
            sub = f"Down to points: {n} gets in on {pc(r['inn'], r['happens'])} of these" if tied else ''
        icons = ''.join(f'<svg class="mi" viewBox="0 0 80 60"><use href="#m-{l.lower() if l != "Hegs" else "hegs"}"/></svg>' for w, l in r['shots'])
        out += (f'<li><button type="button" class="rt" data-w="{",".join(r["win"])}" data-tied="{",".join(tied)}" data-sub="{html.escape(sub)}" aria-pressed="false">'
                f'<span class="rt-ic" aria-hidden="true">{icons}</span><span class="rt-t">{esc(words)}</span><span class="rt-n">{esc(lead)} · {esc(tail)}</span></button></li>')
    total = f"All routes: {n} in {odds_label(n)}"
    tot = sum(r['inn'] for r in rows)
    assert tot == OT[n]['n_playoff'] or n == 'Hegs', (n, tot)
    if n == 'Hegs': assert tot == OT['Hegs']['n_playoff'] == N
    return f'<ul class="routes">{out}</ul><p class="rt-all">{total}</p>'
CONST['gameWin'] = {w: pc(c) for w, c in GW.items()}
CONST['fence'] = FENCE

# ---------- trophy room ----------
def cup(fill, star=False):
    s = ('<svg class="tr-ico" viewBox="0 0 48 48" aria-hidden="true"><rect x="3" y="3" width="42" height="42" rx="6" fill="#7a4d24" stroke="#2a1f16" stroke-width="2"/>'
         '<rect x="7" y="7" width="34" height="34" rx="3" fill="#a8743a"/>'
         f'<path d="M16 13h16v7a8 8 0 0 1-16 0z" fill="{fill}" stroke="#2a1f16" stroke-width="1.8" stroke-linejoin="round"/>'
         '<path d="M16 15h-4.5a4.5 4.5 0 0 0 5 6.5M32 15h4.5a4.5 4.5 0 0 1-5 6.5" fill="none" stroke="#2a1f16" stroke-width="1.8" stroke-linecap="round"/>'
         f'<rect x="22" y="28" width="4" height="5" fill="{fill}" stroke="#2a1f16" stroke-width="1.5"/><rect x="16" y="33" width="16" height="5" rx="1.2" fill="{fill}" stroke="#2a1f16" stroke-width="1.6"/>')
    if star: s += '<path d="M24 14.5l1.6 3.3 3.6.5-2.6 2.5.6 3.5-3.2-1.7-3.2 1.7.6-3.5-2.6-2.5 3.6-.5z" fill="#fff6c8" stroke="#2a1f16" stroke-width="1" stroke-linejoin="round"/>'
    return s + '</svg>'
CLOSED = ('<svg class="tr-ico" viewBox="0 0 48 48" aria-hidden="true"><path d="M14 3l4 9M34 3l-4 9" stroke="#2a1f16" stroke-width="2" stroke-linecap="round"/>'
          '<rect x="3" y="11" width="42" height="28" rx="4" fill="#B3261E" stroke="#2a1f16" stroke-width="2"/><rect x="6.5" y="14.5" width="35" height="21" rx="2" fill="none" stroke="#fff" stroke-width="1.5" stroke-dasharray="3 2"/>'
          '<text x="24" y="30.5" text-anchor="middle" font-family="Staatliches,Impact,sans-serif" font-size="13" fill="#fff" letter-spacing=".5">CLOSED</text></svg>')
gap = round(PF13['Gorvel'] - PF13['Jack'], 2)
allplay = {}
for w in range(1, WEEK + 1):
    sc = {NICK[t['roster_id']]: t['points'] for t in matchups(w)}
    for a, s in sc.items():
        r = allplay.setdefault(a, [0, 0])
        for b, s2 in sc.items():
            if a != b: r[0 if s > s2 else 1] += 1 if s != s2 else 0
pf_rank = sorted(PF13, key=lambda k: -PF13[k]).index('Dano') + 1
assert pf_rank == 9
TROPHY = [
  ('Gorvel', 'BYE CLINCHED', cup('#FFC629', True), "Beat Jack in Week 14 and the 1 seed is Gorvel's."),
  ('Jack', 'BYE CLINCHED', cup('#FFC629', True), f"Beat Gorvel by more than {gap:.2f} and the 1 seed is Jack's. After 13 weeks they are {gap:.2f} points apart: Gorvel {PF['Gorvel']}, Jack {PF['Jack']}."),
  ('Tom', 'IN', cup('#D9DEE3'), f"Tom is the 3 seed in {OT['Tom']['positions'][2]}% of the simulations. Dano gets it by beating Hegs on a day Tom loses to Conor, or by matching Tom's result and outscoring Tom by more than 193.68."),
  ('Dano', 'IN', cup('#D9DEE3'), f"In, with the ninth-most points in the league ({PF['Dano']}) and an all-play record of {allplay['Dano'][0]}-{allplay['Dano'][1]}."),
]
for n, lab, ico, txt in TROPHY: assert EX['playoff'][n]['clinched']
assert EX['bye']['Gorvel']['clinched'] and EX['bye']['Jack']['clinched'] and not EX['bye']['Tom']['clinched'] and not EX['bye']['Dano']['clinched']
assert EX['playoff']['Ian']['eliminated'] and EX['last']['Ian']['clinched_last_outright']
def trow(n, lab, ico, txt, out=False):
    return (f'<div class="tr-row">{ico}<div><h3 class="tr-title{" out" if out else ""}">{n.upper()} · {REC[n]} · {lab}</h3>'
            f'<p class="tr-text">{esc(txt)}</p></div></div>')
trophy_html = '<div class="tr-list">' + ''.join(trow(*t) for t in TROPHY) + '</div>'
trophy_html += '<h3 class="tr-sub">OUT OF SEASON</h3><div class="tr-list">' + trow('Ian', 'OUT', CLOSED, "Eliminated, and last place is clinched: with one week left, nobody can finish below Ian.", out=True) + '</div>'

# ---------- hunter cards ----------
cards_html = ''
for n in HUNTERS:
    c = CARDS[n]; t = OT[n]
    lab = odds_label(n)
    width = 100.0 if lab == '>99.9%' else round(100 * t['n_playoff'] / N, 2)
    line = f"Week 14 v {OPP[n]}: win {cond_label(n, True)}, lose {cond_label(n, False)} · After Week 12: {after12(n)}"
    team = team_name(RID[n])
    seed = '5 SEED' if n == 'Hegs' else '6 SEED'
    cards_html += f'''<article class="hcard sc" id="card-{n.lower()}" data-nick="{n}" data-ph="idle">
<p class="kick">{c['kick']}</p>
<h3 class="hl">{c['head']}</h3>
<div class="scene">
{scenes[n]}
<div class="ov" aria-hidden="true"></div>
</div>
<div class="pbar"><div class="dots" aria-hidden="true"></div><button type="button" class="replay">REPLAY</button></div>
<p class="cap"><b class="cap-t"></b><span class="cap-o"></span></p>
<h4 class="lab">HOW {n.upper()} GETS IN</h4>
{route_html(n)}
<p class="mgr">{n} <span>· {esc(team)} · {REC[n]} · {PF[n]} PF</span></p>
<div class="gl-track"><span class="gl-rail"><span class="gl-bar" style="width:{width:.2f}%"></span></span><span class="gl-val">{lab}</span></div>
<p class="gl-sub">{esc(line)}</p>
<h4 class="lab">WHAT IT TAKES</h4>
<p class="txt">{esc(c['takes'])}</p>
<h4 class="lab">LAST WEEK</h4>
<p class="txt">{esc(c['last'])}</p>
<div class="stamp" aria-hidden="true"></div>
</article>
'''

# ---------- page ----------
BALL = '<svg class="ball-marker" aria-hidden="true" viewBox="0 0 48 48"><use href="#ball"></use></svg>'
RUNSVG = '<svg viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="13" fill="none" stroke="currentColor" stroke-width="3"/><circle cx="16" cy="16" r="3" fill="currentColor"/><path d="M16 1v7M16 24v7M1 16h7M24 16h7" stroke="currentColor" stroke-width="3" stroke-linecap="round"/></svg>'
DESC = "Five teams, two playoff places, one week left: " + ', '.join(f"{n} {odds_label(n)}" for n in HUNTERS) + '.'
page = read('template.html')
rep = {
  '@@CSS@@': read('style.css') + '\n' + scene_css, '@@MASCOTS@@': MASCOTS, '@@HOW2@@': esc(HOW2),
  '@@DESC@@': html.escape(DESC, quote=True),
  '@@HERO_INTRO@@': esc(HERO_INTRO), '@@RUN_NOTE@@': esc(RUN_NOTE), '@@HOW@@': esc(HOW),
  '@@TROPHY@@': trophy_html, '@@CARDS@@': cards_html, '@@BALL@@': BALL, '@@RUNSVG@@': RUNSVG,
  '@@CONST@@': json.dumps(CONST, indent=1, ensure_ascii=False),
  '@@MODEL@@': read('model.js'), '@@APP@@': read('app.js'),
}
for k, v in rep.items(): page = page.replace(k, v)
assert '@@' not in page.replace('@@BURST', ''), re.findall(r'@@\w+@@', page)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, 'w', encoding='utf-8').write(page)
print('wrote', OUT, len(page), 'bytes;', DESC)
