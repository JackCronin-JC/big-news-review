# Season stats page format

The dashboard at the top of `index.html` (the All Weeks page), as published after Week 12.
`build_dashboard.py` regenerates everything between `<!-- dashboard:start -->` and
`<!-- dashboard:end -->`. Don't hand-edit inside the markers: the next rebuild overwrites it.
Change the builder instead. The week cards below the markers belong to the weekly page.

## Contents

1. Frame
2. The headline numbers
3. The cards
4. Colour and interaction
5. Generated sentences
6. The check

## 1. Frame

```text
<section class="dash" id="season">
  h2.sec-head   THE SEASON SO FAR
  p.dash-lede   "After Week N. Everything here is computed from the weekly matchups, the rosters
                 and the transaction log, not read off Sleeper's running totals. Hover, tap or
                 tab onto any bar or square for its numbers."
  div.kpis      six headline numbers
  div.dcard x8  one card each: h3.dc-title, p.dc-sub (what it shows and how to read it),
                the chart, optional p.dc-note (one generated sentence)
```

Every week counts, including weeks that had no page (7, 10 and 11 are columns like any other).

## 2. The headline numbers (`.kpis`)

Highest score, Lowest score, Biggest win, Closest game, Best game by a player, Left on benches.
Each shows the number, the label, and who and when ("Gorvel, Week 5").

## 3. The cards

| Card | What it shows | How it's computed |
| --- | --- | --- |
| Every score, every week | Heat table, team by week: darker green for more points, underlined when they won; record and PF columns | matchups |
| The luck table | Actual wins minus expected wins, as diverging bars about a centre line; row label "Name W-L · all-play X-Y" | expected wins = all-play wins / 9, where all-play is the record against every other team every week |
| Left on the bench | Season total of best legal lineup minus points started; the count of perfect lineups (weeks with nothing left) | `bench_all.json` from `bench_all.py`, with the same startability rule as the weekly bench chart |
| Where the points come from | Stacked bars of starters' points by position (QB, RB, WR, TE, K, DEF); bar length is PF; a data table alternative | matchups: starters and `players_points` |
| The table, week by week | Bump chart of league position after each week, 1st at the top; the sub names the biggest climber and faller | standings after each week: wins, then PF |
| Boom or bust | Range from worst week to best week, sorted by the swing | matchups |
| The waiver wire | Players signed off waivers or free agency since the draft, with trade counts beside the name | every `tx` file |
| The numbers | One table with every figure: Team, Rec, PF, PA, All-play, Luck, Left on bench, Perfect, Signed, Trades, Position by week, Streak | all of the above |

## 4. Colour and interaction

- The colours were checked with the dataviz method:
  - positions use the reference categorical slots 1 to 6;
  - luck uses blue for luckier and red for unluckier;
  - single series use `#008300`.
- The site's turf and pigskin brand colours fail the contrast band checks, so keep them out of
  the data marks.
- Every bar and heat cell has a tooltip (`.dtip`) that opens on hover, tap and keyboard focus
  (`tabindex`), and charts carry `role="img"` with a text label. One small script inside the
  block drives the tooltips.
- On phones, wide tables sit in `.scroll`. Check at 390 px and 360 px that the page itself
  never scrolls sideways.

## 5. Generated sentences

The `dc-sub` and `dc-note` sentences are written by the builder from the data, so they have to
hold for any week:

- Ties name everyone: "Dara and Jack have signed 18 each", not "Dara has signed 18". A tie
  between those two in Week 6 broke the old wording.
- A sentence that was true in one week ("the unluckiest team is also the best all-play team",
  "Dano has signed nobody") has to be computed each time, or dropped.
- Names or "they", never gendered pronouns.

## 6. The check (`check_dashboard.py`)

It rebuilds the figures independently and compares W, PF and PA with Sleeper's own season
totals in `rosters.json`. Those totals are only valid before week N+1 has points, so:

- fetch `rosters.json` before the next Thursday game, or
- if the check fails after the Thursday game, confirm the difference is exactly the Thursday
  points before trusting the dashboard.
