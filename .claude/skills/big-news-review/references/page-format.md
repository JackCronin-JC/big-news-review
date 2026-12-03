# Weekly page format

The anatomy of `week-N/index.html`, as published for Week 12. The head (meta, CSS, fonts) and
the SVG sprite come from the previous published page. The body is a hand-written `bodyN.html`
with generated blocks spliced in by `build_wN.py`.

## Contents

1. Head and sprite
2. Hero
3. Sections, in order
4. Footer
5. Links between pages
6. The All Weeks card
7. Phone layout

## 1. Head and sprite

- `<title>Big News Review — Week N</title>`, plus `og:title`, `description` and
  `og:description`. The description is one sentence listing the week's headline figures.
- The build asserts that no text from the source week is left in the head.
- **The source-page trap.** Week N-1 already carries Week N's chip and forward footer link
  once Week N exists. Before copying a published page as the source, save a pristine copy from
  before those links were added (`w9_pristine.html` for Week 12), or strip them first. Otherwise
  the new page gets two chips for its own week.

## 2. Hero

```text
<header class="hero">   week-nav chips (one per published week, current one aria-current="page")
  hero-meta             "Dont tell your motha · Week N · 2026 Season · 10-Team PPR"
  <h1>                  the headline: a pun, in caps ("X GON' GIBBS IT TO TOM")
  hero-intro            one paragraph: the week in six or seven punchlines, every figure exact
  statstrip             four stattiles: stat-num / STAT-LABEL in caps / stat-sub, one line
```

The four stat tiles and the four figures on the All Weeks card are the same four facts.

## 3. Sections, in order

| id | Heading | What it holds |
| --- | --- | --- |
| `stars` | THE TEAM SHEET | One `star-row` per position (QB1, RB1, ...): the week's best started player there. Badge, player, `NFL team · fantasy team`, a caps `star-hl` pun, a caption with the stat line and the game result, "Started by ...", and a points pill. |
| `stories` | THE BIG STORIES | `story-block`s, each with a caps title (a pun), the manager, a caption and optional `fig-tile`s. A skipped week's results go in the last block (see standing-sections.md, "Lost episodes"). |
| `deal` | TRADE TALK | Standing. See standing-sections.md. |
| `glory` | ROAD TO GLORY | Standing during the regular season. See standing-sections.md. |
| `results` | THE RESULTS | Generated: every matchup, home and away, scores, win and loss marks. Shares a two-column row with `table`. |
| `table` | THE TABLE | Generated standings: record, points for, points against. |
| `yards` | WHAT THE BENCH COST | Generated bench chart. See standing-sections.md. |
| `injuries` | THE MEDICAL BAY | One `inj-row` per notable injury on a fantasy roster: player, team and status, an injury chip and a one-line quip. Week N only: leave out the next Thursday game. |
| `extra` | ALSO THIS WEEK | Short side notes: the smaller jokes, records and oddities. |
| `zone` | THE BIG NEWS ZONE | The video (`playsinline`, poster, captions track) and a download link for the MP4. The intro says what it covers and how long it runs, and that Bot Hanson is the Big News Zone's AI anchor: "a robot, not a real broadcaster, and every number it says is one from this page". |

Sections after `stars` use `class="wrap" style="scroll-margin-top:72px;"` so anchor links clear
the sticky nav.

Writing each block:

- Titles and headlines are puns, in caps. Captions are short, and every figure has two decimals
  where Sleeper does (53.20, not 53.2).
- A story earns its place with a number: a margin, a points total, a streak, a bench cost.
- When the editor names features in the request ("trade talk", "a playoff piece", "funnier"),
  each one gets visible space on the page.

## 4. Footer

```text
<footer class="foot">
  foot-intro   "Week N+1 next." then one line of advice per manager, in the page's voice,
               ending "Everyone else: don't tell your motha."
  foot-nav     "← WEEK <previous>"   "ALL WEEKS"   (and later "WEEK <next> →")
  foot-meta    "Compiled from the Sleeper API · League 1389724530838114304 · Week N, 2026 season"
  top-btn
```

## 5. Links between pages

When Week N is published:

- Every week page, old and new, gets a `WEEK N` chip in its `week-nav`. On its own page the new
  chip carries `aria-current="page"`.
- The previous latest page's `foot-nav` gains `WEEK N →` before `ALL WEEKS`.
- Skipped weeks get no chip and no link: the chips go straight from 9 to 12.
- The claims checker asserts one chip per published week on every page, and an unbroken
  footer chain.

## 6. The All Weeks card

At the top of `<section class="weeks">` in `index.html`:

```html
<a class="week-card latest" href="week-N/">
<span class="week-tag">LATEST</span>
<div class="week-no">Week N</div>
<h3 class="week-head">Headline in sentence case</h3>
<p class="week-sub">One paragraph: the stories and the features on the page.</p>
<div class="week-figs"> four week-fig blocks: fig-num + FIG-LABEL, the hero's four facts </div>
<span class="read">READ WEEK N →</span>
</a>
```

The previous card loses `latest` and its `LATEST` tag. The season dashboard above the cards is
the `season-stats` skill's job.

## 7. Phone layout

- Readers are on phones, so design for 390 px first, and check 360 px too.
- A table wider than four columns wraps badly at 390 px. Stack it as one block per row instead,
  as the Trade Talk ledger does, or wrap it in `.scroll`.
- `.bc-weeks` has fixed 76 px slots. Five or more weeks overflow a phone: use the `.five`
  modifier.
- Charts are plain: bars from zero, labelled values, nothing the reader has to decode.
