---
description: Rebuild the season stats dashboard on the All Weeks page from fresh league data
argument-hint: "[week the dashboard should run to]"
---

Rebuild the season stats page with the `season-stats` skill.

Arguments: $ARGUMENTS

A number is the last week to include. With no number, use the latest finished week. Rebuild only
the dashboard between the markers in `index.html`, run `check_dashboard.py`, and look at it at
390 px and 360 px. Have `bnr-fact-checker` read the generated sentences, then push and reply with
what changed.
