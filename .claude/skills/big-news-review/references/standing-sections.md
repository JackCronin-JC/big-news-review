# Standing sections

These features return every week unless the editor says otherwise. Each one carries forward:
the new week adds a row, a bar or a block, and the older figures are recomputed from raw data,
not copied from the last page.

## Contents

1. Trade Talk (`#deal`)
2. Road to Glory (`#glory`)
3. The bench chart (`#yards`)
4. Lost episodes (inside `#stories`)
5. Retired: Nobody's team
6. In the Hunt (`in-the-hunt/`)

## 1. Trade Talk (`#deal`)

Every trade of the season, scored from the week it took effect, as the points each side's
players scored for their new team.

- **The ledger.** One stacked block per trade: who, what, the week, and points to date for each
  side. Don't use a four-column table, because it wraps badly at 390 px.
- **Jack and Jake tracker** (the Week 5 trade: Chase, LaPorta, Swift for Cook, Flowers): plain
  bars per side from zero, with Weeks 5 to 9 combined into one bar and then one bar per week, a
  since-the-deal total, a per-player table and verdict tiles. After Week 12, Jack led Jake on
  total 343.10 to 259.40, while Jake led per player.
- **Pickens for Evans** (Gorvel and Dara, Week 7).
- **Lawrence for Charbonnet** (Gorvel and Tom, Week 10), with a table of Tom's quarterback
  choices each week since.
- A running line on the trade machine: after Week 12, Gorvel was -126.24 on all three trades and
  8-0 since the first one.
- Count a player's points only in weeks they were on the receiving roster, and from the matchup
  data (`players_points`), not their NFL stat line.
- New trades come from the transaction files (`type == "trade"`). Add each to the ledger and to
  `references/league.md`. A big trade can earn its own tracker if the editor asks for one.
- Parody titles in the page's own voice are fine. Invented quotes from real people are not.

## 2. Road to Glory (`#glory`)

Playoff odds per team, from the regular season's real remaining schedule.

- `road_to_glory.py` runs 100,000 seeded simulations. Each team's weekly score is drawn from
  Normal(season mean shrunk three weeks towards the league mean, pooled sigma). Sleeper's
  `/matchups/{w}` for future weeks gives the pairings. The top 6 make the playoffs and the top 2
  get a bye, with ties broken on points for. It also stores conditional counts per team and
  result (`cond["13:Nick:W"]` = made, first, total).
- `glory_exact.py` enumerates all 2^games outcomes of the remaining games. That gives clinched
  and eliminated, and for each team whether they are in, maybe or out by their own number of
  wins.
- The lede says how many weeks and places are left, who has clinched or been eliminated, and that
  every "clinched", "in" and "out" was checked exactly against all 2^games outcomes (Week 12:
  1,024 ways the last ten games can go).
- Display: one plain bar per team from 0 to 100% on a grey rail, the value printed, the record,
  the odds on the last published page ("After Week 9: 1.8%"), and the next week's odds if they
  win or lose underneath. Tags: "in" or "out" only when the
  exact check guarantees it; otherwise ">99.9%" or "<0.1%" at the extremes, never "100.0%".
- "What each of you needs": one line per team in plain words, from the exact and conditional
  results. "The games that matter": next week's games with the biggest swings, each with a
  caps label ("THE KNOCKOUT: SCODY v CONOR") and the win and lose odds for both sides.
- Playoffs start in Week 15. What replaces this section during the playoffs is the editor's
  call: ask, don't invent.

## 3. The bench chart (`#yards`, WHAT THE BENCH COST)

The editor chose this format after rejecting a dumbbell chart (dots, rings, a target line and a
truncated axis) as "not a clear graph at all". Keep it plain.

- One card per manager. Each card has three horizontal bars from zero on one shared scale:
  - SCORED (green): what they scored;
  - BENCH (grey): everything their bench scored;
  - BEST (gold): their best possible legal lineup.
- The value goes at the end of each bar. Each card says "left X on the bench".
- Sort the cards by points left on the bench. When a loser's best lineup beats the winner's
  score, the card gets a red "would have beaten" flag naming the opponent.
- Close with a league-wide tile: one bar per week of total points left on benches, the current
  week highlighted (`now`).
- `bench_all.py` computes the best legal lineup for every team and week, from that week's ESPN
  kickoffs and every add. It must reproduce the published totals for earlier weeks; if it
  doesn't, the startability rule is wrong (see the rules).

## 4. Lost episodes (inside `#stories`)

When weeks went by without a page (Week 7; Weeks 10 and 11), the next page carries a block
titled "Week 7: The Lost Episode" or "Weeks 10 and 11: The Lost Episodes". It holds each skipped
week's results, its top scorers and the stories that still matter. Run `analyse.py` for each
skipped week. The chips skip those weeks.

## 5. Retired: Nobody's team

From Week 8 to Week 9 the page carried "Nobody": the best legal lineup of players on no roster
that week. The editor dropped it on 2026-12-03. Don't bring it back, and don't call back to it
unless asked.

## 6. In the Hunt (`in-the-hunt/`)

A standalone page the editor asked for after Week 13: every team still in the playoff hunt gets
an animated hunting scene matched to its odds (Week 13: Hegs on safari, Jake the bowhunter,
Conor's duck hunt, Scody's royal falconry, Dara in the ice age), plus the Trophy Room (clinched),
Out of Season (eliminated), and a RUN WEEK N+1 button that plays one draw of the Road to Glory
model in the browser and makes each hunter bag the quarry or lose it.

- Build: `templates/in-the-hunt/` (`src/` scenes, CSS and scripts; `build_hunt.py` generates the
  model constants from `odds{N}.json`; `check_hunt.py` re-derives every claim; `sim_check.js`
  runs the page's own model). `?demo=hit|miss|idle` freezes every scene for screenshots.
- Hunters are original cartoons with the manager's name on them. No real person's likeness: the
  editor asked for a bowhunter "like Joe Rogan" and got a generic camo bowhunter. No gore: a hit
  turns the quarry into a playoff ticket.
- The week page links to it from the nav and Road to Glory, and `index.html` carries a banner.
  Whether it returns after the regular season is the editor's call.
- Round two (same day, after the editor asked for "how each person would make it, who gets
  shot"): every card is a route player. Each manager has a mascot (Hegs lion, Jake buck, Conor
  duck, Scody hare, Dara mammoth, Tom bear, Ian warthog, Dano buffalo); in each game that matters
  the winner, in the card's costume, shoots the loser's mascot, then DOWN TO POINTS when needed,
  then IN or OUT. Cards loop their best route; the HOW X GETS IN rows play every route; RUN plays
  the simulated one. `paths.py` replays `road_to_glory.py`'s exact random stream to count routes.
