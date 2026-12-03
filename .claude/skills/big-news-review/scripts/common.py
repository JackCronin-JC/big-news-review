"""Shared loaders for the Big News Review build. Data: $BNR_DATA, else <cwd>/.bnr/data. Week: $BNR_WEEK (required)."""
import json, os
from datetime import datetime, timezone

D = os.environ.get('BNR_DATA') or os.path.join(os.getcwd(), '.bnr', 'data')
if not os.environ.get('BNR_WEEK'):
    raise SystemExit('BNR_WEEK is not set: export the week being built, e.g. BNR_WEEK=12')
WEEK = int(os.environ['BNR_WEEK'])

def load(name):
    with open(os.path.join(D, name)) as f:
        return json.load(f)

LEAGUE = load('league.json')
SCORING = LEAGUE['scoring_settings']
PLAYERS = load('players.json')
USERS = {u['user_id']: u for u in load('users.json')}
ROSTERS = {r['roster_id']: r for r in load('rosters.json')}

NICK = {1: 'Jack', 2: 'Gorvel', 3: 'Ian', 4: 'Hegs', 5: 'Scody', 6: 'Conor',
        7: 'Dano', 8: 'Dara', 9: 'Tom', 10: 'Jake'}

def team_name(rid):
    u = USERS.get(ROSTERS[rid]['owner_id'], {})
    t = ((u.get('metadata') or {}).get('team_name') or '').strip()
    return t or u.get('display_name')

def owner(rid):
    return USERS.get(ROSTERS[rid]['owner_id'], {}).get('display_name')

def matchups(w):
    return load(f'm{w}.json')

def pairs(w):
    out = {}
    for t in matchups(w):
        out.setdefault(t['matchup_id'], []).append(t)
    return list(out.values())

def txs():
    out = []
    for w in range(1, WEEK + 2):
        for t in load(f'tx{w}.json'):
            t['_leg'] = w
            out.append(t)
    out.sort(key=lambda t: t['status_updated'])
    return out

def pname(pid):
    p = PLAYERS.get(pid)
    if not p:
        return pid
    if p.get('position') == 'DEF':
        return f"{p.get('first_name')} {p.get('last_name')}"
    return p.get('full_name') or f"{p.get('first_name')} {p.get('last_name')}"

def ppos(pid):
    p = PLAYERS.get(pid) or {}
    return p.get('position') or ('DEF' if not pid.isdigit() else '?')

def pteam(pid):
    p = PLAYERS.get(pid) or {}
    return p.get('team') or (pid if not pid.isdigit() else '')

def score(stats):
    return round(sum(v * SCORING[k] for k, v in stats.items() if k in SCORING), 2)

def ts(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc)

# ESPN abbreviations that differ from Sleeper's
ESPN2SLEEPER = {'WSH': 'WAS', 'LA': 'LAR'}

def kickoffs(w):
    """team abbreviation -> (kickoff datetime, opponent, own score, opp score, home/away)"""
    e = load(f'espn{w}.json')
    out = {}
    for ev in e['events']:
        c = ev['competitions'][0]
        ko = datetime.strptime(ev['date'], '%Y-%m-%dT%H:%MZ').replace(tzinfo=timezone.utc)
        cs = c['competitors']
        for a, b in ((cs[0], cs[1]), (cs[1], cs[0])):
            ta = ESPN2SLEEPER.get(a['team']['abbreviation'], a['team']['abbreviation'])
            tb = ESPN2SLEEPER.get(b['team']['abbreviation'], b['team']['abbreviation'])
            out[ta] = dict(ko=ko, opp=tb, pts=int(a.get('score') or 0), opp_pts=int(b.get('score') or 0),
                           home=a.get('homeAway') == 'home', status=c['status']['type']['name'])
    return out
