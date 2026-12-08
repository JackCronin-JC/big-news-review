---
name: in-the-hunt
description: Build, check and publish the Big News Review's In the Hunt page (in-the-hunt/index.html), where every team still chasing a playoff place gets an animated hunt. Each card plays that team's route into the playoffs shot by shot, the winner of every game that matters shooting the loser's mascot, then down to points, then in or out. Each card has a HOW X GETS IN list of every route with how often it happens, and a RUN WEEK button plays one simulated week through every card. Use when the editor asks for "in the hunt", "the hunt page", "who gets shot", "how each team makes the playoffs", hunt scenarios or animations, or a change to that page, and with the weekly page in the last regular-season week while teams are still in the hunt.
---

# In the Hunt

A standalone page, `in-the-hunt/index.html`, next to the week pages. The editor asked for it after
Week 13: "a new page called in the hunt, which will break down every team in the hunt for
playoffs, but animated with different hunt scenarios". On seeing it, the editor wanted more:
"animated scenes of how each person would make it, who gets shot etc". So each card now plays the
team's **route**: who has to beat whom, as shots.

The readers are the same ten managers, on phones. The rules in `.claude/rules/` apply in full:
every number is derived and checked, names or "they" only, no real person's likeness.

## When

- In the last regular-season week (one week left; `LAST = 14`), after the week page's data step
  (`odds{N}.json` and `exact{N}.json` exist), while some teams are neither clinched nor
  eliminated. Those teams are the hunters.
- With two or more weeks left the routes multiply, and after the regular season there is no hunt.
  In both cases ask the editor what the page should be. Don't invent a format.

## Workflow

Run from the repo root with `export BNR_WEEK=N`. `SC=.claude/skills/big-news-review/scripts`,
`H=.claude/skills/in-the-hunt`. Hand steps 3 to 7 to the `bnr-hunt-builder` agent with this
skill, or run them directly.

1. **Data.** `fetch_data.py`, `road_to_glory.py` and `glory_exact.py` from the `big-news-review`
   skill, then the routes:

   ```bash
   PYTHONPATH=$SC python3 $H/scripts/paths.py     # paths{N}.json; asserts it matches odds{N}
   ```

   `paths.py` replays `road_to_glory.py`'s exact random stream, so every route count belongs to
   the same 100,000 simulations as the odds. It picks the hunters from `exact{N}.json` and the
   games that matter from the last week's schedule. Read its printout: hunters, anchor games (a
   hunter who is in every simulation) and chaser games.

2. **Build folder.** Copy the newest `templates/week-*/` to `.bnr/hunt-N/` and update the data
   file names (`odds13`, `exact13`, `paths13`, the `W == 13` asserts). The template's machinery
   (route player, mascots, model, checks) carries over. Its copy and casting are that week's:
   rewrite them.

3. **Cast.** One scene per hunter. Give the near-certain team the easiest hunt and the longest
   shot the hardest one, and play off each manager's week. Mascots are fixed per manager, so a
   team is the same animal on every card. `references/cast-and-scenes.md` has the cast, the five
   scenes built so far, the costumes and weapons, and the art rules.

4. **Copy.** Write the hero, the Trophy Room (clinched), Out of Season (eliminated), each card's
   kicker and pun headline, WHAT IT TAKES and LAST WEEK, and HOW THE HUNT IS SCORED. WHAT IT TAKES
   lines are exact conditions. Replay every threshold on the real standings at plus and minus
   0.01, and say what a line assumes about the team above (Week 13's lines assumed Hegs stays in
   the top six). As you write each claim, add it to `check_hunt.py`.

5. **Build.** `PYTHONPATH=$SC python3 .bnr/hunt-N/build_hunt.py` writes `in-the-hunt/index.html`.
   It generates the route lists, the game odds captions and the model constants from the data
   files, never by hand.

6. **Check.** Every gate must pass before the page goes out:
   - `check_hunt.py` must pass. It re-runs `paths.py` and asserts each hunter's routes sum to
     `n_playoff`, then checks every phrase against raw data.
   - The mutation test must fail: change one number inside a checked sentence in a copy of the
     site, and the checker must catch it.
   - `node sim_check.js` runs the page's own model 100,000 times. Each hunter must land within
     0.6 points of the published odds.
   - `bash $SC/shoot.sh . in-the-hunt/index.html .bnr/hunt-N/shots` must show no sideways scroll
     at 390 or 360 px.
   - Look at the frames yourself. `?demo=route&card=<nick>&route=0&panel=<k>` freezes a panel's
     end frame (`card=all` freezes every card), `&t=1.0` freezes mid-shot, and
     `?demo=run&seed=<s>` shows a seeded run.
   - The `bnr-fact-checker` agent then reads the page cold. Fix what it finds, add a `claim()`
     for each fix, and re-run.

7. **Link.** The week page carries an "In the Hunt" nav link and a NEW: IN THE HUNT block in Road
   to Glory. `index.html` carries a banner above the week cards. All of them are covered by the
   week's claims checker.

8. **Publish and keep the kit current.** Follow `.claude/rules/publishing.md`: commit, push, and
   reply with the URL. Save the week's build as `templates/week-N/` (drop `__pycache__`) and
   delete the older template folder. Add any correction the editor made to the rule it belongs
   in.

## The page

In order:
- **Hero.** It holds the RUN WEEK button, which is also in a sticky bar on phones.
- **The Trophy Room.** Clinched teams, with their seed and bye stakes.
- **Out of Season.** Eliminated teams.
- **The hunters.** One card per hunter, most likely first.
- **THIS RUN.** The simulated scores, the result and a running tally.
- **HOW THE HUNT IS SCORED.** The model in plain words, plus the byes and anything else it
  ignores.
- **Footer.**

Each card has, top to bottom:
1. The kicker.
2. The pun headline.
3. The route player: the themed stage, step dots, a caption and REPLAY.
4. HOW X GETS IN: one button per route, plus an "All routes" total that equals the odds bar.
5. The manager line.
6. The odds bar and the odds line.
7. WHAT IT TAKES.
8. LAST WEEK.

The route player runs three ways:
- **On load.** It loops the card's best route, the one with the most `hunter_in`, ending IN.
- **From a route row.** It plays that route. When the route isn't settled by results, a DOWN TO
  POINTS panel shows the tied teams' season points and the route's chance.
- **RUN WEEK.** It plays the simulated week. The actual winners shoot the actual losers, then
  real totals decide, then IN or OUT. The verdict must equal that run's standings.

## Scripts

| Script | Run | Writes |
| --- | --- | --- |
| `scripts/paths.py` | `PYTHONPATH=$SC python3 $H/scripts/paths.py` | `$BNR_DATA/paths{N}.json` |
| `templates/week-*/build_hunt.py` | `PYTHONPATH=$SC python3 <it>` | `in-the-hunt/index.html` from `src/` |
| `templates/week-*/check_hunt.py` | `PYTHONPATH=$SC python3 <it> <site>` | pass, or the failing claims |
| `templates/week-*/sim_check.js` | `node <it>` | the page model's odds over 100,000 draws |
| `templates/week-*/src/mkstages.py` | one-off | how round one's scenes became stages |

## References

- `references/cast-and-scenes.md`: the mascots, the five scenes, costumes and weapons, the art
  and animation rules, and phone limits. Read it before drawing anything.
- `.claude/skills/big-news-review/references/standing-sections.md` (Road to Glory): the model
  and the exact check the page reuses.
