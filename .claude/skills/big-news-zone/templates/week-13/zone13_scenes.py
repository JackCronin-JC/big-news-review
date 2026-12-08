# ---------------------------------------------------------------- data
BNR_DATA = os.environ.get("BNR_DATA") or os.path.join(os.getcwd(), ".bnr", "data")
FX = json.load(open(BNR_DATA + "/facts13.json"))
OD = json.load(open(BNR_DATA + "/odds13.json"))
EXACTD = json.load(open(BNR_DATA + "/exact13.json"))
TEAM = {int(k): v["team"] for k, v in FX["table"].items()}
games = [dict(win=dict(team=TEAM[r["win"]], actual=r["ws"]), lose=dict(team=TEAM[r["lose"]], actual=r["ls"])) for r in FX["results"]]
order = [dict(team=v["team"], w=v["w"], l=v["l"], pf=v["pf"]) for v in sorted(FX["table"].values(), key=lambda v: v["pos"])]
GLORY = sorted(OD["teams"].values(), key=lambda v: (-v["n_playoff"], -v["pf"]))
def gl_pct(v):
    if EXACTD["playoff"][v["nick"]]["clinched"]: return "IN"
    if EXACTD["playoff"][v["nick"]]["eliminated"]: return "OUT"
    p = 100 * v["n_playoff"] / OD["meta"]["n"]
    return ">99.9%" if p >= 99.95 else f"{p:.1f}%"
TICK_SEGS = (
    [f"FINAL  {NICK[g['win']['team']]} {g['win']['actual']:.2f}  {NICK[g['lose']['team']]} {g['lose']['actual']:.2f}" for g in games] +
    ["DARA 68.90 · THE LOWEST SCORE OF THE SEASON", "TOM WINS WITH 88.06 · THE LOWEST WINNING SCORE", "LEAGUE AVERAGE 108.41 · THE LOWEST OF THE SEASON",
     "JAKE LOSES AND GOES FROM 21.1% TO 42.7%", "JACK v GORVEL: 0.14 APART", "GORVEL ON TRADES: -106.80 · 9-0 SINCE THE FIRST"])
for _s in TICK_SEGS: seen(_s)


def robot(img, cx, cy, k=1.0, t=0.0):
    """Bot Hanson: an original boxy robot anchor (not anybody's likeness)."""
    lay = Image.new("RGBA", (240, 240), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    d.line([(120, 46), (120, 18)], fill=GREY, width=6)
    d.ellipse([108, 4, 132, 28], fill=RED if int(t * 3) % 2 == 0 else YEL)
    d.rounded_rectangle([34, 44, 206, 196], radius=26, fill=PANEL2, outline=WHITE, width=5)
    blink = 0.08 < (t % 3.1) < 0.2
    for ex in (86, 154):
        if blink: d.rectangle([ex - 20, 104, ex + 20, 110], fill=YEL)
        else: d.ellipse([ex - 20, 86, ex + 20, 126], fill=YEL)
    d.rounded_rectangle([78, 146, 162, 172], radius=8, fill=DARK)
    for gx in range(90, 160, 14): d.line([(gx, 150), (gx, 168)], fill=GREY, width=3)
    d.rectangle([20, 100, 34, 140], fill=GREY); d.rectangle([206, 100, 220, 140], fill=GREY)
    if k != 1.0: lay = lay.resize((int(240 * k), int(240 * k)), Image.BICUBIC)
    img.alpha_composite(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)))


def flash_bar(d, t, title, sub=None):
    if int(t * 4) % 2 == 0 or t > 1.2: d.rectangle([0, 92, W, 152], fill=RED)
    text(d, (W / 2, 124), title, F(56), WHITE, "mm")
    if sub: text(d, (W / 2, 186), sub, F(30), YEL, "mm")


def quad(img, d, t, bt, boxes):
    for n, (i, nm, ln, pts, hdr) in enumerate(boxes):
        x, y = 30 + (n % 2) * 625, 92 + (n // 2) * 282
        live = t >= bt[i]
        d.rectangle([x, y, x + 595, y + 266], fill=PANEL if live else (18, 20, 27), outline=YEL if live and t - bt[i] < 1.2 else None, width=5)
        tag(d, x, y, hdr, F(28), RED, WHITE, pad=10)
        text(d, (x + 22, y + 70), nm, F(54), WHITE if live else GREY)
        text(d, (x + 24, y + 140), ln, F(24, "nar"), GREY)
        d.text((x + 575, y + 250), f"{count(0, pts, t - bt[i]):.2f}" if live else "—", font=F(110), fill=(RED if pts < 1 else YEL) if live else GREY, anchor="rs")
        seen(f"{pts:.2f}")


def banner(img, t, t0, big, small, col=YEL, fg=ON_YEL):
    a = int(240 * ease((t - t0) / 0.3))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.polygon([(0, 300), (W, 270), (W, 440), (0, 470)], fill=col + (a,))
    od.text((W / 2, 345), seen(big), font=F(84), fill=fg + (a,), anchor="mm")
    od.text((W / 2, 415), seen(small), font=F(40), fill=fg + (a,), anchor="mm")
    img.alpha_composite(ov)


def panel_row(d, y, i, t, bt, nm, meta, v, col=YEL, h=118):
    if t < bt[i]: return
    d.rectangle([110, y, 1170, y + h], fill=PANEL)
    text(d, (132, y + 12), nm, F(50))
    text(d, (134, y + 74), meta, F(24, "nar"), GREY)
    d.text((1150, y + h - 16), seen(v), font=F(80), fill=col, anchor="rs")


# ---------------------------------------------------------------- scenes: (beats [(say, caption)], draw(img, d, t, bt), touchdown beats)
def s_intro(img, d, t, bt):
    robot(img, W / 2, 168, lerp(0.6, 0.8, ease(t / 0.6)), t)
    k = lerp(1.35, 1.0, ease(t / 0.7))
    lay = Image.new("RGBA", (1100, 200), (0, 0, 0, 0))
    ImageDraw.Draw(lay).text((550, 100), seen("BIG NEWS ZONE"), font=F(150), fill=WHITE + (255,), anchor="mm")
    lay = lay.resize((int(1100 * k), int(200 * k)), Image.BICUBIC)
    img.alpha_composite(lay, (int(W / 2 - lay.width / 2), int(330 - lay.height / 2)))
    d.rectangle([W / 2 - 420 * ease(t / 0.8), 410, W / 2 + 420 * ease(t / 0.8), 420], fill=RED)
    if t >= bt[0] + 1.2: text(d, (W / 2, 462), "WITH BOT HANSON · AI ANCHOR", F(52), YEL, "mm")
    if t >= bt[1]: text(d, (W / 2, 520), "THE WEEK 13 WHIP-AROUND · LEAGUE AVERAGE 108.41 · THE LOWEST OF THE SEASON", F(26, "nar"), GREY, "mm")
    if t >= bt[2]: stamp(img, W / 2, 595, "ONE WEEK LEFT!", 64, RED, WHITE, t - bt[2], angle=-4)

INTRO = ([("Welcome back to the Big News Zone! I'm Bot Hanson, and that was the quietest week of the season.",
           "Welcome back to the Big News Zone! I'm Bot Hanson, and that was the quietest week of the season."),
          ("Week thirteen. The league averaged one hundred and eight point four one. The lowest of the whole season.",
           "Week 13. The league averaged 108.41. The lowest of the whole season."),
          ("One week left. Two places. Five teams in the hunt. Let's go!", "One week left. Two places. Five teams in the hunt. Let's go!")], s_intro, [])

def s_chase(img, d, t, bt):
    if t < bt[3]:
        strap(d, "STORY OF THE WEEK · JACK v JAKE")
        panel_row(d, 180, 1, t, bt, "JA'MARR CHASE · WR · FOR JACK", "JAKE'S OLD RECEIVER, AGAINST JAKE", "30.20")
        panel_row(d, 318, 2, t, bt, "JUSTIN JEFFERSON · WR · FOR JACK", "THE BEST SCORE OF THE WEEK", "43.90")
        if t < bt[1]: stamp(img, W / 2, 360, "JACK v JAKE", 72, RED, WHITE, t, angle=0)
        return
    strap(d, "FINAL · JACK v JAKE")
    j = count(0, 158.98, t - bt[3]) if t < bt[3] + 0.9 else 158.98
    score_row(d, 170, "JACK", "KANSASKEEFKINGS", j, YEL, YEL)
    score_row(d, 290, "JAKE", "X GON' GIBBS IT TO YA", 128.62, RED, GREY)
    seen("158.98"); seen("128.62")
    if t >= bt[4]:
        d.rectangle([150, 420, 1130, 500], fill=PANEL2)
        text(d, (W / 2, 460), "LEFT ON JAKE'S BENCH: 0.00", F(54), WHITE, "mm")
    if t >= bt[5]: banner(img, t, bt[5], "JAKE'S CHANCE: 21.1% TO 42.7%", "LOST, AND THE ODDS DOUBLED")

CHASE = ([("Story of the week. Jack against Jake, the first meeting since the trade.", "Story of the week. Jack against Jake, the first meeting since the trade."),
          ("Ja'Marr Chase, Jake's old receiver, scores thirty point two for Jack!", "Ja'Marr Chase, Jake's old receiver, scores 30.20 for Jack!"),
          ("Justin Jefferson adds forty-three point nine, the best score of the week.", "Justin Jefferson adds 43.90, the best score of the week."),
          ("Jack finishes on one fifty-eight point nine eight. Jake, one twenty-eight point six two.", "Jack finishes on 158.98. Jake, 128.62."),
          ("And Jake did nothing wrong. Jake left zero point zero zero on the bench.", "And Jake did nothing wrong. Jake left 0.00 on the bench."),
          ("So Jake lost, and Jake's playoff chance went from twenty-one point one percent to forty-two point seven!",
           "So Jake lost, and Jake's playoff chance went from 21.1% to 42.7%!")], s_chase, [1])

def s_dara(img, d, t, bt):
    flash_bar(d, t, "MANAGER OF THE WEEK (DEROGATORY)", "DARA · THE ICE AGE")
    boxes = [(1, "DARA'S TOTAL", "THE LOWEST SCORE BY ANYONE ALL SEASON", "68.90", RED),
             (2, "JAYDEN DANIELS", "STARTED AT QB · FOUR PASSES, NONE COMPLETED", "0.40", RED),
             (3, "LADD McCONKEY", "ON DARA'S BENCH", "18.20", YEL),
             (4, "PLAYOFF CHANCE", "DOWN FROM 44.0%", "4.5%", RED)]
    for n, (i, nm, meta, v, col) in enumerate(boxes):
        if t < bt[i]: continue
        x, y = 30 + (n % 2) * 625, 210 + (n // 2) * 186
        d.rectangle([x, y, x + 595, y + 170], fill=PANEL)
        text(d, (x + 22, y + 14), nm, F(48))
        text(d, (x + 24, y + 76), meta, F(22, "nar"), GREY)
        d.text((x + 575, y + 160), seen(v), font=F(78), fill=col, anchor="rs")
    if t >= bt[5]: stamp(img, W / 2, 622, "NEEDS A MAMMOTH", 52, RED, WHITE, t - bt[5], angle=-3)

DARA = ([("Manager of the week, derogatory. Dara, in the ice age.", "Manager of the week, derogatory. Dara, in the ice age."),
         ("Sixty-eight point nine zero. The lowest score by anyone, all season.", "68.90. The lowest score by anyone, all season."),
         ("Jayden Daniels started at quarterback. Four passes, none completed. Zero point four.", "Jayden Daniels started at quarterback. Four passes, none completed. 0.40."),
         ("Ladd McConkey scored eighteen point two on Dara's bench.", "Ladd McConkey scored 18.20 on Dara's bench."),
         ("Dara's playoff chance fell from forty-four point zero percent to four point five.", "Dara's playoff chance fell from 44.0% to 4.5%."),
         ("Dara now needs a mammoth.", "Dara now needs a mammoth.")], s_dara, [])

def s_tate(img, d, t, bt):
    flash_bar(d, t, "TATE EXPECTATIONS", "CONOR · THE BENCH THAT COST A GAME")
    panel_row(d, 200, 1, t, bt, "CARNELL TATE · BENCHED", "THE MOST ANYONE LEFT ON A BENCH", "31.70", col=RED, h=110)
    panel_row(d, 322, 2, t, bt, "KHALIL SHAKIR · BENCHED", "ALSO ON CONOR'S BENCH", "20.00", col=RED, h=110)
    if t >= bt[3]:
        d.rectangle([110, 446, 1170, 556], fill=PANEL2)
        text(d, (132, 462), "BEST LINEUP", F(40), GREY)
        d.text((640, 540), seen("122.80"), font=F(80), fill=GREEN, anchor="rs")
        text(d, (700, 462), "SCODY'S SCORE", F(40), GREY)
        d.text((1150, 540), seen("117.92"), font=F(80), fill=WHITE, anchor="rs")
    if t >= bt[4]: stamp(img, W / 2, 610, "WOULD HAVE WON", 52, RED, WHITE, t - bt[4], angle=-3)

TATE = ([("Tate expectations. Conor benched Carnell Tate, again.", "Tate expectations. Conor benched Carnell Tate, again."),
         ("Tate scored thirty-one point seven on the bench.", "Tate scored 31.70 on the bench."),
         ("Khalil Shakir scored twenty point zero zero, also on the bench.", "Khalil Shakir scored 20.00, also on the bench."),
         ("Conor's best possible lineup: one twenty-two point eight. Scody scored one seventeen point nine two.",
          "Conor's best possible lineup: 122.80. Scody scored 117.92."),
         ("Conor lost. It was the only bench that cost a game.", "Conor lost. It was the only bench that cost a game.")], s_tate, [])

def s_low(img, d, t, bt):
    strap(d, "THE LOWEST WINNING SCORE OF THE SEASON")
    j = count(0, 88.06, t - bt[0]) if t < bt[0] + 0.9 else 88.06
    score_row(d, 150, "TOM", "THE MIGHTY BLUES", j, GREEN, YEL)
    score_row(d, 270, "HEGS", "THEHEGS", 81.52, RED, GREY)
    seen("88.06"); seen("81.52")
    if t >= bt[1]:
        d.rectangle([150, 400, 1130, 470], fill=PANEL2)
        text(d, (180, 416), "TOM'S KICKER · CAM LITTLE", F(40), WHITE)
        d.text((1100, 462), seen("-1.00"), font=F(64), fill=RED, anchor="rs")
    if t >= bt[2]:
        d.rectangle([150, 484, 1130, 554], fill=PANEL2)
        text(d, (180, 500), "HEGS'S BENCH · FIVE ON A BYE", F(40), WHITE)
        d.text((1100, 546), seen("0.00"), font=F(64), fill=YEL, anchor="rs")
    if t >= bt[3]: stamp(img, W / 2, 616, "HEGS: >99.9% TO MAKE IT", 48, GREEN, WHITE, t - bt[3], angle=-2)

LOW = ([("The lowest winning score of the season. Tom, eighty-eight point oh six.", "The lowest winning score of the season. Tom, 88.06."),
        ("Tom's kicker, Cam Little, scored minus one. Tom won anyway.", "Tom's kicker, Cam Little, scored -1.00. Tom won anyway."),
        ("Tom beat Hegs, eighty-one point five two, and for once nobody can blame the bench. Hegs's bench scored zero point zero zero, with five players on a bye.",
         "Tom beat Hegs, 81.52, and for once nobody can blame the bench. Hegs's bench scored 0.00, with five players on a bye."),
        ("And Hegs is still above ninety-nine point nine percent to make the playoffs. The table doesn't lie. It just doesn't count.",
         "And Hegs is still above 99.9% to make the playoffs. The table doesn't lie. It just doesn't count.")], s_low, [])

def s_dano(img, d, t, bt):
    flash_bar(d, t, "CLINCHED, SOMEHOW", "DANO · A PLAYOFF PLACE")
    panel_row(d, 206, 1, t, bt, "DANO'S POINTS", "THE NINTH-MOST IN THE LEAGUE", "1433.42", col=YEL, h=110)
    panel_row(d, 330, 2, t, bt, "DANO'S ALL-PLAY RECORD", "EVERY TEAM AGAINST EVERY OTHER TEAM, EVERY WEEK", "38-79", col=RED, h=110)
    if t < bt[1]: stamp(img, W / 2, 380, "DANO IS IN", 80, GREEN, WHITE, t, angle=-3)
    if t >= bt[3]: stamp(img, W / 2, 540, "NOTHING MATTERS. IT'S A GIFT.", 56, GREEN, WHITE, t - bt[3], angle=-2)

DANO = ([("Dano is in. Clinched, mathematically.", "Dano is in. Clinched, mathematically."),
         ("Dano has fourteen thirty-three point four two points. Only the ninth-most in the league.", "Dano has 1433.42 points. Only the ninth-most in the league."),
         ("Dano's all-play record, every team against every other team every week: thirty-eight and seventy-nine.", "Dano's all-play record, every team against every other team every week: 38-79."),
         ("Nothing matters, for Dano. It's a gift.", "Nothing matters, for Dano. It's a gift.")], s_dano, [])

def s_ledger(img, d, t, bt):
    flash_bar(d, t, "TRADE TALK", "GORVEL AND THE FOUR TRADES OF THE SEASON")
    panel_row(d, 206, 1, t, bt, "GORVEL'S THREE TRADES", "STILL BEHIND ON ALL THREE · ON POINTS", "-106.80", col=RED, h=110)
    panel_row(d, 330, 2, t, bt, "THIS WEEK THE MACHINE RAN BACKWARDS", "GORVEL WON TWO OF THE THREE ON THE WEEK", "+19.44", col=GREEN, h=110)
    if t >= bt[3]: stamp(img, W / 2, 540, "GORVEL SINCE THE FIRST: 9-0", 56, GREEN, WHITE, t - bt[3], angle=-2)

LEDGER = ([("Trade talk! Four trades this season, and Gorvel is in three of them.", "Trade talk! Four trades this season, and Gorvel is in three of them."),
           ("Gorvel is still behind on all three. Minus one hundred and six point eight zero.", "Gorvel is still behind on all three: -106.80."),
           ("But this week the trade machine ran backwards. Nineteen point four four points back.", "But this week the trade machine ran backwards: +19.44."),
           ("And since the first trade, Gorvel is nine and oh. Gorvel loses the deals and wins the games.", "And since the first trade, Gorvel is 9-0. Gorvel loses the deals and wins the games.")], s_ledger, [])

def s_hunt(img, d, t, bt):
    d.rectangle([0, 82, W, 132], fill=YEL)
    text(d, (40, 92), "ROAD TO GLORY · IN THE HUNT", F(42), ON_YEL)
    right = "JACK v GORVEL: 0.14 APART · FOR THE 1 SEED" if t >= bt[1] else "ONE WEEK LEFT · 100,000 SIMULATED FINISHES"
    text(d, (W - 40, 96), right, F(30), ON_YEL, "ra")
    group = {"Gorvel": 1, "Jack": 1, "Hegs": 2, "Tom": 2, "Dano": 2, "Jake": 2, "Conor": 2, "Scody": 3, "Dara": 3, "Ian": 3}
    x0, x1 = 330, 1040
    for n, v in enumerate(GLORY):
        y = 146 + n * 50
        b = group[v["nick"]]
        on = t >= bt[b]
        cur = on and t < bt[b + 1]
        d.rectangle([40, y, W - 40, y + 44], fill=PANEL2 if cur else PANEL)
        text(d, (58, y + 6), v["nick"].upper(), F(36), WHITE if on else GREY)
        text(d, (232, y + 6), f"{v['wins']}-{v['losses']}", F(36), GREY)
        d.rectangle([x0, y + 10, x1, y + 34], fill=(46, 52, 66))
        if on:
            lab = gl_pct(v)
            p = 100.0 if lab == "IN" else (0.0 if lab == "OUT" else 100 * v["n_playoff"] / OD["meta"]["n"])
            d.rectangle([x0, y + 10, x0 + (x1 - x0) * p / 100 * ease((t - bt[b]) / 0.6), y + 34], fill=GREEN if lab == "IN" else YEL)
            d.text((W - 58, y + 6), seen(lab), font=F(36), fill=RED if lab == "OUT" else WHITE, anchor="ra")
    if t >= bt[4]: banner(img, t, bt[4], "NEW: IN THE HUNT", "EVERY TEAM IN THE HUNT GETS A HUNT OF ITS OWN")

HUNT = ([("Road to Glory! One week left, two places, and five teams in the hunt.", "Road to Glory! One week left, two places, and five teams in the hunt."),
         ("Jack and Gorvel are zero point one four points apart, and they play each other for the one seed.",
          "Jack and Gorvel are 0.14 points apart, and they play each other for the 1 seed."),
         ("Hegs is above ninety-nine point nine percent. Jake, forty-two point seven. Conor, twenty-seven point three.",
          "Hegs is above 99.9%. Jake, 42.7%. Conor, 27.3%."),
         ("Scody, twenty-five point five. Dara, four point five. And Scody against Jake is a knockout. The loser is out.",
          "Scody, 25.5%. Dara, 4.5%. And Scody against Jake is a knockout. The loser is out."),
         ("And every team in the hunt gets a hunt of its own, with animals, on the new In the Hunt page.",
          "And every team in the hunt gets a hunt of its own, with animals, on the new In the Hunt page.")], s_hunt, [])

def s_wrap(img, d, t, bt):
    text(d, (40, 96), "FINAL SCORES · WEEK 13", F(40), YEL)
    for n, g in enumerate(games):
        y = 150 + n * 92
        d.rectangle([40, y, 640, y + 80], fill=PANEL)
        text(d, (58, y + 10), NICK[g["win"]["team"]], F(40))
        d.text((620, y + 40), f"{g['win']['actual']:.2f}", font=F(40), fill=YEL, anchor="rs")
        text(d, (58, y + 50), NICK[g["lose"]["team"]], F(26, "nar"), GREY)
        d.text((620, y + 74), f"{g['lose']['actual']:.2f}", font=F(28), fill=GREY, anchor="rs")
        seen(f"{g['win']['actual']:.2f}"); seen(f"{g['lose']['actual']:.2f}")
    text(d, (690, 96), "THE TABLE", F(40), YEL)
    hi = [(1, TEAM[2], YEL), (1, TEAM[1], GREEN), (2, TEAM[6], YEL), (3, TEAM[3], RED), (3, TEAM[8], RED)]
    for n, s in enumerate(order):
        y = 148 + n * 47
        lit = next((col for b, tm, col in hi if tm == s["team"] and t >= bt[b]), None)
        d.rectangle([690, y, 1240, y + 41], fill=lit or PANEL)
        fg = ON_YEL if lit == YEL else WHITE
        text(d, (704, y + 8), f"{n + 1}  {NICK[s['team']]}", F(34), fg)
        text(d, (1030, y + 8), f"{s['w']}-{s['l']}", F(34), fg)
        d.text((1226, y + 8), seen(f"{s['pf']:.2f}"), font=F(34), fill=fg, anchor="ra")
    if t >= bt[4]:
        a = int(235 * ease((t - bt[4]) / 0.3))
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle([0, 230, W, 470], fill=RED + (a,))
        od.text((W / 2, 320), seen("DON'T TELL YOUR MOTHA"), font=F(120), fill=WHITE + (a,), anchor="mm")
        od.text((W / 2, 420), seen("BOT HANSON · BIG NEWS ZONE · SEE YOU IN WEEK 14"), font=F(40), fill=YEL + (a,), anchor="mm")
        img.alpha_composite(ov)

WRAP = ([("That's the whip-around!", "That's the whip-around!"),
         ("Jack: beat Gorvel by zero point one five or more. Gorvel: beat Jack by anything.", "Jack: beat Gorvel by 0.15 or more. Gorvel: beat Jack by anything."),
         ("Conor: start Carnell Tate. Start Carnell Tate. Start Carnell Tate.", "Conor: start Carnell Tate. Start Carnell Tate. Start Carnell Tate."),
         ("And Ian plays Dara. If Ian wins, Dara is out.", "And Ian plays Dara. If Ian wins, Dara is out."),
         ("For Bot Hanson and the Big News Zone: don't tell your motha!", "For Bot Hanson and the Big News Zone: don't tell your motha!")], s_wrap, [])

SCENES = [INTRO, CHASE, DARA, TATE, LOW, DANO, LEDGER, HUNT, WRAP]
