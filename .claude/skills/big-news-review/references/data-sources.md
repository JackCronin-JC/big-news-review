# Data sources

Everything comes from two public APIs, with no keys. `scripts/fetch_data.py` holds the exact
URLs and writes each file to `BNR_DATA` (default `.bnr/data`) under the name the scripts expect.

## Files

| File | Source | Used for |
| --- | --- | --- |
| `league.json` | Sleeper `/league/{id}` | settings, `roster_positions`, `scoring_settings` |
| `users.json` | Sleeper `/league/{id}/users` | team names (`metadata.team_name`), display names |
| `rosters.json` | Sleeper `/league/{id}/rosters` | current rosters; season W/PF/PA, valid only before week N+1 has points |
| `state.json` | Sleeper `/state/nfl` | `display_week`, the latest week to cover |
| `players.json` | Sleeper `/players/nfl` | names, positions, NFL teams, injury status and body part. Large: fetch it once per build. |
| `m{w}.json` | Sleeper `/league/{id}/matchups/{w}` | starters, players, `players_points`, points, `matchup_id`. Future weeks give the remaining schedule. |
| `tx{w}.json` | Sleeper `/league/{id}/transactions/{w}` | adds, drops, waivers, trades, with millisecond timestamps |
| `stats{w}.json` | Sleeper weekly stats | stat lines for captions; points for players on no roster |
| `espn{w}.json` | ESPN scoreboard, `seasontype=2&week={w}&dates=2026` | kickoff times, NFL results, home and away |

## Traps

- **Next week leaks in.** Week N+1's Thursday game is already in rosters, matchups, injuries and
  transactions. Compute from `m1..mN` and leave that game out.
- **Waivers are filed a leg early.** Wednesday-morning waivers sit in the previous leg's `tx`
  file. Load every `tx` file, sort by `status_updated`, and match by date.
- **Dropped players.** Dropped before their game: no matchup has them, so score `stats{w}.json`
  with `scoring_settings`, after confirming that formula reproduces every rostered player's
  matchup points (142 of 142 in Week 4). Dropped after their game locked: they stay in that
  week's matchup `players`, with points.
- **Duplicate names.** DeVonta Smith (WR) and a cornerback; two Antonio Williams. Look players
  up through roster membership, or assert that a name lookup returns exactly one player at a
  fantasy position (`pid_of()` in the templates does this).
- **Team abbreviations.** ESPN `WSH` and `LA` are Sleeper `WAS` and `LAR` (`ESPN2SLEEPER` in
  `common.py`).
- **Defences** have team abbreviations as player ids, not digits.
- **Rounding.** Sleeper gives points to two decimals; round sums with `round(x, 2)` before
  comparing or printing, or 0.1 + 0.2 shows up on the page.
- **Season totals.** Sleeper's `rosters.json` totals include any points already scored in week
  N+1. After the Thursday game, compute the table from the matchups instead.
