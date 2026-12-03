"""Splice a week's scenes file into the base renderer.
Usage: BNR_WEEK=N python3 splice_zone.py <render_zone_base.py> <zoneN_scenes.py> <out render_zoneN.py>
The poster frame is set below (scene index and beat): change it to the scene that shows the most."""
import os, sys
BASE, SCENES, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
WK = os.environ.get("BNR_WEEK") or sys.exit("BNR_WEEK is not set")
s = open(BASE).read()
sc = open(SCENES).read()
a = s.index('# ---------------------------------------------------------------- data'); b = s.index('# ---------------------------------------------------------------- audio')
s = s[:a] + sc + s[b:]
rep = [
 ('"""Render week-4/redzone.mp4 — the Week 4 whip-around, RedZone style.', f'"""Render week-{WK}/redzone.mp4 — the Week {WK} whip-around, presented by Bot Hanson (an AI anchor).'),
 ('Original branding ("Big News Zone") and an open-source', 'Original branding ("Big News Zone", "Bot Hanson", an original robot) and an open-source'),
 ('is re-checked by check_w4_claims.py (zone_text.json).', f'is re-checked by check_zone{WK}.py against the Week {WK} page (zone_text.json).'),
 ('S = os.path.dirname(os.path.abspath(__file__))\nREPO, TMP = S + "/big-news-review", S + "/zone_tmp"\nOUT = REPO + "/week-4"',
  f'S = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\nREPO, TMP = S + "/site", S + "/zone_tmp"\nOUT = REPO + "/week-{WK}"'),
 ('os.chdir(REPO)\nwith contextlib.redirect_stdout(io.StringIO()):\n    A = runpy.run_path("../analyse_w4.py")\n', ''),
 ('    d.text((W - 30, 36), "WEEK 4 · 2026 · DONT TELL YOUR MOTHA", font=F(30), fill=GREY, anchor="rm")',
  f'    d.text((474, 36), "WITH BOT HANSON · AI", font=F(28), fill=YEL, anchor="lm")\n    d.text((W - 30, 36), "WEEK {WK} · 2026 · DONT TELL YOUR MOTHA", font=F(30), fill=GREY, anchor="rm")'),
 ('poster_at = timeline[1]["start"] + timeline[1]["bt"][6] + 0.6       # Ian, FINAL + FIRST WIN on screen',
  'poster_at = timeline[9]["start"] + timeline[9]["bt"][4] + 1.5       # Road to Glory, every team on the board'),
]
for x, y in rep:
    assert s.count(x) == 1, x[:60]
    s = s.replace(x, y)
assert 'week-4' not in s and 'A["' not in s and 'WEEK 4' not in s
open(OUT, 'w').write(s)
print('spliced', len(s))
