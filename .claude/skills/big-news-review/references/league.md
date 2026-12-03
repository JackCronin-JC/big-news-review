# The league

*Dont tell your motha*: Sleeper league `1389724530838114304`, 2026 season.

## Settings (from `league.json`)

| Setting | Value |
| --- | --- |
| Teams | 10 |
| Scoring | PPR: 1 per reception, 0.04 per passing yard, 4 per passing TD, 0.1 per rushing or receiving yard, -2 per interception or lost fumble (full table in `scoring_settings`) |
| Starters | QB, RB, RB, WR, WR, TE, WRRB_FLEX (WR/RB only), K, DEF; 6 bench |
| Trade deadline | Week 11 |
| Playoffs | 6 teams from Week 15; top 2 get a bye; ties broken on points for |
| Keepers | `max_keepers` 1 |

Read the settings from `league.json` when a page depends on them; this table is a summary.

## Managers

`NICK` in `scripts/common.py` holds this mapping. Team names come from Sleeper at build time
(`team_name()`), because managers rename their teams.

| Roster | Nickname | Team name at Week 12 | Notes |
| --- | --- | --- | --- |
| 1 | Jack | KansasKeefKings | |
| 2 | Gorvel | 2001 New York Jets | |
| 3 | Ian | RipSirNicolasChubb | "Half Chubb" in a request meant Ian's team (a reading, not confirmed) |
| 4 | Hegs | TheHegs | Possessive is "Hegs's" |
| 5 | Scody | Lombardeez Nutz | Said "S-Cody" in the video |
| 6 | Conor | The Dawg Pound Dropouts | |
| 7 | Dano | (no team name; Sleeper display name) | "DAN-oh" is a guess, unconfirmed |
| 8 | Dara | D'Andre Spliff | The editor calls this manager Dara, not "Spliff" |
| 9 | Tom | The Mighty Blues | |
| 10 | Jake | X Gon' Gibbs It To Ya | |

## Trades so far

| Week | Trade | Tracked in |
| --- | --- | --- |
| 5 | Jack ↔ Jake: Chase, LaPorta, Swift for Cook, Flowers | Trade Talk, Jack and Jake tracker |
| 7 | Gorvel ↔ Dara: Pickens for Evans | Trade Talk |
| 10 | Gorvel ↔ Tom: Lawrence for Charbonnet | Trade Talk, with Tom's quarterback choices |

Check this list against the transaction files every week (`type == "trade"`), then add new trades
here and to the Trade Talk ledger.
