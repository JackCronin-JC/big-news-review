---
name: big-news-review
description: Write, build, check and publish the weekly Big News Review page for the Sleeper league "Dont tell your motha". Fetches the week from Sleeper and ESPN, computes the facts, writes the roast, and generates the results, table, bench chart, Trade Talk, Road to Glory and lost episodes. Then it adds the week chip, footer link and All Weeks card, runs the claims checker, and pushes. Use whenever the editor asks for "this week's review", "the newsletter", "week N", "the big news review", a league recap, or a change to a published week page, even when the request only lists features ("video, trade talk, a playoff piece, funnier than usual").
---

# Big News Review: the weekly page

One page per week, `week-N/index.html`: a roast of the league's week where every joke stands on a
number from the raw data. Ten managers read it on their phones and check the numbers against
their own memories. A good page is funny, specific, and has nothing in it that anyone can prove
wrong.

The rules in `.claude/rules/` apply to every step. Claude Code loads them with the project; if
they aren't in context, read them first. `numbers-and-claims.md` matters most: every rule in it
is a mistake the page has already made once.

## Workflow

Run everything from the repo root. `export BNR_WEEK=N` first; the scripts refuse to run without
it. `BNR_DATA` defaults to `.bnr/data`. `SC=.claude/skills/big-news-review/scripts`.

### 1. Read the request

List every feature the editor names and give each one visible space on the page. Requests are
often dictated, so read mishearings for what was meant, and say in the reply when a reading is a
guess. Trade Talk, Road to Glory, the bench chart and the video are standing sections: they are
in unless the request drops one.

### 2. Pick the week

Take Sleeper's `display_week` (`state.json`) and compare it with the newest `week-*/` folder on
the site. Weeks in between had no page. They become a lost episode block on this page, and they
get no chip.

### 3. Data and facts

Hand this step to the `bnr-data-analyst` agent, or run it directly:

```bash
python3 $SC/fetch_data.py              # raw JSON into $BNR_DATA
python3 $SC/analyse.py                  # facts{N}.json; repeat with a week number for each skipped week
python3 $SC/season.py                   # season{N}.json (also re-checks published figures; any DIFF is a problem)
python3 $SC/road_to_glory.py            # odds{N}.json: 100,000 seeded simulations
python3 $SC/glory_exact.py              # exact{N}.json: clinched and eliminated, by enumeration
python3 $SC/bench_all.py $BNR_DATA .bnr/bench.json   # best legal lineups, every team and week
```

`bench_all.py` has to reproduce the bench totals already published for earlier weeks. If it
doesn't, stop: the startability rule or the data is wrong. `LAST = 14` in the two glory scripts
is the last regular-season week.

### 4. Set up the week's build folder

The week-specific code lives in the newest `templates/week-*/` folder, which is the last
published week's actual build. Copy it to `.bnr/week-N/` and rename the files `bodyN.html`,
`build_wN.py` and `check_wN_claims.py`. Then update the data file names they load (`facts12` to
`factsN` and so on).

The build takes its head, CSS and SVG sprite from the previous published page. Save that page to
`$BNR_DATA/w<prev>_pristine.html` before anything adds the new week's chip to it, and point the
build at it. Reading the page after the chip is added gives the new page two chips for its own
week.

### 5. Write the copy

Write `bodyN.html`: the hero, the team sheet, the stories, the standing sections and the footer,
with `{{PLACEHOLDERS}}` where `build_wN.py` generates blocks from data. Read
`references/page-format.md` for the anatomy and `references/standing-sections.md` for Trade Talk,
Road to Glory, the bench chart and lost episodes. As you write each claim, add its `claim()`,
`swap()` or assert to `check_wN_claims.py`, so the checker and the page grow together.

### 6. Build the page and its links

```bash
PYTHONPATH=$SC python3 .bnr/week-N/build_wN.py . "<the zone section intro>"
```

This writes `week-N/index.html`. Then link it in (`references/page-format.md`, sections 5 and 6):

- a `WEEK N` chip on every week page;
- `WEEK N →` in the previous page's footer;
- the new card at the top of the All Weeks list in `index.html`, with `LATEST` moved off the old
  card.

### 7. The stats page

Run the `season-stats` skill. The dashboard on `index.html` is rebuilt every week.

### 8. The video

Hand the `big-news-zone` skill to the `bnr-video-producer` agent once the copy is final. When
its length is known, re-run step 6 with the final zone intro (what it covers and how long it
runs).

In the last regular-season week, while teams are still in the hunt, also build the In the Hunt
page with the `in-the-hunt` skill and link it from the week page and `index.html`.

### 9. Check

Follow `references/checks.md`:

```bash
PYTHONPATH=$SC python3 .bnr/week-N/check_wN_claims.py .     # must pass
# mutation: copy the site to a fresh folder, change one visible number, run again: must fail
bash $SC/shoot.sh . week-N/index.html .bnr/shots            # 390 and 360 px, no overflow
```

Then run the `bnr-fact-checker` agent for an independent read. Fix what it finds, add a
`claim()` for each fix, and re-run.

### 10. Publish and keep the kit current

Follow `.claude/rules/publishing.md`: when every gate passes, commit, push, and tell the editor
what went live with the URL. Then:

- Save this week's `bodyN.html`, `build_wN.py` and `check_wN_claims.py` as
  `templates/week-N/`, and delete the older template folder. Next week starts from this build,
  not from a description of it.
- When the editor corrected something this week, add the lesson to the rule or reference it
  belongs in, so it isn't learned twice.

## Scripts

| Script | Run | Reads | Writes |
| --- | --- | --- | --- |
| `fetch_data.py` | `python3 $SC/fetch_data.py` | Sleeper, ESPN | `$BNR_DATA/*.json` |
| `common.py` | imported | `$BNR_DATA` | loaders, `NICK`, kickoffs, scoring |
| `analyse.py` | `python3 $SC/analyse.py [w]` | matchups, tx, stats, ESPN | `facts{w}.json` |
| `season.py` | `python3 $SC/season.py` | all weeks | `season{N}.json` |
| `road_to_glory.py` | `python3 $SC/road_to_glory.py` | matchups, schedule | `odds{N}.json` |
| `glory_exact.py` | `python3 $SC/glory_exact.py` | matchups, schedule | `exact{N}.json` |
| `bench_all.py` | `python3 $SC/bench_all.py $BNR_DATA <out.json>` | matchups, tx, ESPN | best lineups per team and week |
| `shoot.sh` | `bash $SC/shoot.sh <site> <page> <outdir>` | built page | `phone-390.png`, `phone-360.png`, overflow report |
| `templates/week-*/build_w*.py` | `PYTHONPATH=$SC python3 ... <site> "<zone intro>"` | body, facts, season, odds, exact, previous page | `week-N/index.html` |
| `templates/week-*/check_w*_claims.py` | `PYTHONPATH=$SC python3 ... <site>` | built pages, raw data | pass or fail with the missing claims |

## References

- `references/page-format.md`: page anatomy, sections in order, footer, chips and links, the
  All Weeks card, phone layout. Read before writing copy.
- `references/standing-sections.md`: Trade Talk, Road to Glory, the bench chart, lost episodes,
  and what was retired. Read before touching any of them.
- `references/data-sources.md`: every data file, its endpoint and its traps. Read when a number
  looks wrong.
- `references/checks.md`: the claims checker, the mutation test, the fact-checker agent,
  phone screenshots. Read before publishing.
- `references/league.md`: settings, managers and nicknames, the trades so far.
