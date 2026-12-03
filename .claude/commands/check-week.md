---
description: Run every publishing gate on a built week without pushing
argument-hint: "[week]"
---

Check a built Big News Review week. This command doesn't publish anything.

Arguments: $ARGUMENTS (the week; with none, use the newest week page)

Run, in this order, and report each result:

1. The week's claims checker on the site.
2. The mutation test: one changed number in a fresh copy of the site must make the checker
   fail. See `.claude/skills/big-news-review/references/checks.md`.
3. `check_dashboard.py` on `index.html`.
4. The week's video check, if the week has a video.
5. `shoot.sh` at 390 px and 360 px, with no sideways scrolling. Look at the screenshots
   yourself.
6. The `bnr-fact-checker` agent on the page, for an independent read.

End with a list of what failed and the fix for each. Don't push.
