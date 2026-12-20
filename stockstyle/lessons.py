"""Evergreen stock lessons in the @techinterview.daily look: a quiz question, a 3-second countdown, the answer,
one picture that explains it, and a takeaway. No live prices, so they can be made ahead and queued.
Usage: python3 -I lessons.py all|009,010 OUTROOT      (writes OUTROOT/<NNN-name>/video.mp4, cover.jpg, caption.txt, meta.json)"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
from stock_reels import R, Pen, ramp, ease, INK, GREEN, RED, GRAY, TEAL, VT, scene, msg, with_footer
from stock_auto import wrap_text, CARD, EDGE
BLUE = (37, 86, 140); LBLUE = (70, 120, 175); AMBER = (214, 120, 0); NAVY = (20, 60, 140)
T_ANS, T_EXP, T_TAKE = 2.3, 4.5, 7.6

def choices(p, t, opts, right, y0=40, h=130):
    n = len(opts); gap = 30; w = (960 - gap * (n - 1)) / n; rev = t >= T_ANS; pulse = 0.5 + 0.5 * math.sin(VT[0] * 6)
    for i, o in enumerate(opts):
        x0 = 60 + i * (w + gap); b = [x0, y0, x0 + w, y0 + h]; ok = i == right
        if rev and ok: p.rrect(b, 28, fill=GREEN); fg = (255, 255, 255)
        elif rev: p.rrect(b, 28, outline=(205, 205, 210), w=5); fg = (185, 185, 192)
        else: p.rrect(b, 28, fill=(255, 255, 255, 230), outline=(40, 44, 50), w=5); fg = INK
        lines = wrap_text(p, o, "sansb", 40 if n > 2 or len(o) > 14 else 50, w - 30)
        for k, ln in enumerate(lines):
            p.text((x0 + w / 2, y0 + h / 2 + (k - (len(lines) - 1) / 2) * 46), ln, "sansb", 40 if n > 2 or len(o) > 14 else 50, fg, anchor="mm")
        if rev and ok:
            a = ramp(t, T_ANS, T_ANS + 0.35); p.check_box([x0 - 6, y0 - 6, x0 + w + 6, y0 + h + 6], a)

def take_card(p, t, title, text):
    p.text((540, 30), title, "q", 52, INK, anchor="mt")
    p.rrect([70, 120, 1010, 560], 34, fill=CARD, outline=EDGE, w=3)
    lines = wrap_text(p, text, "q", 58, 840); y0 = 340 - (len(lines) - 1) * 36; a = ramp(t, T_TAKE + 0.05, T_TAKE + 0.5)
    for i, ln in enumerate(lines): p.text((540, y0 + i * 72), ln, "q", 58, INK + (int(255 * a),), anchor="mm")

def make(L):
    def sA(p, t):
        choices(p, t, L["opts"], L["right"])
        if t >= T_ANS and L.get("work"):
            a = ramp(t, T_ANS + 0.2, T_ANS + 0.7)
            for k, ln in enumerate(L["work"]): p.text((540, 270 + k * 80), ln, "q", 56, INK + (int(255 * a),), anchor="mm")
    def sC(p, t): take_card(p, t, L["take_title"], L["take"])
    def dynamic(p, t):
        aA = 1 - ramp(t, T_EXP + 0.02, T_EXP + 0.3); aB = ramp(t, T_EXP + 0.02, T_EXP + 0.3) * (1 - ramp(t, T_TAKE + 0.02, T_TAKE + 0.3)); aC = ramp(t, T_TAKE + 0.02, T_TAKE + 0.3)
        scene(p, sA, aA, t); scene(p, L["draw"], aB, t); scene(p, sC, aC, t)
        if t < T_ANS: pass
        elif t <= T_EXP + 0.01: msg(p, L["m1"], GREEN)
        elif t <= T_TAKE + 0.01: msg(p, L["m2"])
        else: msg(p, L["m3"])
    R.background = with_footer("Not financial advice · For learning only")
    txt = L["head"]; size = 104 if len(txt) <= 6 else 84 if len(txt) <= 9 else 64
    return dict(key=L["id"], name="Lesson", company=dict(text=txt, font="wide", size=size, track=14, color=L.get("color", NAVY)), arrow=L.get("color", NAVY),
                q=L["q"], static=lambda p: None, dynamic=dynamic, answer_t=T_ANS, a_pre=1.9,
                hook_say=L["hook_say"], q_say=L["q_say"], end_say="Did you get it? Comment below.",
                cues=[(T_ANS, L["say1"], 0.5), (T_EXP, L["say2"], 0.1), (T_TAKE, L["say3"], 0.1)],
                source=L.get("source", "Evergreen lesson; no live market data."), url="", caption=L["caption"])

# ---------------- pictures ----------------
def d_mcap(p, t):
    p.text((540, 24), "Market cap = share price × shares", "q", 46, INK, anchor="mt")
    g = ease(ramp(t, T_EXP + 0.1, T_EXP + 1.0)); base = 560
    for i, (lab, v, sub, col) in enumerate([("Company A", 100, "$50 × 2B shares", GREEN), ("Company B", 40, "$400 × 100M shares", BLUE)]):
        cx = 330 + i * 420; h = 360 * v / 100 * g
        if h > 1: p.rrect([cx - 110, base - h, cx + 110, base], 12, fill=col)
        if g > 0.9: p.text((cx, base - h - 12), f"${v}B", "q", 60, INK, anchor="mb")
        p.text((cx, base + 16), lab, "sansb", 36, INK, anchor="mt"); p.text((cx, base + 60), sub, "sans", 28, GRAY, anchor="mt")
    p.line([(120, base), (960, base)], INK, 4)

def d_pe(p, t):
    p.text((540, 24), "One share = 20 years of today's profit", "q", 46, INK, anchor="mt")
    n = int(20 * ramp(t, T_EXP + 0.1, T_EXP + 1.6) + 0.999) if t > T_EXP + 0.1 else 0
    for k in range(n):
        col, row = k % 10, k // 10; x = 110 + col * 88; y = 170 + row * 170
        p.ell([x, y, x + 72, y + 72], fill=(236, 178, 60), outline=(180, 120, 20), w=4); p.text((x + 36, y + 36), "$6", "sansb", 26, (90, 60, 0), anchor="mm")
        p.text((x + 36, y + 86), f"yr {k + 1}", "sans", 22, GRAY, anchor="mt")
    if n >= 20: p.text((540, 560), "20 × $6 = $120, the share price", "sansb", 40, GREEN, anchor="mm")

def d_euv(p, t):
    p.text((540, 18), "Inside an EUV machine", "q", 50, INK, anchor="mt")
    a1, a2, a3 = (ramp(t, T_EXP + d, T_EXP + d + 0.4) for d in (0.1, 0.7, 1.3))
    # tin droplet + laser -> plasma
    p.line([(60, 220), (190, 220)], (220, 40, 40, int(255 * a1)), 8); p.text((60, 190), "Laser", "sansb", 28, RED, anchor="lb")
    p.dot(215, 220, 16, (150, 150, 160)); glow = 0.5 + 0.5 * math.sin(VT[0] * 9)
    p.dot(215, 220, 26 + 6 * glow * a1, (160, 90, 230, int(140 * a1)))
    p.text((215, 268), "Tin droplet", "sans", 26, GRAY, anchor="mt")
    # mirrors
    m = [(380, 160), (560, 300), (740, 160)]
    pts = [(215, 220)] + m + [(900, 330)]
    for i in range(len(pts) - 1):
        f = min(max(a2 * (len(pts) - 1) - i, 0), 1)
        if f > 0: a, b = pts[i], pts[i + 1]; p.line([a, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)], (150, 80, 230), 6)
    for (x, y) in m: p.rrect([x - 50, y - 12, x + 50, y + 12], 6, fill=(180, 190, 205), outline=(120, 130, 145), w=3)
    p.text((560, 345), "Mirrors, not lenses", "sansb", 30, INK, anchor="mt")
    # mask + wafer
    p.rect([840, 300, 960, 318], fill=(40, 44, 50)); p.text((990, 309), "Mask", "sans", 26, INK, anchor="lm")
    if a3 > 0: p.line([(900, 318), (900, 318 + 140 * a3)], (150, 80, 230), 6)
    p.ell([800, 440, 1000, 520], fill=(120, 130, 150, int(255 * a3)))
    for k in range(6): p.line([(830 + k * 28, 450), (830 + k * 28, 510)], (200, 210, 230, int(255 * a3)), 2)
    p.text((900, 540), "Silicon wafer", "sans", 26, INK, anchor="mt")
    p.text((300, 460), "13.5 nm light", "sansb", 40, (130, 60, 210), anchor="mm"); p.text((300, 510), "absorbed by air, so it all runs in a vacuum", "sans", 26, GRAY, anchor="mm")

def d_72(p, t):
    p.text((540, 24), "$1,000 growing 8% a year", "q", 46, INK, anchor="mt")
    x0, y0, w, h = 120, 560, 840, 400; g = ramp(t, T_EXP + 0.1, T_EXP + 1.4)
    p.line([(x0, y0), (x0 + w, y0)], INK, 4); p.line([(x0, y0), (x0, y0 - h)], INK, 4)
    yrs = np.linspace(0, 12 * g, 120); vals = 1000 * 1.08 ** yrs
    sc = lambda v: y0 - (v - 1000) / (2600 - 1000) * h * 0.95
    if g > 0: p.line([(x0 + yy / 12 * w, sc(v)) for yy, v in zip(yrs, vals)], GREEN, 6)
    p.line([(x0, sc(2000)), (x0 + w, sc(2000))], (200, 120, 0, 160), 3); p.text((x0 + 10, sc(2000) - 8), "$2,000", "sansb", 30, AMBER, anchor="lb")
    if g * 12 >= 9:
        x9 = x0 + 9 / 12 * w; p.line([(x9, y0), (x9, sc(2000))], (200, 120, 0, 200), 3); p.dot(x9, sc(1000 * 1.08 ** 9), 10, AMBER)
        p.text((x9, y0 + 14), "Year 9", "sansb", 32, AMBER, anchor="mt")
    p.text((x0 + w, y0 + 14), "Years", "sans", 28, GRAY, anchor="ra")

def d_hbm(p, t):
    p.text((540, 18), "How many wires carry the data?", "q", 48, INK, anchor="mt")
    g = ramp(t, T_EXP + 0.1, T_EXP + 1.3)
    # left: one graphics memory chip, 32 wires
    p.rrect([60, 160, 220, 300], 10, fill=BLUE); p.text((140, 230), "GDDR", "sansb", 34, (255, 255, 255), anchor="mm")
    for k in range(8): p.line([(220, 175 + k * 16), (220 + 230 * g, 175 + k * 16)], (90, 96, 104), 3)
    p.text((330, 330), "32 wires per chip", "sansb", 34, INK, anchor="mt")
    # right: HBM stack, 1,024 wires
    for k in range(8): p.rect([600, 300 - k * 22, 800, 318 - k * 22], fill=BLUE if k % 2 else LBLUE)
    for k in range(40):
        x = 605 + k * 4.9; p.line([(x, 320), (x, 320 + 160 * g)], (236, 178, 60), 2)
    p.text((700, 500), "1,024 wires per stack", "sansb", 34, INK, anchor="mt")
    p.text((930, 200), "HBM", "sansb", 40, BLUE, anchor="mm"); p.text((930, 245), "stacked DRAM", "sans", 26, GRAY, anchor="mm")

def d_nm(p, t):
    p.text((540, 24), "The name vs. the real spacing", "q", 48, INK, anchor="mt")
    g = ramp(t, T_EXP + 0.1, T_EXP + 1.2); x0 = 120; s = 15   # px per nm
    p.rrect([x0, 170, x0 + 3 * s, 250], 6, fill=RED); p.text((x0 + 3 * s + 20, 210), '"3 nm": the name', "sansb", 38, RED, anchor="lm")
    w = 48 * s * g
    if w > 1: p.rrect([x0, 320, x0 + w, 400], 8, fill=BLUE)
    if g > 0.95: p.text((x0, 420), "Gate-to-gate spacing: tens of nanometers", "sansb", 36, BLUE, anchor="la")
    p.text((x0, 500), "(bars to scale, about 45-50 nm on today's 3 nm chips)", "sans", 26, GRAY, anchor="la")

NFA = "Not financial advice."
LESSONS = [
 dict(id="009-market-cap-quiz", head="MARKET CAP", q="A: $50 × 2B shares. B: $400 × 100M shares. Which company is worth more?",
      opts=["Company A", "Company B"], right=0, work=["$50 × 2B = $100B", "$400 × 100M = $40B"], draw=d_mcap,
      take_title="Takeaway", take="A high share price doesn't mean a big company. Multiply by the shares.",
      m1="A is worth $100B, B only $40B", m2="Price × shares = market cap", m3="Judge size by market cap",
      hook_say="Quick stock math.", q_say="Which company is worth more, A or B?",
      say1="Company A. Fifty dollars times two billion shares is a hundred billion.",
      say2="B is only forty billion. Market cap is share price times shares.",
      say3="A high share price doesn't mean a big company.",
      caption=("Market cap explained like an engineer: which company is worth more? 🧮\n\nA: $50 a share × 2 billion shares = $100B.\nB: $400 a share × 100 million shares = $40B.\n"
               "Share price alone tells you nothing about size. Market cap = price × shares.\n\nDid you get it? Comment below 👇\n\n" + NFA + "\n\n#marketcap #stockmarket #investing101 #engineering")),
 dict(id="010-pe-ratio-quiz", head="P/E RATIO", q="A stock costs $120 and earns $6 per share each year. What is its P/E ratio?",
      opts=["6", "20", "120"], right=1, work=["$120 ÷ $6 = 20"], draw=d_pe,
      take_title="Takeaway", take="P/E = price ÷ yearly earnings per share. A high P/E means investors expect growth.",
      m1="P/E = 120 ÷ 6 = 20", m2="You pay 20 years of today's profit", m3="High P/E = high expectations",
      hook_say="Stock math challenge.", q_say="A stock costs a hundred twenty dollars and earns six a year. What's its P E ratio?",
      say1="Twenty. A hundred twenty divided by six.",
      say2="So one share costs twenty years of today's profit.",
      say3="A high P E means investors expect profits to grow.",
      caption=("P/E ratio explained like an engineer: a $120 stock that earns $6 per share has a P/E of 20 📊\n\nP/E = price ÷ yearly earnings per share. "
               "You're paying 20 years of today's profit for one share. A high P/E means investors expect that profit to grow.\n\nDid you get 20? Comment below 👇\n\n" + NFA + "\n\n#peratio #stockmarket #investing101 #engineering")),
 dict(id="011-asml-euv", head="ASML", color=(16, 6, 159), q="One company makes the machines that print the best chips. Which one?",
      opts=["Intel", "ASML", "Nvidia"], right=1, work=["ASML, from the Netherlands"], draw=d_euv,
      take_title="Why it matters", take="ASML is the only maker of EUV lithography machines, used for every leading-edge chip.",
      m1="ASML makes the EUV machines", m2="Laser + tin = 13.5 nm light", m3="No EUV machine, no leading-edge chip",
      hook_say="Chip industry challenge.", q_say="Which company makes the machines that print the most advanced chips?",
      say1="A S M L, from the Netherlands.",
      say2="Its machines hit tiny tin droplets with a laser to make extreme ultraviolet light, then bounce it off mirrors onto the wafer.",
      say3="No E U V machine, no cutting edge chip.",
      caption=("ASML explained by an engineer: who makes the machines that print the most advanced chips? 🔬\n\nASML, from the Netherlands, is the only maker of EUV lithography machines. "
               "A laser hits tiny tin droplets to make 13.5 nm extreme ultraviolet light, and mirrors (not lenses, because EUV is absorbed) project the chip pattern onto silicon wafers, all in a vacuum.\n\n"
               "Did you know it was ASML? Comment below 👇\n\n" + NFA + "\n\n#asml #semiconductors #chipmaking #engineering")),
 dict(id="012-rule-of-72", head="RULE OF 72", q="Your money grows 8% a year. About how many years until it doubles?",
      opts=["5 years", "9 years", "12 years"], right=1, work=["72 ÷ 8 = 9 years"], draw=d_72,
      take_title="Rule of 72", take="Years to double ≈ 72 ÷ the yearly growth rate.",
      m1="72 ÷ 8 = about 9 years", m2="Growth earns its own growth", m3="Divide 72 by the rate",
      hook_say="Compounding challenge.", q_say="Your money grows eight percent a year. How many years until it doubles?",
      say1="About nine. Seventy two divided by eight.",
      say2="Each year's growth earns its own growth, so the curve bends upward.",
      say3="Rule of seventy two: divide seventy two by the rate to get the years to double.",
      caption=("Rule of 72 explained like an engineer: at 8% a year, money doubles in about 9 years 📈\n\nYears to double ≈ 72 ÷ growth rate. 1.08^9 ≈ 2.0, so $1,000 becomes about $2,000 in 9 years. "
               "It works because each year's growth earns its own growth.\n\nDid you get 9? Comment below 👇\n\n" + NFA + "\n\n#compoundinterest #ruleof72 #investing101 #engineering")),
 dict(id="013-why-hbm", head="HBM", color=(0, 94, 184), q="Why do AI GPUs use stacked HBM instead of normal memory chips?",
      opts=["It's cheaper", "Far more bandwidth", "It never fails"], right=1, work=["Bandwidth: data per second"], draw=d_hbm,
      take_title="Why it matters", take="AI chips wait on data. HBM sits next to the GPU with 1,024 wires per stack.",
      m1="HBM = far more bandwidth", m2="32 wires vs 1,024 wires", m3="Memory makers matter for AI",
      hook_say="AI hardware challenge.", q_say="Why do AI G P Us use stacked H B M memory?",
      say1="Bandwidth.",
      say2="A normal graphics memory chip talks over thirty two wires. One H B M stack uses one thousand twenty four, right next to the GPU.",
      say3="That's why memory makers matter so much for AI.",
      caption=("HBM explained by an engineer: why AI GPUs use stacked memory 💾\n\nAn AI chip spends much of its time waiting for data. A GDDR graphics memory chip has a 32-bit interface; one HBM3E stack has 1,024 bits, "
               "made of DRAM dies stacked and wired with through-silicon vias, sitting right next to the GPU. Micron, SK hynix and Samsung make it.\n\nDid you get it? Comment below 👇\n\n" + NFA + "\n\n#hbm #semiconductors #ai #engineering")),
 dict(id="014-what-3nm-means", head="3 NM", color=(200, 30, 40), q="Are the transistors on a \"3 nm\" chip really 3 nanometers apart?",
      opts=["Yes", "No"], right=1, work=["It's a name, not a size"], draw=d_nm,
      take_title="Takeaway", take="Node names are generation labels. What counts is how many transistors fit per mm².",
      m1="\"3 nm\" is a generation name", m2="Real spacing: tens of nanometers", m3="Density is what counts",
      hook_say="Chip myth challenge.", q_say="Are the transistors on a three nanometer chip really three nanometers apart?",
      say1="No. It's a name, not a measurement.",
      say2="The real spacing between transistor gates is many times bigger, tens of nanometers.",
      say3="Each smaller name just means a denser generation of chips.",
      caption=("3 nm chips explained by an engineer: nothing on a \"3 nm\" chip is actually 3 nm apart 🔍\n\nNode names like 7 nm, 5 nm and 3 nm are generation labels. "
               "The spacing between transistor gates on today's 3 nm chips is roughly 45 to 50 nm. What improves each generation is density: more transistors per square millimeter.\n\n"
               "Did you know? Comment below 👇\n\n" + NFA + "\n\n#semiconductors #tsmc #chipmaking #engineering")),
]

if __name__ == "__main__":
    which, root = sys.argv[1], sys.argv[2]
    for L in LESSONS:
        if which != "all" and L["id"][:3] not in which.split(","): continue
        out = os.path.join(root, L["id"]); R.render(make(L), out)
        try: os.remove(os.path.join(out, "answer-frame.jpg"))
        except OSError: pass
        json.dump({"kind": "lesson", "hook_style": "challenge"}, open(os.path.join(out, "meta.json"), "w"))
        print("made", out, flush=True)
