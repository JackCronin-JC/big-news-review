"""Facts added after the independent fact-check, derived from raw data. Imported by both checkers.
facts(ok) calls ok(cond, msg) for each."""
import json, os
from datetime import datetime, timezone
from common import *

def facts(ok):
    RID = {v: k for k, v in NICK.items()}
    e14 = json.load(open(os.path.join(D, 'espn14.json')))
    playing14 = {x['team']['abbreviation'] for ev in e14['events'] for x in ev['competitions'][0]['competitors']}
    ok(len(e14['events']) == 15 and {'ARI', 'DAL'}.isdisjoint(playing14), 'Arizona and Dallas have a bye in Week 14')
    ros = {r['roster_id']: r for r in ROSTERS.values()} if isinstance(ROSTERS, dict) else {r['roster_id']: r for r in ROSTERS}
    def on(nick, name, team):
        ps = [p for p in ros[RID[nick]]['players'] if pname(p) == name]
        return len(ps) == 1 and PLAYERS[ps[0]].get('team') == team
    ok(on('Scody', 'Tyler Allgeier', 'ARI') and on('Scody', 'Trey McBride', 'ARI') and on('Hegs', 'Dak Prescott', 'DAL'), 'Allgeier and McBride (ARI) are Scody\'s, Prescott (DAL) is Hegs\'s')
    hq = sorted(pname(p) for p in ros[RID['Hegs']]['players'] if ppos(p) == 'QB')
    ok(hq == ['Dak Prescott', 'Lamar Jackson'], f"Hegs's quarterbacks are Prescott and Lamar ({hq})")
    # Iosivas: signed by Scody on Sunday afternoon before Cincinnati kicked off, started
    adds = []
    for w in range(1, 15):
        f = os.path.join(D, f'tx{w}.json')
        if os.path.exists(f):
            for t in json.load(open(f)):
                if t.get('status') == 'complete':
                    for p, r in (t.get('adds') or {}).items():
                        if pname(p) == 'Andrei Iosivas' and NICK.get(r) == 'Scody':
                            adds.append((t['status_updated'], p))
    ts, pid = max(adds)
    when = datetime.fromtimestamp(ts / 1000, timezone.utc)
    e13 = json.load(open(os.path.join(D, 'espn13.json')))
    cin = [ev['date'] for ev in e13['events'] if 'CIN' in {x['team']['abbreviation'] for x in ev['competitions'][0]['competitors']}][0]
    ko = datetime.fromisoformat(cin.replace('Z', '+00:00'))
    m13 = {t['roster_id']: t for t in matchups(13)}[RID['Scody']]
    ok(when.weekday() == 6 and 12 <= when.hour < 18 and when < ko and pid in m13['starters'] and abs(m13['players_points'][pid] - 7.5) < 0.005,
       f'Iosivas signed Sunday afternoon {when} before CIN kickoff {ko}, started, 7.50')
    # the 193.68 alternative route to the 3 seed
    pf = {NICK[r['roster_id']]: r['settings']['fpts'] + r['settings'].get('fpts_decimal', 0) / 100 for r in ros.values()}
    ok(round(pf['Tom'] - pf['Dano'], 2) == 193.68, f"Tom leads Dano by 193.68 on points ({pf['Tom'] - pf['Dano']:.2f})")
