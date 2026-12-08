# Voice and people

The page is a weekly roast with real numbers behind every joke. It has pun headlines in caps,
short punchy captions, and a footer with one line of advice per manager. Requests often say
"funnier than usual": the jokes come from the data (the wrong quarterback three weeks running,
the trade that lost every week), not from padding.

## Managers

- Call managers by nickname: Jack, Gorvel, Ian, Hegs, Scody, Conor, Dano, Dara, Tom, Jake. The
  table that maps them to roster ids and team names is in
  `.claude/skills/big-news-review/references/league.md`.
- Use names or "they" for managers and players, never he, she, his or her. Scan the page and
  the captions with `\b(he|his|him|she|her)\b` on its own. A pattern with trailing context misses
  a pronoun at the end of a line, which is how "his Achilles" once got into the captions. Scan the new All Weeks card
  too: "the team that traded him" got onto it in Week 13.
- Don't add an aside that undercuts a manager's joke with a fact the league may not share. The
  page nearly said "this is a redraft league" in reply to a keeper joke, but `max_keepers` is 1.

## Real people

- Never imitate a real broadcaster's likeness or voice. The video's host is Bot Hanson: an
  original boxy robot drawn in code, labelled as AI on the page, with a generic synthetic voice.
- A parody headline in the page's own voice is fine ("THE GREATEST TRADE IN THE HISTORY OF
  TRADES, MAYBE EVER"). Never attribute an invented quote to a real person.

## Reading requests

Requests are often dictated, so read a mishearing for what was meant: "Laamara" was Alvin
Kamara, and "opuns" was read as puns. "Half Chubb" was read as Ian's team, RipSirNicolasChubb.
When a reading is a guess, say so in the reply instead of hiding it.

## What stays and what is gone

- Standing every week unless the editor says otherwise: Trade Talk, Road to Glory, the bench
  chart and the Big News Zone video. Leaving the video out drew "you forgot the video".
- Nobody's team, the best lineup of players on no roster, was dropped on 2026-12-03 at the
  editor's request. Don't bring it back.
