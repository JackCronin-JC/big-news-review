# Publishing

## Gates

A week goes live only when all of these pass on the built site:

1. The week's claims checker passes on the built page. A copy with one number changed must make
   it fail, which proves the checker is actually checking.
2. `check_dashboard.py` passes on `index.html`.
3. The video check passes (numbers on the page, codec, faststart, captions).
4. Phone screenshots at 390 px and 360 px look right, and neither width scrolls sideways.
5. Each week page has one chip per published week, the new chip is current on its own page,
   and the footer links run unbroken from week to week.

## Push

Once the gates pass, commit and push to `main` without asking first. The editor asked for this
("always commit and push"): asking adds a round trip and nothing else. Then tell the editor
what went live, with the page URL.

Commit messages follow the existing log: `Week N: <headline>, plus <what's new>`, then a short
body with the main stories and figures.

## What never goes in

- `.bnr/` (raw data, intermediate JSON, render scratch), the Kokoro model files and virtual
  environments.
- Email addresses, local file paths, tokens, or anything about a manager the league doesn't
  already share.

## Published pages

Earlier weeks are history. When a week is added, the only changes to older pages are the new
chip and the previous page's forward footer link. Change anything else on an older page only
when the editor asks.
