---
description: Build, check and publish the Big News Review for a week (week page, stats page, video)
argument-hint: "[week] [requests, e.g. trade talk, playoff piece, funnier than usual]"
---

Build and publish the Big News Review with the `big-news-review` skill.

Arguments: $ARGUMENTS

- A number in the arguments is the week. With no number, cover the latest finished week, and
  any weeks skipped since the last page as lost episodes.
- Everything else is the editor's request. List each feature it names, and give each one
  visible space on the page. The standing sections (Trade Talk, Road to Glory, the bench chart
  and the video) are in unless the request drops one.
- Finish with the stats page (`season-stats`) and the video (`big-news-zone`), then run every
  gate in `.claude/rules/publishing.md`. Push, and reply with what went live and the URL.
- In the last regular-season week, while teams are still in the hunt, also rebuild In the Hunt
  (`/make-hunt`, the `in-the-hunt` skill). In any other week, ask the editor before building it.
