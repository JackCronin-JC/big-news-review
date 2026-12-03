# ---------------------------------------------------------------- data
BNR_DATA = os.environ.get("BNR_DATA") or os.path.join(os.getcwd(), ".bnr", "data")
FX = json.load(open(BNR_DATA + "/facts12.json"))
OD = json.load(open(BNR_DATA + "/odds12.json"))
EXACTD = json.load(open(BNR_DATA + "/exact12.json"))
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
    ["GIBBS 53.20 · FOR TOM", "THE LEFTOVERS: 209.92 ON BENCHES", "GORVEL ON TRADES: 0 OF 3 · ON RESULTS: 8-0",
     "ROAD TO GLORY: JAKE 21.1%, UP FROM 1.8%", "CONOR 109.36 · THE LOWEST SCORE OF THE WEEK"])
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
    if t >= bt[1]: text(d, (W / 2, 520), "THE WEEK 12 WHIP-AROUND · PLUS THE TWO WEEKS WE MISSED", F(26, "nar"), GREY, "mm")
    if t >= bt[2]: stamp(img, W / 2, 595, "LET'S GO!", 64, RED, WHITE, t - bt[2], angle=-4)

INTRO = ([("Welcome back to the Big News Zone! I'm Bot Hanson, and I have been away for two weeks.",
           "Welcome back to the Big News Zone! I'm Bot Hanson, and I have been away for two weeks."),
          ("The robot missed Weeks ten and eleven. The league did not miss the robot. It just kept playing.",
           "The robot missed Weeks 10 and 11. The league did not miss the robot. It just kept playing."),
          ("Let's go!", "Let's go!")], s_intro, [])

def s_lost(img, d, t, bt):
    quad(img, d, t, bt, [(1, "JAKE BEATS DARA", "WEEK 10 · 165.76 TO 164.46", 1.30, "PHOTO FINISH"),
                         (2, "CONOR BEATS JACK", "WEEK 11 · 123.76 TO 122.36", 1.40, "PHOTO FINISH, AGAIN"),
                         (3, "PATRICK MAHOMES", "RELEASED BY TOM · CLAIMED BY CONOR", 36.42, "WEEK 10 · THE EX"),
                         (4, "ALVIN KAMARA", "GORVEL KEPT KAMARA FOR TWO HOURS, NINE MINUTES", 16.40, "WEEK 10 · FOR NOBODY")])
    if t < bt[1]: stamp(img, W / 2, 372, "PREVIOUSLY · THE LOST EPISODES", 60, RED, WHITE, t, angle=0)

LOST = ([("Previously, on the Big News Zone. Weeks ten and eleven, the lost episodes.",
          "Previously, on the Big News Zone. Weeks 10 and 11, the lost episodes."),
         ("Week ten. Jake beats Dara by one point three!", "Week 10. Jake beats Dara by 1.30!"),
         ("Week eleven. Conor beats Jack by one point four!", "Week 11. Conor beats Jack by 1.40!"),
         ("Tom released Patrick Mahomes. Conor claimed Mahomes the next day. Thirty-six point four two, for Conor.",
          "Tom released Patrick Mahomes. Conor claimed Mahomes the next day. 36.42, for Conor."),
         ("And Gorvel claimed Alvin Kamara, then released Kamara two hours and nine minutes later. Sixteen point four, for nobody.",
          "And Gorvel claimed Alvin Kamara, then released Kamara two hours and nine minutes later. 16.40, for nobody.")], s_lost, [1, 2])

def s_gibbs(img, d, t, bt):
    quad(img, d, t, bt, [(1, "JAHMYR GIBBS", "RB · DET · 205 RUSHING YARDS · THREE TOUCHDOWNS", 53.20, "TOM · RB1"),
                         (2, "DEVONTA SMITH", "WR · PHI · 11 CATCHES · 200 YARDS", 46.00, "DANO · WR1"),
                         (3, "JAVONTE WILLIAMS", "RB · DAL · THREE TOUCHDOWNS", 34.30, "JACK"),
                         (4, "SAQUON BARKLEY", "RB · PHI · TEN SNAPS · SEVEN YARDS", 0.70, "SCODY")])
    if t < bt[1]: stamp(img, W / 2, 372, "THANKSGIVING · THE QUAD BOX", 64, RED, WHITE, t, angle=0)
    if t >= bt[5]: banner(img, t, bt[5], "X GON' GIBBS IT TO TOM", "53.20 · THE BEST START BY ANYONE THIS SEASON")

GIBBS = ([("Now, Thanksgiving. Two games, a hundred and fifty-one points. Let's go to the quad box.",
           "Now, Thanksgiving. Two games, 151 points. Let's go to the quad box."),
          ("Jahmyr Gibbs! Two hundred and five yards, three touchdowns, fifty-three point two!", "Jahmyr Gibbs! 205 yards, three touchdowns, 53.20!"),
          ("DeVonta Smith! Two hundred yards, forty-six!", "DeVonta Smith! 200 yards, 46.00!"),
          ("Javonte Williams, three touchdowns, thirty-four point three, for Jack!", "Javonte Williams, three touchdowns, 34.30, for Jack!"),
          ("And Saquon Barkley. Ten snaps, seven yards, zero point seven, for Scody.", "And Saquon Barkley. Ten snaps, seven yards, 0.70, for Scody."),
          ("Fifty-three point two is the best score by any starter this season. It went to Tom. Jake's team is called Ex Gon Gibbs It To Ya. Ex Gon Gibbs it to Tom.",
           "53.20 is the best score by any starter this season. It went to Tom. Jake's team is called X Gon' Gibbs It To Ya. X Gon' Gibbs it to Tom.")], s_gibbs, [1, 2, 3])

def s_gorvel(img, d, t, bt):
    if t < bt[3]:
        strap(d, "GAME BALL · GORVEL v DANO")
        panel_row(d, 180, 1, t, bt, "RHAMONDRE STEVENSON · RB", "THREE RUSHING TOUCHDOWNS, ONE RECEIVING", "43.00")
        panel_row(d, 318, 2, t, bt, "BUCKY IRVING · RB", "MONDAY NIGHT, IN TAMPA BAY", "33.70")
        if t < bt[1]: stamp(img, W / 2, 360, "GORVEL v DANO", 72, RED, WHITE, t, angle=0)
        return
    strap(d, "FINAL · GORVEL v DANO")
    j = count(0, 159.54, t - bt[3]) if t < bt[3] + 0.9 else 159.54
    score_row(d, 170, "GORVEL", "2001 NEW YORK JETS · NOW 10-2", j, YEL, YEL)
    score_row(d, 290, "DANO", "67.40 FROM ONE THANKSGIVING GAME", 125.14, RED, GREY)
    seen("159.54"); seen("125.14"); seen("67.40")
    stamp(img, W / 2, 436, "THE TOP SCORE OF WEEK 12", 44, GREEN, WHITE, t - bt[3], angle=-2)
    if t >= bt[5]:
        d.rectangle([150, 478, 1130, 562], fill=PANEL2)
        text(d, (W / 2, 520), "EIGHT WINS IN A ROW · BYE CLINCHED", F(56), WHITE, "mm")

GORVEL = ([("Game ball. Gorvel against Dano.", "Game ball. Gorvel against Dano."),
           ("Rhamondre Stevenson, four touchdowns, forty-three!", "Rhamondre Stevenson, four touchdowns, 43.00!"),
           ("Bucky Irving, thirty-three point seven.", "Bucky Irving, 33.70."),
           ("Gorvel finishes on one fifty-nine point five four, the top score of the week.", "Gorvel finishes on 159.54, the top score of the week."),
           ("Dano had sixty-seven point four from one Thanksgiving game, and lost by thirty-four point four.",
            "Dano had 67.40 from one Thanksgiving game, and lost by 34.40."),
           ("Gorvel: ten and two, eight in a row, and a bye, clinched.", "Gorvel: 10-2, eight in a row, and a bye, clinched.")], s_gorvel, [1])

def s_ledger(img, d, t, bt):
    flash_bar(d, t, "TRADE TALK · THE FINAL LEDGER", "THE DEADLINE HAS PASSED")
    rows = [(1, "WEEK 5 · GORVEL v DARA", "MCCONKEY AND WARREN FOR McLAURIN AND DOWNS", "-14.00"),
            (2, "WEEK 7 · GORVEL v DARA", "PICKENS FOR EVANS", "-73.70"),
            (3, "WEEK 10 · GORVEL v TOM", "LAWRENCE FOR CHARBONNET", "-38.54")]
    for n, (i, nm, meta, v) in enumerate(rows):
        panel_row(d, 206 + n * 122, i, t, bt, nm, meta, v, col=RED, h=110)
        seen(v.lstrip("-"))
    if t >= bt[4]:
        stamp(img, 380, 614, "GORVEL: -126.24", 48, RED, WHITE, t - bt[4], angle=-3)
        stamp(img, 920, 614, "RECORD SINCE: 8-0", 48, GREEN, WHITE, t - bt[4] - 0.6, angle=-3)
        seen("126.24"); seen("8-0")

LEDGER = ([("Trade talk! The deadline has passed. Gorvel made three trades.", "Trade talk! The deadline has passed. Gorvel made three trades."),
           ("Lost the first one by fourteen.", "Lost the first one by 14.00."),
           ("Lost the second by seventy-three point seven.", "Lost the second by 73.70."),
           ("Lost the third by thirty-eight point five four.", "Lost the third by 38.54."),
           ("That's a hundred and twenty-six point two four, all gone. And since the first trade, Gorvel's record is eight and oh.",
            "That's 126.24, all gone. And since the first trade, Gorvel's record is 8-0."),
           ("Gorvel loses the deals and wins the games. This robot cannot explain it, and has stopped trying.",
            "Gorvel loses the deals and wins the games. This robot cannot explain it, and has stopped trying.")], s_ledger, [])

def s_trade(img, d, t, bt):
    flash_bar(d, t, "BREAKING · THE TRADE TRACKER", "WEEK 8 OF THE GREATEST TRADE IN THE HISTORY OF TRADES")
    sides = [(1, 80, "JACK'S THREE · SINCE THE DEAL", "CHASE · LaPORTA · SWIFT", 343.10, "114.37"),
             (2, 680, "JAKE'S TWO · SINCE THE DEAL", "COOK · FLOWERS", 259.40, "129.70")]
    for i, x, hdr, who, tot, per in sides:
        if t < bt[i]: continue
        y0 = 222 + 24 * (1 - ease((t - bt[i]) / 0.3))
        d.rectangle([x, y0, x + 520, y0 + 262], fill=PANEL)
        tag(d, x, y0, hdr, F(30), YEL, ON_YEL, pad=12)
        text(d, (x + 20, y0 + 66), who, F(36), WHITE)
        d.text((x + 500, y0 + 180), f"{count(0, tot, t - bt[i]):.2f}", font=F(90), fill=YEL, anchor="rs")
        seen(f"{tot:.2f}")
        if t >= bt[3]:
            text(d, (x + 20, y0 + 206), "PER PLAYER", F(30, "nar"), GREY)
            d.text((x + 500, y0 + 248), seen(per), font=F(46), fill=GREEN if i == 2 else WHITE, anchor="rs")
    if t >= bt[2] and t < bt[3]: stamp(img, W / 2, 540, "JACK LEADS BY 83.70", 48, GREEN, WHITE, t - bt[2], angle=-2)
    if t >= bt[4]:
        d.rectangle([80, 520, 1200, 576], fill=PANEL2)
        text(d, (100, 530), "WEEK 13 · JACK v JAKE", F(40), YEL)
        text(d, (1180, 530), "JAKE: WIN 50.1% · LOSE 7.5%", F(40), WHITE, "ra")
        seen("83.70"); seen("50.1%"); seen("7.5%")

TRADE = ([("And the greatest trade in the history of trades. Week eight.", "And the greatest trade in the history of trades. Week 8."),
          ("Jack's three: three forty-three point one since the deal.", "Jack's three: 343.10 since the deal."),
          ("Jake's two: two fifty-nine point four. Jack leads by eighty-three point seven.", "Jake's two: 259.40. Jack leads by 83.70."),
          ("But per player? Jake, one twenty-nine point seven. Jack, one fourteen point three seven. Jake wins per player. Tremendous.",
           "But per player? Jake, 129.70. Jack, 114.37. Jake wins per player. Tremendous."),
          ("And in Week thirteen, it's Jack against Jake. Win, and Jake goes to fifty point one percent. Lose, seven point five.",
           "And in Week 13, it's Jack against Jake. Win, and Jake goes to 50.1%. Lose, 7.5%.")], s_trade, [])

def s_tomqb(img, d, t, bt):
    flash_bar(d, t, "TWO QUARTERBACKS, THREE WRONG ANSWERS")
    rows = [(1, "WEEK 10 · STARTED BRYCE YOUNG", "8.10 · LAWRENCE 27.78 ON THE BENCH", "19.68"),
            (2, "WEEK 11 · STARTED TREVOR LAWRENCE", "13.74 · YOUNG 15.96 ON THE BENCH", "2.22"),
            (3, "WEEK 12 · STARTED TREVOR LAWRENCE", "16.42 · YOUNG 21.16 ON THE BENCH", "4.74")]
    for n, (i, nm, meta, v) in enumerate(rows):
        panel_row(d, 190 + n * 128, i, t, bt, nm, meta, v, col=RED, h=112)
    if t >= bt[4]: stamp(img, W / 2, 620, "WRONG BY 26.64 IN ALL", 56, RED, WHITE, t - bt[4], angle=-3)

TOMQB = ([("Tom traded for Trevor Lawrence. Tom already had Bryce Young. Two quarterbacks.",
           "Tom traded for Trevor Lawrence. Tom already had Bryce Young. Two quarterbacks."),
          ("Week ten: Tom started Young, eight point one. Lawrence on the bench, twenty-seven point seven eight.",
           "Week 10: Tom started Young, 8.10. Lawrence on the bench, 27.78."),
          ("Week eleven: Tom started Lawrence. Young scored more.", "Week 11: Tom started Lawrence. Young scored more."),
          ("Week twelve: Tom started Lawrence. Young scored more. Again.", "Week 12: Tom started Lawrence. Young scored more. Again."),
          ("Three weeks, three wrong answers, twenty-six point six four points. With only two quarterbacks, that takes real skill.",
           "Three weeks, three wrong answers, 26.64 points. With only two quarterbacks, that takes real skill.")], s_tomqb, [])

def s_dara(img, d, t, bt):
    flash_bar(d, t, "MANAGER OF THE WEEK (DEROGATORY)", "DARA · THE TIGHT END CAROUSEL")
    boxes = [(1, "STEELERS' DEFENCE", "RELEASED ON WEDNESDAY · TWO TOUCHDOWNS ON FRIDAY", "32.00", RED),
             (2, "MICHAEL MAYER", "RELEASED BY DARA · SIGNED BY HEGS, 91 MINUTES BEFORE", "18.30", RED),
             (3, "CHIG OKONKWO", "STARTED BY DARA", "6.80", YEL),
             (4, "TYLER WARREN", "ON DARA'S BENCH ALL ALONG", "12.30", YEL)]
    for n, (i, nm, meta, v, col) in enumerate(boxes):
        if t < bt[i]: continue
        x, y = 30 + (n % 2) * 625, 210 + (n // 2) * 186
        d.rectangle([x, y, x + 595, y + 170], fill=PANEL)
        text(d, (x + 22, y + 14), nm, F(48))
        text(d, (x + 24, y + 76), meta, F(22, "nar"), GREY)
        d.text((x + 575, y + 160), seen(v), font=F(78), fill=col, anchor="rs")
    if t >= bt[5]: stamp(img, W / 2, 622, "LOST BY 29.82", 52, RED, WHITE, t - bt[5], angle=-3)

DARA = ([("Manager of the week, derogatory. Dara, and the tight end carousel.", "Manager of the week, derogatory. Dara, and the tight end carousel."),
         ("Wednesday: Dara released the Steelers' defence. Friday: the Steelers scored thirty-two.",
          "Wednesday: Dara released the Steelers' defence. Friday: the Steelers scored 32.00."),
         ("Dara also released Michael Mayer. Hegs signed Mayer ninety-one minutes before kick-off. Eighteen point three, for Hegs.",
          "Dara also released Michael Mayer. Hegs signed Mayer 91 minutes before kick-off. 18.30, for Hegs."),
         ("Dara started Chig Okonkwo instead. Six point eight.", "Dara started Chig Okonkwo instead. 6.80."),
         ("And on the bench: Tyler Warren, a tight end Dara already had. Twelve point three.",
          "And on the bench: Tyler Warren, a tight end Dara already had. 12.30."),
         ("Dara lost by twenty-nine point eight two. Keep the receipts, Dara.", "Dara lost by 29.82. Keep the receipts, Dara.")], s_dara, [])

def s_hegs(img, d, t, bt):
    strap(d, "MONDAY NIGHT · CAROLINA 38 · TAMPA BAY 20")
    cols = [(60, "CAROLINA", [(1, "CHUBA HUBBARD · STARTED", "45.00", YEL), (4, "JALEN COKER · BENCHED", "29.20", GREY)]),
            (660, "TAMPA BAY", [(2, "BUCCANEERS DEFENCE · STARTED", "1.00", RED), (3, "CHASE McLAUGHLIN · STARTED", "0.00", RED)])]
    for x, hdr, rows in cols:
        if t < bt[0] + 0.8: continue
        d.rectangle([x, 160, x + 560, 470], fill=PANEL)
        tag(d, x, 160, "HEGS · " + hdr, F(34), YEL, ON_YEL, pad=12)
        for n, (i, nm, v, col) in enumerate(rows):
            if t < bt[i]: continue
            y = 236 + n * 116
            text(d, (x + 22, y), nm, F(34), WHITE)
            d.text((x + 540, y + 100), seen(v), font=F(76), fill=col, anchor="rs")
    if t < bt[1] and t >= bt[0] + 0.8: stamp(img, W / 2, 560, "HEGS v HEGS", 80, RED, WHITE, t - bt[0] - 0.8, angle=-3)
    if t >= bt[4] + 1.5: stamp(img, W / 2, 560, "HEGS WON BY 34.32 · A CONGLOMERATE", 46, GREEN, WHITE, t - bt[4] - 1.5, angle=-2)

HEGS = ([("Monday night. Carolina at Tampa Bay. Hegs had four players in it. On both sides.",
          "Monday night. Carolina at Tampa Bay. Hegs had four players in it. On both sides."),
         ("Chuba Hubbard, three touchdowns, forty-five, for Hegs!", "Chuba Hubbard, three touchdowns, 45.00, for Hegs!"),
         ("Against Hubbard: Hegs's own Tampa Bay defence. One point.", "Against Hubbard: Hegs's own Tampa Bay defence. 1.00."),
         ("Hegs's kicker, also Tampa Bay, missed two field goals. Zero.", "Hegs's kicker, also Tampa Bay, missed two field goals. 0.00."),
         ("And Jalen Coker, twenty-nine point two, on Hegs's bench. Hegs won by thirty-four point three two anyway. Hegs isn't a team. Hegs is a conglomerate.",
          "And Jalen Coker, 29.20, on Hegs's bench. Hegs won by 34.32 anyway. Hegs isn't a team. Hegs is a conglomerate.")], s_hegs, [1])

def s_glory(img, d, t, bt):
    d.rectangle([0, 82, W, 132], fill=YEL)
    text(d, (40, 92), seen("ROAD TO GLORY"), F(42), ON_YEL)
    text(d, (W - 40, 96), "TWO WEEKS LEFT · 100,000 SIMULATED FINISHES", F(30), ON_YEL, "ra")
    group = {"Gorvel": 1, "Jack": 1, "Tom": 2, "Hegs": 2, "Dano": 2, "Dara": 3, "Conor": 3, "Jake": 3, "Scody": 4, "Ian": 4}
    x0, x1 = 330, 1040
    for n, v in enumerate(GLORY):
        y = 146 + n * 50
        b = group[v["nick"]]
        on = t >= bt[b]
        cur = on and (b == 4 and t >= bt[4] or b < 4 and bt[b] <= t < bt[b + 1])
        d.rectangle([40, y, W - 40, y + 44], fill=PANEL2 if cur else PANEL)
        text(d, (58, y + 6), v["nick"].upper(), F(36), WHITE if on else GREY)
        text(d, (232, y + 6), f"{v['wins']}-{v['losses']}", F(36), GREY)
        d.rectangle([x0, y + 10, x1, y + 34], fill=(46, 52, 66))
        if on:
            lab = gl_pct(v)
            p = 100.0 if lab == "IN" else (0.0 if lab == "OUT" else 100 * v["n_playoff"] / OD["meta"]["n"])
            d.rectangle([x0, y + 10, x0 + (x1 - x0) * p / 100 * ease((t - bt[b]) / 0.6), y + 34], fill=GREEN if lab == "IN" else YEL)
            d.text((W - 58, y + 6), seen(lab), font=F(36), fill=RED if lab == "OUT" else WHITE, anchor="ra")
    if t >= bt[3] + 2.0 and t < bt[4]:
        tag(d, 640, 470, "JAKE: UP FROM 1.8%", F(30), GREEN, WHITE, pad=10)

GLORY_SC = ([("Road to Glory! Two weeks left, six places, a hundred thousand simulations, and every possible result checked.",
              "Road to Glory! Two weeks left, six places, 100,000 simulations, and every possible result checked."),
             ("Gorvel and Jack: clinched. Gorvel has a bye. Book the sun lounger.", "Gorvel and Jack: clinched. Gorvel has a bye. Book the sun lounger."),
             ("Tom, ninety-nine point eight. Hegs, ninety-seven point seven. Dano, eighty-nine point two. One more win and Dano is in.",
              "Tom, 99.8%. Hegs, 97.7%. Dano, 89.2%. One more win and Dano is in."),
             ("The bubble. Dara, forty-four. Conor, forty-three point nine. And Jake, up from one point eight percent to twenty-one point one!",
              "The bubble. Dara, 44.0%. Conor, 43.9%. And Jake, up from 1.8% to 21.1%!"),
             ("Scody, four point three. Ian: eliminated. Glory, cancelled.", "Scody, 4.3%. Ian: eliminated. Glory, cancelled.")], s_glory, [])

def s_wrap(img, d, t, bt):
    text(d, (40, 96), "FINAL SCORES · WEEK 12", F(40), YEL)
    for n, g in enumerate(games):
        y = 150 + n * 92
        d.rectangle([40, y, 640, y + 80], fill=PANEL)
        text(d, (58, y + 10), NICK[g["win"]["team"]], F(40))
        d.text((620, y + 40), f"{g['win']['actual']:.2f}", font=F(40), fill=YEL, anchor="rs")
        text(d, (58, y + 50), NICK[g["lose"]["team"]], F(26, "nar"), GREY)
        d.text((620, y + 74), f"{g['lose']['actual']:.2f}", font=F(28), fill=GREY, anchor="rs")
        seen(f"{g['win']['actual']:.2f}"); seen(f"{g['lose']['actual']:.2f}")
    text(d, (690, 96), "THE TABLE", F(40), YEL)
    hi = [(1, TEAM[2], YEL), (1, TEAM[1], GREEN), (2, TEAM[10], GREEN), (3, TEAM[3], RED)]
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
        od.text((W / 2, 420), seen("BOT HANSON · BIG NEWS ZONE · SEE YOU IN WEEK 13"), font=F(40), fill=YEL + (a,), anchor="mm")
        img.alpha_composite(ov)

WRAP = ([("That's the whip-around!", "That's the whip-around!"),
         ("Gorvel, ten and two. Jack, nine and three. Both in.", "Gorvel, 10-2. Jack, 9-3. Both in."),
         ("Jake has won three in a row, and plays Jack next week. Jack's old players, against Jake's old players.",
          "Jake has won three in a row, and plays Jack next week. Jack's old players, against Jake's old players."),
         ("Ian is out. Ian's kicker scored seventeen. Again.", "Ian is out. Ian's kicker scored 17.00. Again."),
         ("For Bot Hanson and the Big News Zone: don't tell your motha!", "For Bot Hanson and the Big News Zone: don't tell your motha!")], s_wrap, [])

SCENES = [INTRO, LOST, GIBBS, GORVEL, LEDGER, TRADE, TOMQB, DARA, HEGS, GLORY_SC, WRAP]
