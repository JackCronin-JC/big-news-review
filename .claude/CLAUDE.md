# Big News Review

A static GitHub Pages site for the Sleeper fantasy league *Dont tell your motha* (10-team PPR,
2026 season). Live at https://jackcronin-jc.github.io/big-news-review/.

- `week-N/index.html`: the weekly review, a roast built on real numbers, plus the Big News Zone
  video (`redzone.mp4`, `redzone.vtt`, `redzone-poster.jpg`).
- `in-the-hunt/index.html`: In the Hunt, every team still chasing a playoff place with an animated
  route into the playoffs (the `in-the-hunt` skill).
- `index.html`: the All Weeks page. The season stats dashboard sits between
  `<!-- dashboard:start -->` and `<!-- dashboard:end -->`, followed by one card per week.

The readers are the ten managers, on phones, via a link in the league's group chat. They know the
league better than any script does and they will catch a wrong number.

## The kit

| Job | Command | Skill | Agents |
| --- | --- | --- | --- |
| Write and publish a week | `/new-week [N] [requests]` | `big-news-review` | `bnr-data-analyst`, `bnr-fact-checker`, `bnr-video-producer` |
| Rebuild the season stats page | `/update-stats [N]` | `season-stats` | `bnr-data-analyst` |
| Make or fix the video | `/make-zone [N]` | `big-news-zone` | `bnr-video-producer` |
| Check a built week before it goes out | `/check-week [N]` | `big-news-review` (checks) | `bnr-fact-checker` |
| Build the In the Hunt page (animated routes to the playoffs) | `/make-hunt [N]` | `in-the-hunt` | `bnr-hunt-builder`, `bnr-fact-checker` |

The rules in `.claude/rules/` apply to every change: `numbers-and-claims.md`,
`voice-and-people.md`, `publishing.md`.

## Working folders

Raw data, intermediate JSON and render scratch go in `.bnr/` (git-ignored). The scripts read
`BNR_DATA` (default `.bnr/data`) and `BNR_WEEK` (the week being built; required). Run commands
from the repo root.

Only the site files and `.claude/` are committed. Never commit `.bnr/`, model files or raw API
dumps.
