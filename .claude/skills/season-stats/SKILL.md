---
name: season-stats
description: Rebuild and check the season stats dashboard on the Big News Review's All Weeks page (index.html). It covers the heat table of every score, the luck table, points left on the bench, points by position, the table week by week, boom or bust, the waiver wire, and the full numbers table, all computed from Sleeper matchups and transactions. Use every week alongside the weekly page, and whenever the editor asks about the stats page, the dashboard, season stats, luck, all-play, "the season so far", or wants a stats card added or changed.
---

# Season stats: the All Weeks dashboard

The top of `index.html` is a season dashboard: six headline numbers and eight cards, rebuilt from
raw data every week. It sits between `<!-- dashboard:start -->` and `<!-- dashboard:end -->`.
`build_dashboard.py` owns that block, and also the jump links in the page's hero ("READ WEEK N →",
"THE SEASON SO FAR ↓"). The week cards below the block belong to the weekly page.

Everything on it is computed from the matchups, rosters and transaction log, never read off
Sleeper's running totals. That way it stays true for weeks that had no page.

## Rebuild

From the repo root, with `BNR_WEEK=N` exported and the week's data already fetched
(`fetch_data.py` from the `big-news-review` skill). `SC=.claude/skills/big-news-review/scripts`,
`ST=.claude/skills/season-stats/scripts`.

```bash
python3 $SC/bench_all.py $BNR_DATA .bnr/bench.json
python3 $ST/season_metrics.py $BNR_DATA .bnr/bench.json .bnr/season_metrics.json
python3 $ST/build_dashboard.py .bnr/season_metrics.json .
python3 $ST/check_dashboard.py $BNR_DATA .bnr/bench.json .
bash $SC/shoot.sh . index.html .bnr/shots
```

`season_metrics.py` and `check_dashboard.py` take an optional last argument, the week to run to;
it defaults to `BNR_WEEK`.

1. `check_dashboard.py` must pass. It compares W, PF and PA with Sleeper's own totals in
   `rosters.json`, which are only right before the next week has points. If it fails after a
   Thursday game, confirm the difference is exactly the Thursday points.
2. Look at the screenshots at 390 px and 360 px. Wide tables scroll inside their card; the page
   itself must not scroll sideways.
3. Have the `bnr-fact-checker` agent read the generated sentences. They are written by code, and
   code goes stale: a tie, or a line that was true in Week 6, is the usual fault.
4. Re-running the build on its own output must change nothing (`cmp` before and after). It once
   added a blank line on every run.

## Changing the dashboard

- Numbers live in `season_metrics.py`, and HTML, CSS and sentences live in
  `build_dashboard.py`. Don't hand-edit `index.html` inside the markers: the next rebuild
  overwrites it.
- Read `references/dashboard-format.md` first: the cards, how each is computed, and the colour
  and interaction rules.
- A new card follows the site's chart style: plain bars from zero, labelled values, tooltips on
  hover, tap and focus, and colours that pass the dataviz checks. Use the dataviz skill when one
  is available. The site's brand turf and pigskin colours fail the contrast checks for data.
- Add a phrase check to `check_dashboard.py` for every new sentence or figure, and confirm it
  fails when the figure is changed.

## References

- `references/dashboard-format.md`: the frame, the headline numbers, the eight cards, colour
  and interaction, generated sentences, the check.
