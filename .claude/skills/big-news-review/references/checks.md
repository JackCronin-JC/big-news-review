# Checks

What has to pass before a week goes live, and how to build each check. The rules in
`.claude/rules/publishing.md` list the gates. This file explains how to build and run them.

## Contents

1. The claims checker
2. The mutation test
3. Independent review
4. Phone screenshots and overflow
5. Anchors

## 1. The claims checker (`check_wN_claims.py`)

Copy `templates/week-13/check_w12_claims.py` and rewrite its asserts for the new page. It reads
the built page and the raw data, and for every number-bearing sentence it:

- **re-derives the figure** from the raw matchups, transactions and stats, never from
  `facts{N}.json` alone. The facts file came from the same code that wrote the prose, so it
  cannot catch that code's mistakes.
- **asserts the exact phrase is on the page** with `claim("...")`, so a figure changed in the
  copy without changing the data (or the reverse) fails. Week 13 had 409 phrase checks.
- **checks every swap** with `swap(w, team, started, benched)`. That asserts the benched player
  was on the roster in time, fits the slot (no tight end in the flex), and gives the stated
  delta.
- **checks every callback** to an earlier week against that week's data.
- **checks every superlative** ("the best quarterback score anyone started", "the most left on
  benches all season") against all weeks and all teams, at the same position.
- **checks the structure**: one chip per published week on every page, the new chip marked
  current, the footer chain unbroken, the head carrying no text from the source week, and the
  All Weeks card present with the hero's four figures.
- **scans for pronouns**: `\b(he|his|him|she|her)\b` on the visible text and the captions, with
  no trailing context in the pattern.

Run it against the built site: `python3 .bnr/week-N/check_wN_claims.py <site_dir>`, with
`scripts/` on `PYTHONPATH`.

## 2. The mutation test

A checker that passes everything proves nothing. Copy the built site to a fresh folder, change
one number inside a checked sentence (a score, a percentage, a bench total), and run the checker
on the copy. It has to exit non-zero and name the claim. For Week 12, changing 209.92 in
"benches held 209.92 points" produced `MISSING: benches held 209.92 points, the most of the
season`.

Change the number inside the sentence, not just any copy of it. The same figure in the meta
description or a stat tile is a separate copy, and editing only that copy passes, because the
checked sentence still holds the right value. Try one number in each section the page changed.
Use a new folder for each mutation rather than deleting old ones.

## 3. Independent review (`bnr-fact-checker` agent)

The author of a page reads what they meant to write. The `bnr-fact-checker` agent hasn't seen
the drafting: it gets the built page and the data folder, re-derives every claim on its own, and
lists anything unsupported, illegal, stale or comparing unlike with unlike. Fix what it finds,
add a `claim()` for it to the checker, and re-run both.

## 4. Phone screenshots and overflow (`scripts/shoot.sh`)

Headless Chrome won't make a window narrower than about 500 px, so a "390 px" screenshot is
silently cropped. `shoot.sh` instead loads the page inside a 390 px and a 360 px iframe on a
wrapper page, takes one full-height screenshot of each, and reads `scrollWidth` against
`clientWidth` through `--dump-dom` to catch sideways scrolling. Look at the screenshots
yourself: a check can pass while a chart is unreadable.

## 5. Anchors

Screenshots of an anchor inside an iframe are unreliable. To show one section, measure its
offset with `--dump-dom`, take the single full-height 390 px screenshot, and crop it.
