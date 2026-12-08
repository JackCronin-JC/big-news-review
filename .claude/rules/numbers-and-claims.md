# Numbers and claims

The data has been right and the prose wrong before. Week 2 built a headline on a bench player
who could not legally have started, and on a wide receiver "started over" a tight end. Both
read well, both were impossible, and the league noticed. So every sentence with a number, a
comparison or a "should have" in it is derived from raw data and checked by a script before it
ships.

## Lineup counterfactuals ("should have started X")

- Starting slots: QB, RB, RB, WR, WR, TE, FLEX, K, DEF. The flex is `WRRB_FLEX`: wide receivers
  and running backs only. A tight end fills TE and nothing else, so "start WR X over TE Y" is
  never legal.
- A bench player is startable only if they were on the roster before their own kickoff and
  before the kickoff of the player whose slot they would take. Kickoffs come from the ESPN
  scoreboard for that week.
- Use the latest add before that week ended, not the latest add ever. With that rule the
  published bench totals for every week reproduce exactly.
- Encode each counterfactual as `(team, in, out, slot, delta)` and let the claims checker assert
  that the swap is legal and the delta is right.

## The week boundary

- Cover week N only. By the time the page is built, Sleeper's rosters and matchups already show
  week N+1's Thursday game. Compute from `/matchups/1..N`, and leave out injuries and
  transactions from that Thursday game.
- "This week" means the latest finished week (Sleeper's `display_week`). Compare it with the
  last `week-N/` folder on the site: weeks get skipped, and a skipped week is covered as a lost
  episode inside the next page.
- Sleeper's season totals in `rosters.json` (W, PF, PA) are only valid before week N+1 has
  points. After that, compute them from the matchups.

## Byes and signings

- Before any sentence about byes, read `espn{N+1}.json`. Week 13 said "the byes are over" while
  Arizona and Dallas sat out Week 14 with three players still in the hunt.
- "Signed that week" counts every add up to the week's last kickoff, Sunday free agents
  included. Week 13 said Scody had two new arrivals; Iosivas, signed Sunday afternoon, made three.

## Compare like with like

Measure a player against their own position, or against their own team's starters at that
position, unless the line is explicitly an all-positions superlative. "Monangai (RB) 29.00, more
than any quarterback anyone started" was true and was rejected: it measured a running back
against quarterbacks.

## Callbacks and history

- Check every reference to an earlier week against that week's matchup data, not against an
  earlier page.
- Sleeper files Wednesday-morning waivers under the previous leg's transaction file. Search
  every `tx` file and use the real date when saying which week something happened.
- Timestamps shown to the second are truncated. Work gaps out from the milliseconds: a gap of
  23.4 s is not "24 seconds".
- A sentence that was true after one week (for example "the unluckiest team is also the best
  all-play team") goes stale. Re-check it on every rebuild, or write it so it stays true.
- Ties get both names: "Dara and Jack have signed 18 each".
- Every superlative names its scope: "the most anyone left on a bench this week", not "the most
  anyone left", and "joint second-best defence score anyone started", not "of the week".
- Name the measure. "Left on benches" (best lineup minus what started) is not "the bench"
  (everything the bench scored); the bench chart shows both.

## Players

- A player dropped before their game is in no matchup. Get their points from the weekly stats
  endpoint, scored with the league's own `scoring_settings`, and only after confirming that the
  formula reproduces every rostered player's matchup points exactly.
- A player dropped after their game locked stays in that week's matchup `players`, with points.
- Sleeper has duplicate full names (DeVonta Smith the receiver and a cornerback; two Antonio
  Williams). Resolve a player by roster membership, never by name alone.

## Playoff odds

Say a team is "in" or "out" only when the exact enumeration guarantees it. A simulated 100.0%
without that guarantee is shown as ">99.9%".

A "what it takes" line holds only under the standings around it. Say what it assumes (Week 13:
the 5-8 teams' lines assumed Hegs stays in the top six), and replay every threshold on the real
standings at plus and minus 0.01. A seeding line ("Dano takes the 3 seed by ...") must also
allow for a points-for tie on the same record.

## The video

Every number the video speaks or shows also appears on the page. When a scene shows per-player
figures, add the breakdown to the page copy.
