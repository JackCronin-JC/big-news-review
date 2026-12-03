#!/usr/bin/env python3
"""Render week-4/redzone.mp4 — the Week 4 whip-around, RedZone style.

Original branding ("Big News Zone") and an open-source neural voice (Kokoro, via
tts/tts_kokoro.py); nobody's likeness or voice is imitated. Each narration line is synthesised separately so every on-screen
event lands on its line. Every figure shown or spoken comes from analyse_w4.py and
is re-checked by check_w4_claims.py (zone_text.json).
"""
import io, os, json, math, wave, runpy, contextlib, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = os.path.dirname(os.path.abspath(__file__))
REPO, TMP = S + "/big-news-review", S + "/zone_tmp"
OUT = REPO + "/week-4"
os.makedirs(TMP, exist_ok=True)
os.chdir(REPO)
with contextlib.redirect_stdout(io.StringIO()):
    A = runpy.run_path("../analyse_w4.py")

W, H, FPS, SR = 1280, 720, 30, 44100
VOICE, SPEED = "am_fenrir", 1.15
FD = "/System/Library/Fonts/Supplemental/"
_fc = {}
def F(size, kind="din"):
    path = {"din": FD + "DIN Condensed Bold.ttf", "nar": FD + "Arial Narrow Bold.ttf", "blk": FD + "Arial Black.ttf"}[kind]
    return _fc.setdefault((size, kind), ImageFont.truetype(path, size))
RED, DARK, PANEL, PANEL2 = (227, 23, 45), (11, 13, 18), (26, 30, 40), (36, 41, 54)
YEL, WHITE, GREY, GREEN, ON_YEL = (255, 212, 0), (255, 255, 255), (150, 158, 172), (39, 194, 108), (20, 20, 20)
NICK = {"KansasKeefKings": "JACK", "TheHegs": "HEGS", "The Mighty Blues": "TOM", "The Dawg Pound Dropouts": "CONOR",
        "2001 New York Jets": "GORVEL", "Lombardeez Nutz": "SCODY", "D'Andre Spliff": "DARA", "danokeeffe": "DANO",
        "RipSirNicolasChubb": "IAN", "X Gon’ Gibbs It To Ya": "JAKE"}
SHOWN = []                                   # every on-screen string, for the claims checker
def seen(s):
    if s not in SHOWN: SHOWN.append(s)
    return s

clamp = lambda x: max(0.0, min(1.0, x))
ease = lambda x: 1 - (1 - clamp(x)) ** 3
lerp = lambda a, b, p: a + (b - a) * p


# ---------------------------------------------------------------- drawing helpers
def text(d, xy, s, f, fill=WHITE, anchor="la"):
    d.text(xy, seen(s), font=f, fill=fill, anchor=anchor)

def tag(d, x, y, s, f, bg, fg, pad=10):
    w = d.textlength(seen(s), font=f)
    d.rectangle([x, y, x + w + 2 * pad, y + f.size + pad], fill=bg)
    d.text((x + pad, y + pad // 2 + 2), s, font=f, fill=fg)
    return x + w + 2 * pad

def stamp(img, cx, cy, s, size, bg, fg, t, angle=-7):
    """A box of text slammed onto the frame: scales 1.6 -> 1.0 over 0.15 s."""
    if t < 0: return
    f = F(size)
    pad = size // 4
    tw = int(ImageDraw.Draw(img).textlength(seen(s), font=f))
    lay = Image.new("RGBA", (tw + 2 * pad + 8, size + 2 * pad + 8), (0, 0, 0, 0))
    ld = ImageDraw.Draw(lay)
    ld.rectangle([2, 2, lay.width - 3, lay.height - 3], fill=bg + (255,), outline=WHITE + (255,), width=4)
    ld.text((pad + 4, pad + 8), s, font=f, fill=fg + (255,))
    k = lerp(1.6, 1.0, ease(t / 0.15))
    lay = lay.rotate(angle, expand=True, resample=Image.BICUBIC)
    lay = lay.resize((max(1, int(lay.width * k)), max(1, int(lay.height * k))), Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))

def touchdown(img, t, word="TOUCHDOWN!"):
    """Full-frame flash for 0.8 s after a scoring line."""
    if not 0 <= t < 0.8: return
    a = int(255 * (1 - clamp((t - 0.45) / 0.35)))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(0, 250), (W, 190), (W, 400), (0, 460)], fill=YEL + (int(a * 0.92),))
    f = F(150)
    od.text((W / 2, 325), seen(word), font=f, fill=ON_YEL + (a,), anchor="mm")
    img.alpha_composite(ov)

def count(a, b, t, dur=0.9):
    return lerp(a, b, ease(t / dur)) if t >= 0 else a

def strap(d, s, y=92):
    tag(d, 40, y, s, F(34), YEL, ON_YEL, pad=12)

def score_row(d, y, name, sub, score, chip, score_fill=WHITE):
    d.rectangle([150, y, 1130, y + 108], fill=PANEL)
    d.rectangle([150, y, 164, y + 108], fill=chip)
    text(d, (190, y + 14), name, F(64))
    text(d, (192, y + 78), sub, F(22, "nar"), GREY)
    d.text((1105, y + 56), f"{score:.2f}", font=F(92), fill=score_fill, anchor="rm")


# ---------------------------------------------------------------- data
T = {r["team"]: r for r in A["w3"].values()}
games = A["games"]
order = A["order"]
TICK_SEGS = (
    [f"FINAL  {NICK[g['win']['team']]} {g['win']['actual']:.2f}  {NICK[g['lose']['team']]} {g['lose']['actual']:.2f}" for g in games] +
    ["IAN WINS HIS FIRST GAME OF THE SEASON", "DARA DROPS KAMARA AT 05:25 MONDAY — KAMARA SCORES 22.80", "JAKE IS 0-4",
     "LEFT ON BENCHES: 202.46"])
for _s in TICK_SEGS: seen(_s)


# ---------------------------------------------------------------- scenes: (beats [(say, caption)], draw(img, d, t, bt))
def s_intro(img, d, t, bt):
    k = lerp(1.35, 1.0, ease(t / 0.7))
    lay = Image.new("RGBA", (1100, 200), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((550, 100), seen("BIG NEWS ZONE"), font=F(170), fill=WHITE + (255,), anchor="mm")
    lay = lay.resize((int(1100 * k), int(200 * k)), Image.BICUBIC)
    img.alpha_composite(lay, (int(W / 2 - lay.width / 2), int(300 - lay.height / 2)))
    d.rectangle([W / 2 - 420 * ease(t / 0.8), 392, W / 2 + 420 * ease(t / 0.8), 402], fill=RED)
    if t >= bt[1]: text(d, (W / 2, 450), "THE WEEK 4 WHIP-AROUND", F(58), YEL, "mm")
    if t >= bt[1] + 0.3: text(d, (W / 2, 510), "DONT TELL YOUR MOTHA · 10-TEAM PPR · EVERY GAME, NO COMMERCIALS", F(26, "nar"), GREY, "mm")
    if t >= bt[2]: stamp(img, W / 2, 590, "LET'S GO!", 64, RED, WHITE, t - bt[2], angle=-4)

INTRO = ([("Welcome to the Big News Zone!", "Welcome to the Big News Zone!"),
          ("Five games, ten managers, and one Monday night comeback.", "Five games, ten managers, and one Monday night comeback."),
          ("Let's go!", "Let's go!")], s_intro, [])

def s_ian(img, d, t, bt):
    strap(d, "LIVE · NEW ORLEANS · ATL @ NO · MONDAY NIGHT")
    g = T["2001 New York Jets"]["actual"]
    adds = [(1, 15.94), (2, 17.40), (3, 31.70)]
    ian = 74.90
    for i, v in adds:
        ian = count(ian, ian + v, t - bt[i]) if t >= bt[i] else ian
    fin = t >= bt[5]
    score_row(d, 170, "GORVEL", "2001 NEW YORK JETS · FINISHED SUNDAY", g, GREY, GREY if fin else WHITE)
    score_row(d, 290, "IAN", "RIPSIRNICOLASCHUBB · NOW 1-3" if fin else "RIPSIRNICOLASCHUBB · 0-3 · THREE PLAYERS LEFT", ian, RED, YEL if fin else WHITE)
    chips = [(1, "TYLER SHOUGH · QB", "286 YDS", "+15.94"), (2, "DEVAUGHN VELE · WR", "TD", "+17.40"), (3, "BIJAN ROBINSON · RB", "145 YDS · 2 TD", "+31.70")]
    for n, (i, nm, ln, pts) in enumerate(chips):
        if t < bt[i]: continue
        x, y = 150 + n * 333, 420 + 30 * (1 - ease((t - bt[i]) / 0.3))
        d.rectangle([x, y, x + 314, y + 92], fill=PANEL2)
        text(d, (x + 14, y + 10), nm, F(30))
        text(d, (x + 14, y + 52), ln, F(22, "nar"), GREY)
        d.text((x + 300, y + 62), seen(pts), font=F(46), fill=YEL, anchor="rm")
    if t < bt[4]:
        tag(d, 150, 540, "DOWN 46.38 · NEEDS 46.39 FROM ONE GAME", F(38), RED, WHITE, pad=14)
    else:
        tag(d, 150, 540, "MONDAY NIGHT: +65.04", F(38), YEL, ON_YEL, pad=14)
    if fin: stamp(img, 700, 340, "FINAL · IAN BY 18.66", 50, GREEN, WHITE, t - bt[5], angle=-4)
    if t >= bt[6]:
        p = ease((t - bt[6]) / 0.35)
        d.rectangle([0, 620 - 0, W * p, 652], fill=GREEN)
        text(d, (40, 624), "FIRST WIN OF THE SEASON · IAN IS 1-3 AND OFF THE BOTTOM", F(30), WHITE)
    touchdown(img, t - bt[2]); touchdown(img, t - bt[3])

IAN = ([("We go live to New Orleans! Ian is winless, and he is forty-six points behind Gorvel with three players left.",
         "We go live to New Orleans! Ian is winless, and he is 46.38 behind Gorvel with three players left."),
        ("Tyler Shough, two hundred and eighty-six yards!", "Tyler Shough, 286 yards!"),
        ("Devaughn Vele, into the end zone!", "Devaughn Vele, into the end zone!"),
        ("Bijan Robinson, touchdown! And another one!", "Bijan Robinson, touchdown! And another one!"),
        ("That's sixty-five points on Monday night!", "That's 65.04 on Monday night!"),
        ("Ian wins it by eighteen point six six!", "Ian wins it by 18.66!"),
        ("Four weeks in, Ian has his first win!", "Four weeks in, Ian has his first win!")], s_ian, [2, 3])

def s_dara(img, d, t, bt):
    strap(d, "INJURY REPORT · D'ANDRE SPLIFF · DARA'S BENCH")
    cards = [(1, "JAYDEN DANIELS", "QB · WAS", "OUT · ELBOW", RED), (2, "TERRY McLAURIN", "WR · WAS", "OUT · HAMSTRING", RED),
             (3, "BREECE HALL", "RB · NYJ", "OUT · QUAD", RED), (4, "A.J. BROWN", "WR · NE", "IR · ANKLE", RED),
             (4, "TRAVIS ETIENNE", "RB · NO", "IR · HAMSTRING", RED), (5, "JOE MIXON", "RB · SEA", "GAME ALREADY OVER", YEL)]
    for n, (i, nm, meta, st, col) in enumerate(cards):
        x, y = 60 + (n % 3) * 395, 150 + (n // 3) * 190
        d.rectangle([x, y, x + 370, y + 170], fill=PANEL)
        text(d, (x + 18, y + 16), nm, F(44))
        text(d, (x + 20, y + 66), meta, F(22, "nar"), GREY)
        text(d, (x + 352, y + 150), "0.00", F(44), GREY, "rs")
        if t >= bt[i]: stamp(img, x + 150, y + 128, st, 34, col, WHITE if col == RED else ON_YEL, t - bt[i], angle=-6)
    if t >= bt[6]: stamp(img, 330, 585, "BENCH TOTAL: 0.00", 56, RED, WHITE, t - bt[6], angle=-3)
    if t >= bt[7]:
        tag(d, 640, 562, "100% EFFICIENT · 87.18 · LOWEST SCORE OF WEEK 4", F(32), YEL, ON_YEL, pad=12)

DARA = ([("Over to Dara, and somebody call a doctor.", "Over to Dara, and somebody call a doctor."),
         ("Jayden Daniels: out.", "Jayden Daniels: out."), ("Terry McLaurin: out.", "Terry McLaurin: out."),
         ("Breece Hall: out.", "Breece Hall: out."),
         ("A.J. Brown and Travis Etienne: on I.R.", "A.J. Brown and Travis Etienne: on IR."),
         ("And Joe Mixon, signed after his game was already over.", "And Joe Mixon, signed after his game was already over."),
         ("Dara's bench: zero point zero zero.", "Dara's bench: 0.00."),
         ("The only perfect lineup in the league, and the lowest score of the week!",
          "The only perfect lineup in the league, and the lowest score of the week!")], s_dara, [])

def s_kamara(img, d, t, bt):
    if t < bt[2]:
        if int(t * 4) % 2 == 0 or t > 1.2: d.rectangle([0, 92, W, 152], fill=RED)
        text(d, (W / 2, 124), "TRANSACTION ALERT", F(56), WHITE, "mm")
        if t >= bt[1]:
            text(d, (W / 2, 190), "MONDAY · 05:25 AM ET · D'ANDRE SPLIFF", F(36), YEL, "mm")
            for n, (lab, col, nm, meta) in enumerate([("DROPPED", RED, "ALVIN KAMARA", "RB · NEW ORLEANS · PLAYS TONIGHT"),
                                                      ("ADDED", GREEN, "JOE MIXON", "RB · SEATTLE · THE SEAHAWKS PLAYED ON SUNDAY")]):
                if t < bt[1] + 0.5 * n: continue
                y = 240 + n * 190
                d.rectangle([140, y, 1140, y + 160], fill=PANEL)
                tag(d, 160, y + 20, lab, F(34), col, WHITE, pad=12)
                text(d, (160, y + 72), nm, F(80))
                text(d, (1120, y + 120), meta, F(24, "nar"), GREY, "rs")
        return
    strap(d, "MONDAY NIGHT · ATL @ NO · THE PLAYER DARA RELEASED THAT MORNING")
    text(d, (80, 170), "ALVIN KAMARA", F(110))
    text(d, (84, 290), "7 CAR · 23 YDS · 2 TD · 5 REC · 35 YDS", F(30, "nar"), GREY)
    v = count(0, 22.80, t - bt[2], bt[4] - bt[2])
    d.text((1200, 290), f"{v:.2f}" if t < bt[4] else seen("22.80"), font=F(170), fill=YEL, anchor="rs")
    if t >= bt[4]:
        stamp(img, 960, 380, "FOR NOBODY", 64, RED, WHITE, t - bt[4])
        d.rectangle([80, 440, 1200, 520], fill=PANEL)
        text(d, (100, 462), "DARA'S BEST STARTER: CHRIS OLAVE", F(40))
        text(d, (1180, 506), "20.60", F(56), GREY, "rs")
    if t >= bt[5]:
        tag(d, 80, 550, "WITH KAMARA IN THE FLEX: 105.38 · STILL LOSES TO DANO'S 118.36", F(32), PANEL2, WHITE, pad=12)
    touchdown(img, t - bt[2]); touchdown(img, t - bt[3], "TOUCHDOWN AGAIN!")

KAMARA = ([("Transaction alert!", "Transaction alert!"),
           ("Five twenty-five on Monday morning: Dara drops Alvin Kamara for Joe Mixon, whose game was already over.",
            "05:25 on Monday morning: Dara drops Alvin Kamara for Joe Mixon, whose game was already over."),
           ("Monday night. Kamara, touchdown!", "Monday night. Kamara, touchdown!"),
           ("Kamara, touchdown again!", "Kamara, touchdown again!"),
           ("Twenty-two point eight. More than anyone Dara started, and he scored it for nobody.",
            "22.80. More than anyone Dara started, and he scored it for nobody."),
           ("It would not have won the game. It just would have been his best player.",
            "It would not have won the game. It just would have been his best player.")], s_kamara, [2, 3])

def s_quad(img, d, t, bt):
    boxes = [(1, "TETAIROA McMILLAN", "14 REC · 192 YDS · 2 TD", 46.20, "STARTED · TOM", False),
             (2, "CEEDEE LAMB", "17 REC · 189 YDS · 1 TD", 42.30, "STARTED · DANO", False),
             (3, "KYLE MONANGAI", "30 CAR · 146 YDS · 2 TD", 29.00, "ON THE BENCH · DANO", True),
             (4, "JOE BURROW", "428 PASS YDS", 25.72, "ON THE BENCH · GORVEL", True)]
    for n, (i, nm, ln, pts, hdr, bench) in enumerate(boxes):
        x, y = 30 + (n % 2) * 625, 92 + (n // 2) * 282
        live = t >= bt[i]
        d.rectangle([x, y, x + 595, y + 266], fill=PANEL if live else (18, 20, 27), outline=YEL if live and t - bt[i] < 1.2 else None, width=5)
        tag(d, x, y, hdr, F(28), YEL if bench else RED, ON_YEL if bench else WHITE, pad=10)
        text(d, (x + 22, y + 70), nm, F(58), WHITE if live else GREY)
        text(d, (x + 24, y + 140), ln, F(24, "nar"), GREY)
        d.text((x + 575, y + 250), f"{count(0, pts, t - bt[i]):.2f}" if live else "—", font=F(110), fill=YEL if live else GREY, anchor="rs")
        if bench and t >= bt[5]: stamp(img, x + 190, y + 210, "BENCHED!", 46, RED, WHITE, t - bt[5], angle=-8)
    if t < bt[1]:
        stamp(img, W / 2, 372, "THE QUAD BOX", 72, RED, WHITE, t, angle=0)
    for i, (_, _, _, pts, _, _) in zip(range(1, 5), boxes): seen(f"{pts:.2f}")

QUAD = ([("Let's go to the quad box, because the numbers were silly.", "Let's go to the quad box, because the numbers were silly."),
         ("Tetairoa McMillan, forty-six point two!", "Tetairoa McMillan, 46.20!"),
         ("CeeDee Lamb, forty-two point three!", "CeeDee Lamb, 42.30!"),
         ("And on the benches: Kyle Monangai, twenty-nine!", "And on the benches: Kyle Monangai, 29.00!"),
         ("Joe Burrow, four hundred and twenty-eight passing yards!", "Joe Burrow, 428 passing yards!"),
         ("Both of them, benched!", "Both of them, benched!")], s_quad, [])

def s_tom(img, d, t, bt):
    strap(d, "CAROLINA · DET @ CAR · THE PANTHERS STACK")
    tom, heg = T["The Mighty Blues"], T["TheHegs"]
    score_row(d, 170, "TOM", "THE MIGHTY BLUES · BRYCE YOUNG + TETAIROA McMILLAN", count(0, tom["actual"], t, 1.6), RED, YEL)
    score_row(d, 290, "HEGS", "THEHEGS · CAME IN 3-0", count(0, heg["actual"], t, 1.6), GREY)
    if t >= bt[1]: tag(d, 150, 412, "TOP SCORE OF WEEK 4", F(34), YEL, ON_YEL, pad=12)
    if t >= bt[2]: stamp(img, 600, 345, "UNBEATEN NO MORE", 50, RED, WHITE, t - bt[2], angle=-4)
    if t >= bt[3]:
        best, hi = tom["opt"], max(r["actual"] for w in (1, 2, 3, 4) for r in A["W"][w].values())
        for n, (lab, v, col) in enumerate([("TOM'S BEST POSSIBLE LINEUP", best, YEL), ("SEASON HIGH · JACK, WEEK 1", hi, GREY)]):
            if n == 1 and t < bt[3] + 0.4: continue
            y = 500 + n * 64
            p = ease((t - bt[3] - 0.4 * n) / 0.6)
            d.rectangle([150, y, 150 + 840 * p * v / 200, y + 50], fill=col)
            text(d, (162, y + 8), lab, F(34), ON_YEL if n == 0 else DARK)
            d.text((1130, y + 46), seen(f"{v:.2f}"), font=F(50), fill=col, anchor="rs")
    if t >= bt[4]: stamp(img, 1000, 452, "WOULD BEAT THE SEASON HIGH", 30, YEL, ON_YEL, t - bt[4], angle=-3)

TOM = ([("To Carolina, where Tom's Panthers stack goes off. He has the quarterback, and he has the receiver.",
         "To Carolina, where Tom's Panthers stack goes off. He has the quarterback, and he has the receiver."),
        ("One sixty-six point nine six. Top score of the week.", "166.96. Top score of the week."),
        ("And Hegs is unbeaten no more!", "And Hegs is unbeaten no more!"),
        ("Tom's best possible lineup: one ninety-one point four six.", "Tom's best possible lineup: 191.46."),
        ("That would have been the highest score of the season!", "That would have been the highest score of the season!")], s_tom, [])

def s_close(img, d, t, bt):
    strap(d, "CLOSEST GAME OF THE WEEK")
    sc, co = T["Lombardeez Nutz"], T["The Dawg Pound Dropouts"]
    score_row(d, 160, "SCODY", "LOMBARDEEZ NUTZ", sc["actual"], RED, YEL if t >= bt[4] else WHITE)
    score_row(d, 280, "CONOR", "THE DAWG POUND DROPOUTS · KYREN WILLIAMS 36.70", co["actual"], GREY)
    if t >= bt[1]: stamp(img, W / 2, 432, "MARGIN 3.02", 62, YEL, ON_YEL, t - bt[1], angle=0)
    for i, x, hdr, nm, v, col in [(2, 60, "ON CONOR'S BENCH", "CARNELL TATE", "22.50", RED),
                                  (3, 660, "SCODY'S KICKER · 5 FOR 5 FG", "WILL REICHARD", "19.00", GREEN)]:
        if t < bt[i]: continue
        d.rectangle([x, 485, x + 560, 640], fill=PANEL)
        tag(d, x, 485, hdr, F(28), col, WHITE, pad=10)
        text(d, (x + 20, 548), nm, F(52))
        text(d, (x + 540, 630), v, F(70), YEL, "rs")
    if t >= bt[4]: stamp(img, 620, 214, "BALLGAME", 52, RED, WHITE, t - bt[4], angle=-4)

CLOSE = ([("Now, the closest one of the week.", "Now, the closest one of the week."),
          ("Scody over Conor, by three point zero two!", "Scody over Conor, by 3.02!"),
          ("Conor left Carnell Tate's twenty-two point five on the bench.", "Conor left Carnell Tate's 22.50 on the bench."),
          ("Scody's kicker, Will Reichard: five field goals from five, nineteen points.",
           "Scody's kicker, Will Reichard: five field goals from five, 19.00 points."),
          ("Ballgame!", "Ballgame!")], s_close, [])

def s_wrap(img, d, t, bt):
    text(d, (40, 96), "FINAL SCORES · WEEK 4", F(40), YEL)
    for n, g in enumerate(games):
        y = 150 + n * 92
        d.rectangle([40, y, 640, y + 80], fill=PANEL)
        text(d, (58, y + 10), NICK[g["win"]["team"]], F(40))
        d.text((620, y + 40), f"{g['win']['actual']:.2f}", font=F(40), fill=YEL, anchor="rs")
        text(d, (58, y + 50), NICK[g["lose"]["team"]], F(26, "nar"), GREY)
        d.text((620, y + 74), f"{g['lose']['actual']:.2f}", font=F(28), fill=GREY, anchor="rs")
        seen(f"{g['win']['actual']:.2f}"); seen(f"{g['lose']['actual']:.2f}")
    text(d, (690, 96), "THE TABLE", F(40), YEL)
    hi = {1: ("KansasKeefKings", YEL), 2: ("X Gon’ Gibbs It To Ya", RED), 3: ("RipSirNicolasChubb", GREEN), 4: ("D'Andre Spliff", RED)}
    for n, s in enumerate(order):
        y = 148 + n * 47
        lit = next((col for b, (tm, col) in hi.items() if tm == s["team"] and t >= bt[b]), None)
        d.rectangle([690, y, 1240, y + 41], fill=lit or PANEL)
        fg = ON_YEL if lit == YEL else WHITE
        text(d, (704, y + 8), f"{n + 1}  {NICK[s['team']]}", F(34), fg)
        text(d, (1030, y + 8), f"{s['w']}-{s['l']}", F(34), fg)
        d.text((1226, y + 8), seen(f"{s['pf']:.2f}"), font=F(34), fill=fg, anchor="ra")
    if t >= bt[5]:
        a = int(235 * ease((t - bt[5]) / 0.3))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle([0, 230, W, 470], fill=RED + (a,))
        od.text((W / 2, 320), seen("DON'T TELL YOUR MOTHA"), font=F(120), fill=WHITE + (a,), anchor="mm")
        od.text((W / 2, 420), seen("BIG NEWS ZONE · SEE YOU IN WEEK 5"), font=F(40), fill=YEL + (a,), anchor="mm")
        img.alpha_composite(ov)

WRAP = ([("That's the whip-around!", "That's the whip-around!"), ("Jack is top of the table.", "Jack is top of the table."),
         ("Jake is oh and four.", "Jake is 0-4."), ("Ian, at last, is on the board.", "Ian, at last, is on the board."),
         ("And Dara: Kamara is still out there.", "And Dara: Kamara is still out there."),
         ("From the Big News Zone: don't tell your motha!", "From the Big News Zone: don't tell your motha!")], s_wrap, [])

SCENES = [INTRO, IAN, DARA, KAMARA, QUAD, TOM, CLOSE, WRAP]


# ---------------------------------------------------------------- audio
def read_wav(p):
    with wave.open(p) as w_:
        assert w_.getframerate() == SR and w_.getnchannels() == 1 and w_.getsampwidth() == 2, p
        return np.frombuffer(w_.readframes(w_.getnframes()), dtype=np.int16).astype(np.float32) / 32768

LEAD, GAP, TAIL = 0.45, 0.08, 0.6
timeline, cues, t0 = [], [], 0.0
TTS = S + "/tts"
json.dump([s_ for b_, _, _ in SCENES for s_, _ in b_], open(f"{TMP}/lines.json", "w"), ensure_ascii=False)
subprocess.run([TTS + "/venv/bin/python", "-W", "ignore", TTS + "/tts_kokoro.py", f"{TMP}/lines.json", TMP, VOICE, str(SPEED)], check=True)
k = 0
for beats, fn, tds in SCENES:
    bt, cur = [], LEAD
    clips = []
    for say_txt, cap in beats:
        x = read_wav(f"{TMP}/vo{k:02d}.wav"); k += 1
        bt.append(cur); clips.append(x)
        cues.append((t0 + cur, t0 + cur + len(x) / SR, cap))
        cur += len(x) / SR + GAP
    dur = cur - GAP + TAIL
    timeline.append(dict(start=t0, dur=dur, bt=bt, fn=fn, clips=clips, tds=tds))
    t0 += dur
TOTAL = t0
N = int(math.ceil(TOTAL * FPS))

rng = np.random.default_rng(4)
def whoosh(n=int(0.5 * SR)):
    noise = rng.standard_normal(n).astype(np.float32)
    out, y = np.zeros(n, np.float32), 0.0
    for i in range(n):                                   # one-pole low-pass with a rising then falling cutoff
        a = 0.02 + 0.5 * math.sin(math.pi * i / n) ** 2
        y += a * (noise[i] - y); out[i] = y
    return out * np.hanning(n).astype(np.float32) * 0.9
def boom(n=int(0.6 * SR)):
    tt = np.arange(n) / SR
    return (np.sin(2 * math.pi * (70 - 30 * tt) * tt) * np.exp(-tt * 6)).astype(np.float32) * 0.8
WH, BO = whoosh(), boom()
mix = np.zeros(int((TOTAL + 1) * SR), np.float32)
def add(x, at, g=1.0):
    i = int(at * SR); mix[i:i + len(x)] += g * x[:len(mix) - i]
for sc in timeline:
    add(WH, max(0, sc["start"] - 0.12), 0.5)
    for b, x in zip(sc["bt"], sc["clips"]): add(x, sc["start"] + b, 1.0)
    for i in sc["tds"]: add(BO, sc["start"] + sc["bt"][i], 0.55)
def shaped_noise(n, lo, hi):
    """Pink-ish noise band-limited to lo..hi Hz, built in the frequency domain (fast for long buffers)."""
    spec = np.fft.rfft(rng.standard_normal(n).astype(np.float32))
    f = np.fft.rfftfreq(n, 1 / SR)
    gain = np.where((f >= lo) & (f <= hi), 1 / np.sqrt(np.maximum(f, 1)), 0) * np.exp(-((f - hi).clip(0) / 300) ** 2)
    x = np.fft.irfft(spec * gain, n).astype(np.float32)
    return x / (np.sqrt((x ** 2).mean()) + 1e-9)
vo_rms = np.sqrt((mix ** 2)[mix != 0].mean())
tt = np.arange(len(mix)) / SR
lfo = 0.75 + 0.15 * np.sin(2 * np.pi * 0.23 * tt) + 0.1 * np.sin(2 * np.pi * 0.61 * tt + 1.3)
mix += shaped_noise(len(mix), 150, 1600) * lfo * vo_rms * 0.07          # stadium murmur under everything
roar = shaped_noise(int(2.4 * SR), 300, 3200)
env = np.minimum(1, np.arange(len(roar)) / (0.25 * SR)) * np.exp(-np.maximum(0, np.arange(len(roar)) / SR - 0.4) * 1.6)
for sc in timeline:
    for i in sc["tds"]: add(roar * env * vo_rms * 0.55, sc["start"] + sc["bt"][i] + 0.15)   # crowd swell on each touchdown
mix /= max(1e-6, np.abs(mix).max() / 0.9)
with wave.open(f"{TMP}/mix.wav", "wb") as w_:
    w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR)
    w_.writeframes((mix[:int(TOTAL * SR)] * 32767).astype(np.int16).tobytes())


# ---------------------------------------------------------------- frames
def bg():
    img = Image.new("RGB", (W, H), DARK)
    d = ImageDraw.Draw(img)
    for y in range(H):
        c = int(14 + 14 * y / H); d.line([(0, y), (W, y)], fill=(c, c + 2, c + 8))
    for x in range(-H, W, 46):
        d.line([(x, H), (x + H, 0)], fill=(24, 27, 36), width=10)
    return img.convert("RGBA")
BG = bg()
tick_f = F(30)
_m = ImageDraw.Draw(BG)
tick_w = int(sum(_m.textlength(x, font=tick_f) + 90 for x in TICK_SEGS))
TICK = Image.new("RGBA", (tick_w * 2 + W, 56), (0, 0, 0, 255))
_td, _x = ImageDraw.Draw(TICK), 0
while _x < tick_w * 2 + W:
    for x_ in TICK_SEGS:
        _td.text((_x, 30), x_, font=tick_f, fill=WHITE, anchor="lm")
        _x += _m.textlength(x_, font=tick_f) + 45
        _td.polygon([(_x - 8, 44), (_x + 4, 12), (_x + 14, 12), (_x + 2, 44)], fill=RED)
        _x += 45

def chrome(img, d, gt):
    d.rectangle([0, 0, W, 70], fill=(5, 6, 9))
    d.rectangle([0, 0, 360, 70], fill=RED)
    d.text((24, 36), "BIG NEWS ZONE", font=F(30, "blk"), fill=WHITE, anchor="lm")
    if int(gt * 1.5) % 2 == 0: d.ellipse([384, 26, 402, 44], fill=RED)
    d.text((412, 36), "LIVE", font=F(34), fill=WHITE, anchor="lm")
    d.text((W - 30, 36), "WEEK 4 · 2026 · DONT TELL YOUR MOTHA", font=F(30), fill=GREY, anchor="rm")
    off = int(gt * 140) % tick_w
    img.alpha_composite(TICK.crop((off, 0, off + W - 150, 56)), (150, H - 56))
    d.rectangle([0, H - 56, 150, H], fill=YEL)
    d.text((75, H - 28), "SCORES", font=F(32), fill=ON_YEL, anchor="mm")

def wipe(img, t):
    if not 0 <= t < 0.5: return
    p = t / 0.5
    x = lerp(-1.25 * W, 1.25 * W, p)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(x - 300, H), (x + 120, 0), (x + 1000, 0), (x + 580, H)], fill=RED + (255,))
    od.polygon([(x - 360, H), (x + 60, 0), (x + 100, 0), (x - 320, H)], fill=YEL + (255,))
    od.text((x + 350, H / 2), "BIG NEWS ZONE", font=F(90), fill=WHITE + (255,), anchor="mm")
    img.alpha_composite(ov)

if os.environ.get("PREVIEW"):
    for spec in os.environ["PREVIEW"].split(","):
        si_, frac = spec.split(":")
        sc = timeline[int(si_)]
        tt = float(frac) * sc["dur"]
        img = BG.copy(); d = ImageDraw.Draw(img)
        sc["fn"](img, d, tt, sc["bt"]); chrome(img, d, sc["start"] + tt)
        img.convert("RGB").save(f"{S}/shots/z_{si_}_{frac}.png")
    print("scene starts", [round(x["start"], 1) for x in timeline], "total", round(TOTAL, 1)); raise SystemExit
# Phone-safe: H.264 Main@3.1 (every iPhone/Android/WhatsApp decoder), stereo 48 kHz AAC-LC, moov atom first for streaming
enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                        "-i", "-", "-i", f"{TMP}/mix.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-pix_fmt", "yuv420p",
                        "-profile:v", "main", "-level:v", "3.1", "-g", "60",
                        "-af", "acompressor=threshold=0.125:ratio=3:attack=5:release=150,loudnorm=I=-16:TP=-1.5:LRA=11",
                        "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
                        "-shortest", "-movflags", "+faststart", f"{OUT}/redzone.mp4"], stdin=subprocess.PIPE)
poster_at = timeline[1]["start"] + timeline[1]["bt"][6] + 0.6       # Ian, FINAL + FIRST WIN on screen
si = 0
for fno in range(N):
    gt = fno / FPS
    while si + 1 < len(timeline) and gt >= timeline[si + 1]["start"]: si += 1
    sc = timeline[si]
    img = BG.copy(); d = ImageDraw.Draw(img)
    sc["fn"](img, d, gt - sc["start"], sc["bt"])
    chrome(img, d, gt)
    wipe(img, gt - sc["start"] + 0.25 if si else 99)
    rgb = img.convert("RGB")
    if abs(gt - poster_at) < 0.5 / FPS: rgb.save(f"{OUT}/redzone-poster.jpg", quality=86)
    enc.stdin.write(rgb.tobytes())
enc.stdin.close(); assert enc.wait() == 0

fmt = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{s % 60:06.3f}"
with open(f"{OUT}/redzone.vtt", "w", encoding="utf-8") as f:
    f.write("WEBVTT\n\n")
    for n, (a, b, cap) in enumerate(cues, 1):
        f.write(f"{n}\n{fmt(a)} --> {fmt(b)}\n{cap}\n\n")
json.dump(dict(shown=SHOWN, captions=[c for _, _, c in cues], said=[s for sc in SCENES for s, _ in sc[0]], seconds=round(TOTAL, 2)),
          open(f"{TMP}/zone_text.json", "w"), ensure_ascii=False, indent=1)
print(f"rendered {N} frames, {TOTAL:.1f}s")
