# Cast and scenes

How the In the Hunt page looks and moves. The source files are in `templates/week-*/src/`.

## Contents

1. Mascots
2. Scenes built so far
3. Shots
4. Art rules
5. Animation and phones

## 1. Mascots

Every manager is the same animal wherever they are the quarry. Each is an original flat cartoon
defined once in `src/mascots.svg` as an SVG `<symbol>`, with a live-text name tag.

| Manager | Mascot |
| --- | --- |
| Hegs | lion |
| Jake | buck |
| Conor | duck |
| Scody | hare |
| Dara | woolly mammoth |
| Tom | bear |
| Ian | warthog |
| Dano | buffalo |
| Jack | not yet drawn |
| Gorvel | not yet drawn |

Jack and Gorvel weren't needed in Week 13. If either one is ever needed, draw them in the same
style and add them to this table.

## 2. Scenes built so far

One stage per hunter: a themed backdrop plus the shooter. `src/stageN.svg` and `stageN.css` hold
them, and `build_hunt.py` adds the shared layers (target slot, points panel, verdict ticket).

| Scene | Week 13 hunter | Backdrop | Shooter's costume | Weapon |
| --- | --- | --- | --- | --- |
| THE SAFARI | Hegs (>99.9%) | golden savanna at sunset, acacia, giraffe | pith helmet in a green jeep, name on the door | rifle, cartoon POP |
| THE BOWHUNTER | Jake (42.7%) | misty dawn forest, tree stands | camo, orange cap with the name | bow and arrow |
| THE DUCK HUNT | Conor (27.3%) | autumn marsh, blind, decoys, retriever, a truck with "37.10" crates | waders and a cap | shotgun, BANG bubble |
| THE ROYAL HUNT | Scody (25.5%) | medieval meadow, castle with pennants | tunic, gauntlet, crown-ish cap | falcon dive |
| THE ICE AGE | Dara (4.5%) | tundra, ice mountains, falling snow | furs with a name tag | thrown spear |

The Week 13 logic: the safest team got a game drive, and the longest shot got a mammoth and a
pointed stick. Reuse a scene when it fits a new week's story, and draw a new one when it doesn't.
The round-one versions (one shot, hit or miss) are kept in `src/round1/`.

## 3. Shots

- In every game that matters, the **winner shoots the loser's mascot**. The shooter is the card's
  own hunter figure wearing the winner's name, so in Jake's bowhunter card "TOM" is a camo
  bowhunter shooting the CONOR duck.
- A hit: the mascot reacts comically, a puff of stars, and it flips into a red "L" pennant with
  its name. No blood and no gore, ever.
- **DOWN TO POINTS** shows the tied teams' mascots with season-point bars. In a route replay it
  uses the Week N totals and gives the route's chance. In a run it uses the run's real totals.
- **The verdict.** IN is the hunter with the gold PLAYOFF TICKET and `BAGGED: IN` in `--good`.
  OUT is the ticket getting away and `GOT AWAY: OUT` in `--bad`.

## 4. Art rules

- Original flat cartoons: bold shapes, a slightly thick outline, a few colours per scene, and
  each scene its own palette. Inline SVG and CSS only, with no images, libraries or canvas.
- **No real person's likeness.** The editor asked for a bowhunter "like Joe Rogan" and got a
  generic camo bowhunter. Say so in the reply whenever a request names a real person.
- Every hunter and mascot carries the manager's name.
- The page's own tokens (`--turf`, `--flag`, `--good`, `--bad`...) style the chrome around the
  scenes, and dark mode follows the site.

## 5. Animation and phones

- A shot panel takes about 1.6 to 2.2 s, so a three-shot route with points runs about 8 to 10 s.
- Each card has one animating player. Cards off screen pause, and they play a run when scrolled
  into view.
- `prefers-reduced-motion`: show each panel's end frame for a beat, with no motion.
- Scenes must read at 358 px wide. Names on caps and crates read at that width; the PLAYOFF
  TICKET print is tiny, so don't put anything that matters there.
- Every stage has `role="img"` and an `aria-label`. Results are announced in an
  `aria-live="polite"` region.
