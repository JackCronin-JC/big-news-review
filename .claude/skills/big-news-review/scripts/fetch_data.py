"""Download the raw Sleeper and ESPN data every Big News Review script reads, into $BNR_DATA.

usage: BNR_WEEK=12 [BNR_DATA=dir] python3 fetch_data.py

Data location: $BNR_DATA, else <cwd>/.bnr/data. Week: $BNR_WEEK (required).
Writes league.json users.json rosters.json state.json players.json,
m1..m17.json (matchups), tx1..tx{WEEK+1}.json (transactions), stats1..stats{WEEK}.json,
espn1..espn{WEEK+1}.json. Standard library only. Any failed request stops the run.
"""
import json, os, sys, time, urllib.request

LEAGUE_ID = '1389724530838114304'
SEASON = '2026'
SLEEPER = 'https://api.sleeper.app/v1'
ESPN = 'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard?seasontype=2&week={w}&dates=' + SEASON

if not os.environ.get('BNR_WEEK'):
    raise SystemExit('BNR_WEEK is not set: export the week being built, e.g. BNR_WEEK=12')
WEEK = int(os.environ['BNR_WEEK'])
D = os.environ.get('BNR_DATA') or os.path.join(os.getcwd(), '.bnr', 'data')
os.makedirs(D, exist_ok=True)


def get(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'big-news-review'})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.loads(r.read().decode('utf-8'))
        except Exception as e:
            if i == tries - 1:
                raise SystemExit(f'FAILED {url}: {e}')
            time.sleep(2 * (i + 1))


def save(name, url):
    data = get(url)
    with open(os.path.join(D, name), 'w', encoding='utf-8') as f:
        json.dump(data, f)
    print(f'{name:16} {len(json.dumps(data)):>9} bytes  {url}')


L = f'{SLEEPER}/league/{LEAGUE_ID}'
save('league.json', L)
save('users.json', f'{L}/users')
save('rosters.json', f'{L}/rosters')
save('state.json', f'{SLEEPER}/state/nfl')
save('players.json', f'{SLEEPER}/players/nfl')
for w in range(1, 18):
    save(f'm{w}.json', f'{L}/matchups/{w}')
for w in range(1, WEEK + 2):
    save(f'tx{w}.json', f'{L}/transactions/{w}')
for w in range(1, WEEK + 1):
    save(f'stats{w}.json', f'{SLEEPER}/stats/nfl/regular/{SEASON}/{w}')
for w in range(1, WEEK + 2):
    save(f'espn{w}.json', ESPN.format(w=w))
print('done:', D)
