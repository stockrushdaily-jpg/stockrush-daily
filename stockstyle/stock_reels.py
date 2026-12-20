"""Stock review Reels in the @techinterview.daily look ("tech stocks, explained by engineers").
Reuses the interview renderer (interview-samples/src/reels.py): same paper background, serif question,
hand-drawn arrow, 3-second challenge, countdown, Kokoro voice af_heart, music bed and loop.
Usage: python3 -I stock_reels.py micron|nvidia|all OUTDIR      (needs KOKORO_DIR, ffmpeg, Pillow, numpy, kokoro-onnx)"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "interview-samples", "src"))
sys.path.insert(0, HERE)   # in the posting repo, reels.py sits next to this file
import numpy as np
from PIL import ImageDraw
import reels as R
from reels import Pen, ramp, ease, region_canvas, with_alpha, INK, GREEN, RED, GRAY, TEAL, VT, CD

AMBER = (214, 120, 0); BLUE = (37, 86, 140); LBLUE = (70, 120, 175); CARD = (255, 255, 255, 235); EDGE = (222, 222, 226)

# ---- series line under the diagram (replaces "This is a Tesla interview question")
def series_layers(_name):
    f = R.font("hand", 84); out = []
    for i, ln in enumerate(["Tech stocks,", "explained by engineers"]):
        L = R.clayer(); d = ImageDraw.Draw(L); tw = d.textlength(ln, font=f); x0 = (R.W - tw) / 2 + 12; y = 1355 + i * 96
        d.text((x0, y), ln, font=f, fill=INK); k = 0.17; yc = y + 60
        L = L.transform(L.size, R.Image.AFFINE, (1, k, -k * yc, 0, 1, 0), resample=R.Image.BICUBIC)
        out.append((L, x0 - 20, x0 + tw + 10))
    return out
R.hand_layers = series_layers

_bg0 = R.background
def with_footer(text):
    def bg():
        im = _bg0(); d = ImageDraw.Draw(im)
        d.text((R.W / 2, 1858), text, font=R.font("sans", 28), fill=(110, 114, 122), anchor="mm"); return im
    return bg

def scene(p, fn, a, t):
    if a <= 0.001: return
    c = region_canvas(); fn(Pen(c), t); p.img.alpha_composite(with_alpha(c, a))

def msg(p, text, color=INK):
    if VT[0] >= CD[0]: p.text((540, 668), text, "serif", 44, color, anchor="ma")

def tri(p, cx, cy, s, up, fill):
    if up: p.poly([(cx, cy - s), (cx + s, cy + s * 0.8), (cx - s, cy + s * 0.8)], fill=fill)
    else: p.poly([(cx, cy + s), (cx + s, cy - s * 0.8), (cx - s, cy - s * 0.8)], fill=fill)

# ================= 1. Micron: revenue +366%, stock down =================
def micron():
    T_ANS, T_HBM, T_BAR = 2.3, 4.5, 7.6

    def sA(p, t):
        for (x0, lab, big, sub, sc) in [(60, "Revenue, quarter to Dec 3", "$63.6B", "+366% vs a year ago", GREEN),
                                        (560, "Analysts expected", "$62.1B", "Beat ✓", GREEN)]:
            p.rrect([x0, 20, x0 + 460, 240], 26, fill=CARD, outline=EDGE, w=3)
            p.text((x0 + 230, 62), lab, "sans", 30, GRAY, anchor="mm")
            p.text((x0 + 230, 138), big, "q", 88, INK, anchor="mm")
            p.text((x0 + 230, 205), sub, "sansb", 34, sc, anchor="mm")
        rev = t >= T_ANS; pulse = 0.5 + 0.5 * math.sin(VT[0] * 6)
        for (x0, up, col, word) in [(130, True, GREEN, "UP"), (590, False, RED, "DOWN")]:
            b = [x0, 280, x0 + 360, 400]
            if rev and not up: p.rrect(b, 30, fill=RED); fg = (255, 255, 255)
            elif rev and up: p.rrect(b, 30, outline=(205, 205, 210), w=5); fg = (190, 190, 196)
            else: p.rrect(b, 30, fill=(255, 255, 255, 220), outline=col, w=6); fg = col
            tri(p, x0 + 80, 340, 24, up, fg); p.text((x0 + 210, 340), word, "sansb", 52, fg, anchor="mm")
        if not rev: p.text((540, 340), "?", "q", 70 + 8 * pulse, INK, anchor="mm")
        if rev:
            pr = ramp(t, T_ANS + 0.1, T_ANS + 1.4)
            ys = lambda v: 452 + (859.81 - v) / (859.81 - 764.38) * 150
            P = [(190, ys(859.81)), (540, ys(764.38)), (890, ys(806.37))]
            labs = [("Thu close", "$859.81", "lb"), ("Fri low", "$764.38", "mt"), ("Fri close", "$806.37", "lb")]
            n = pr * 2
            for i in range(2):
                f = min(max(n - i, 0), 1)
                if f > 0:
                    a, b = P[i], P[i + 1]; p.line([a, (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)], RED, 7)
            for i, ((x, y), (l1, l2, _)) in enumerate(zip(P, labs)):
                if n >= i - 0.02:
                    p.dot(x, y, 11, RED if i else INK)
                    if i == 1: p.text((x, y + 20), f"{l1} {l2}", "sans", 28, GRAY, anchor="mt")
                    else: p.text((x, y - 24), f"{l1} {l2}", "sansb", 30, INK if i == 0 else RED, anchor="mb")

    def sB(p, t):
        p.text((540, 30), "What Micron sells: HBM memory", "q", 50, INK, anchor="mt")
        p.rect([80, 520, 1000, 585], fill=(46, 112, 78)); p.text((540, 553), "Package substrate", "sans", 28, (225, 240, 230), anchor="mm")
        p.rect([140, 470, 940, 520], fill=(176, 182, 190)); p.text((540, 495), "Silicon interposer", "sans", 26, (60, 64, 70), anchor="mm")
        p.rrect([405, 320, 675, 470], 8, fill=(40, 44, 50)); p.text((540, 395), "GPU", "sansb", 52, (255, 255, 255), anchor="mm")
        nl = int(12 * ramp(t, T_HBM + 0.15, T_HBM + 1.6) + 0.999) if t > T_HBM + 0.15 else 0
        for (x0, x1) in [(165, 365), (715, 915)]:
            p.rect([x0, 450, x1, 470], fill=(90, 96, 104))
            for k in range(nl):
                y1 = 450 - k * 10; p.rect([x0, y1 - 9, x1, y1], fill=BLUE if k % 2 else LBLUE)
            tv = ramp(t, T_HBM + 1.7, T_HBM + 2.3)
            if tv > 0 and nl:
                top = 450 - nl * 10
                for xx in np.linspace(x0 + 25, x1 - 25, 6):
                    p.line([(xx, 470), (xx, 470 - (470 - top) * tv)], (236, 178, 60), 3)
        if nl:
            p.text((265, 300), f"{nl} DRAM layers", "sansb", 32, BLUE, anchor="mb")
            p.arrow((265, 304), (265, 450 - nl * 10 - 6), BLUE, 4, 16) if nl >= 3 else None
        if t > T_HBM + 1.7:
            p.text((815, 262), "TSVs = wires", "sansb", 30, AMBER, anchor="mb"); p.text((815, 300), "through the silicon", "sansb", 30, AMBER, anchor="mb")
        if t > T_HBM + 0.4:   # data dots between memory and GPU
            for k in range(6):
                u = (VT[0] * 0.9 + k / 6) % 1
                for side in (0, 1):
                    xa, xb = (365, 405) if side == 0 else (715, 675)
                    p.dot(xa + (xb - xa) * u, 480 + 18 * math.sin(u * math.pi) * 0, 6, TEAL)

    def sC(p, t):
        p.text((540, 24), "Revenue per quarter ($ billions)", "q", 46, INK, anchor="mt")
        base, top, vmax = 590, 175, 68.0
        bars = [("Year ago", 13.64, False), ("Last qtr", 54.23, False), ("This qtr", 63.61, False), ("Next qtr*", 68.0, True)]
        g = ease(ramp(t, T_BAR + 0.1, T_BAR + 1.0)); p.line([(70, base), (1010, base)], INK, 4)
        for i, (lab, v, guide) in enumerate(bars):
            cx = 175 + i * 243; h = (base - top) * v / vmax * g; b = [cx - 82, base - h, cx + 82, base]
            if h > 1:
                if guide: p.rect(b, fill=(255, 238, 205), outline=AMBER, w=4)
                else: p.rect(b, fill=BLUE if i < 2 else LBLUE)
            p.text((cx, base + 14), lab, "sans", 30, INK, anchor="mt")
            if g > 0.95: p.text((cx, base - h - 10), ("~" if guide else "") + f"{v:.1f}" if not guide else "~68", "sansb", 34, INK, anchor="mb")
        ga = ramp(t, T_BAR + 1.2, T_BAR + 1.8)
        if ga > 0:
            for (i, txt, col) in [(1, "+17%", GREEN), (2, "+7%", AMBER)]:
                x0, x1 = 175 + i * 243 + 40, 175 + (i + 1) * 243 - 40; y = 120 if i == 1 else 120
                c = col + (int(255 * ga),); p.arrow((x0, y + 30), (x1, y + 10), c, 5, 20); p.text(((x0 + x1) / 2, y - 6), txt, "sansb", 40, c, anchor="mb")
        p.text((1010, base + 52), "*company guidance", "sans", 24, GRAY, anchor="ra")

    def dynamic(p, t):
        aA = 1 - ramp(t, T_HBM + 0.02, T_HBM + 0.3); aB = ramp(t, T_HBM + 0.02, T_HBM + 0.3) * (1 - ramp(t, T_BAR + 0.02, T_BAR + 0.3)); aC = ramp(t, T_BAR + 0.02, T_BAR + 0.3)
        scene(p, sA, aA, t); scene(p, sB, aB, t); scene(p, sC, aC, t)
        if t < T_ANS: pass
        elif t <= T_HBM + 0.01: msg(p, "Down 6.2% on Dec 18, after record results", RED)
        elif t <= T_BAR + 0.01: msg(p, "HBM: DRAM chips stacked and wired with TSVs")
        else: msg(p, "Still growing, but slower: +17% → ~+7%", INK)

    R.background = with_footer("Not financial advice · Prices: Dec 17–18, 2026 closes")
    return dict(key="micron", name="Micron", company=dict(text="MICRON", font="wide", size=104, track=20, color=(0, 94, 184)), arrow=(0, 94, 184),
                q="Micron's revenue jumped 366%. Did the stock go up or down the next day?",
                static=lambda p: None, dynamic=dynamic, answer_t=T_ANS, a_pre=1.9,
                hook_say="Micron just posted record results.", q_say="Revenue up three hundred sixty six percent. Did the stock go up or down?",
                end_say="Did you get it? Comment below.",
                cues=[(T_ANS, "Down. Six percent, the next day.", 0.6),
                      (T_HBM, "Micron makes memory. Its star product is H B M: chips stacked twelve high, right next to the AI GPU.", 0.08),
                      (T_BAR, "But stocks price the future. Growth slows from seventeen percent to about seven.", 0.08)],
                source=("Micron fiscal Q1 2027 (quarter to Dec 3, 2026), reported Dec 17, 2026: revenue $63.61B vs $13.64B a year earlier and $54.23B last quarter; "
                        "LSEG estimate $62.12B; next-quarter guidance about $68B +/- $1.5B (The Next Web, Dec 18; Yahoo Finance, Dec 17). "
                        "MU closed $859.81 on Dec 17 (+7.24%), $806.37 on Dec 18 (-6.21%), intraday low $764.38 (Motley Fool, Dec 18; StockTitan)."),
                url="https://thenextweb.com/news/micron-earnings-marcy-new-york-hbm-packaging-plant",
                caption=("Micron stock explained by an engineer: revenue up 366%, so why did MU fall 6%? 💾\n\n"
                         "Micron makes memory. Its star product is HBM: DRAM chips stacked like floors and wired with through-silicon vias (TSVs), sitting right next to the AI GPU. "
                         "Revenue hit $63.6B in the quarter to Dec 3 (vs $13.6B a year ago) and beat estimates. But the stock closed down 6.2% on Dec 18 at $806.37: "
                         "guidance points to about 7% growth next quarter, after 17% this quarter.\n\n"
                         "Up or down, what did you guess? Comment below 👇\n\n"
                         "Not financial advice. Prices as of the Dec 18, 2026 close.\n\n"
                         "#micron #semiconductors #stockmarket #engineering"))

# ================= 2. Nvidia: who actually builds the chip =================
def factory(p, x0, y0, s, col):
    # simple sawtooth-roof factory with a chimney
    p.rect([x0 + 250 * s, y0 + 10 * s, x0 + 290 * s, y0 + 120 * s], fill=col)
    pts = [(x0, y0 + 320 * s), (x0, y0 + 120 * s)]
    for k in range(3): pts += [(x0 + (k * 110 + 110) * s, y0 + 60 * s), (x0 + (k * 110 + 110) * s, y0 + 120 * s)]
    pts += [(x0 + 330 * s, y0 + 120 * s), (x0 + 330 * s, y0 + 320 * s)]
    p.poly(pts, fill=col)
    for k in range(3): p.rect([x0 + (40 + k * 95) * s, y0 + 180 * s, x0 + (95 + k * 95) * s, y0 + 235 * s], fill=(245, 245, 247))
    p.rect([x0 + 140 * s, y0 + 255 * s, x0 + 190 * s, y0 + 320 * s], fill=(245, 245, 247))

def chip(p, x0, y0, w, die_txt, die_col=(40, 44, 50)):
    p.rrect([x0, y0, x0 + w, y0 + w], 14, fill=(46, 112, 78))
    for k in range(9):   # pins
        e = x0 + 30 + k * (w - 60) / 8
        for (a, b) in [((e, y0 - 14), (e, y0)), ((e, y0 + w), (e, y0 + w + 14))]: p.line([a, b], (190, 160, 80), 6, joint=None)
    m = w * 0.22; p.rrect([x0 + m, y0 + m, x0 + w - m, y0 + w - m], 8, fill=die_col)
    p.text((x0 + w / 2, y0 + w / 2), die_txt, "sansb", 54 if len(die_txt) < 3 else 46, (255, 255, 255), anchor="mm")

def nvidia():
    T_ANS, T_PKG, T_BAR = 2.3, 4.5, 7.6
    NV = (118, 185, 0)

    def sA(p, t):
        rev = t >= T_ANS
        chip(p, 90, 110, 360, "TSMC" if rev else "?", (40, 44, 50))
        p.text((270, 520), "Designed by", "sans", 32, GRAY, anchor="mm"); p.text((270, 566), "Nvidia", "sansb", 44, (92, 150, 0), anchor="mm")
        pr = ramp(t, 0.0, 0.01)
        p.arrow((485, 290), (585, 290), INK, 6, 26)
        factory(p, 625, 120, 1.15, (52, 58, 66) if not rev else (200, 30, 40))
        if rev:
            p.text((815, 520), "Built by", "sans", 32, GRAY, anchor="mm"); p.text((815, 566), "TSMC, Taiwan", "sansb", 44, (200, 30, 40), anchor="mm")
            a = ramp(t, T_ANS, T_ANS + 0.4); p.check_box([615, 480, 1015, 610], a)
        else:
            pulse = 0.5 + 0.5 * math.sin(VT[0] * 6)
            p.text((815, 545), "Built by ?", "sansb", 44 + 4 * pulse, INK, anchor="mm")

    def sB(p, t):
        p.text((540, 18), "Inside one AI GPU", "q", 50, INK, anchor="mt")
        p.rrect([150, 90, 930, 600], 18, fill=(46, 112, 78))
        p.rrect([205, 135, 875, 555], 10, fill=(196, 200, 206))
        p.rrect([420, 195, 660, 495], 10, fill=(40, 44, 50)); p.text((540, 320), "GPU", "sansb", 50, (255, 255, 255), anchor="mm")
        for x0 in (250, 710):
            for k in range(3):
                y0 = 195 + k * 105; p.rrect([x0, y0, x0 + 120, y0 + 90], 6, fill=BLUE)
                for j in range(4): p.line([(x0 + 12, y0 + 18 + j * 18), (x0 + 108, y0 + 18 + j * 18)], LBLUE, 4, joint=None)
        a1, a2, a3 = (ramp(t, T_PKG + d, T_PKG + d + 0.35) for d in (0.2, 0.9, 1.7))
        if a1: p.label_pill(540, 425, "made by TSMC", "sansb", 30, (200, 30, 40, int(255 * a1)), (255, 255, 255, int(240 * a1)))
        if a2: p.label_pill(540, 590, "HBM: SK hynix · Samsung · Micron", "sansb", 32, (*BLUE, int(255 * a2)), (255, 255, 255, int(245 * a2)), border=(*BLUE, int(255 * a2)))
        if a3: p.label_pill(540, 135, "CoWoS package: TSMC", "sansb", 32, (200, 30, 40, int(255 * a3)), (255, 255, 255, int(245 * a3)), border=(200, 30, 40, int(255 * a3)))

    def sC(p, t):
        p.text((540, 24), "One-day move, Dec 17, 2026", "q", 46, INK, anchor="mt")
        rows = [("Nvidia", 11.8, "+12%"), ("AMD", 11.6, "+11.6%"), ("Chip index", 8.7, "+8.7%")]
        g = ease(ramp(t, T_BAR + 0.1, T_BAR + 1.1)); x0, scale = 330, 560 / 12.0
        p.line([(x0, 110), (x0, 560)], INK, 4)
        for i, (name, v, lab) in enumerate(rows):
            y = 165 + i * 145; p.text((x0 - 24, y + 30), name, "sansb", 40, INK, anchor="rm")
            w = v * scale * g
            if w > 1: p.rrect([x0, y, x0 + w, y + 62], 10, fill=GREEN)
            if g > 0.9: p.text((x0 + w + 16, y + 31), lab, "sansb", 38, GREEN, anchor="lm")

    def dynamic(p, t):
        aA = 1 - ramp(t, T_PKG + 0.02, T_PKG + 0.3); aB = ramp(t, T_PKG + 0.02, T_PKG + 0.3) * (1 - ramp(t, T_BAR + 0.02, T_BAR + 0.3)); aC = ramp(t, T_BAR + 0.02, T_BAR + 0.3)
        scene(p, sA, aA, t); scene(p, sB, aB, t); scene(p, sC, aC, t)
        if t < T_ANS: pass
        elif t <= T_PKG + 0.01: msg(p, "Nvidia designs. TSMC builds.", GREEN)
        elif t <= T_BAR + 0.01: msg(p, "One GPU, a whole supply chain")
        else: msg(p, "So these stocks often move together")

    R.background = with_footer("Not financial advice · Moves: Dec 17, 2026 close")
    return dict(key="nvidia", name="Nvidia", company=dict(text="NVIDIA", font="wide", size=104, track=20, color=NV), arrow=NV,
                q="Nvidia designs its AI chips. Which company actually manufactures them?",
                static=lambda p: None, dynamic=dynamic, answer_t=T_ANS, a_pre=1.9,
                hook_say="Nvidia doesn't build its own chips.", q_say="So which company actually manufactures them?",
                end_say="Did you get it? Comment below.",
                cues=[(T_ANS, "T S M C, in Taiwan. Nvidia designs, T S M C builds.", 0.4),
                      (T_PKG, "T S M C makes the GPU and packages it with H B M memory from S K hynix, Samsung and Micron.", 0.08),
                      (T_BAR, "So chip stocks move together. On December seventeenth, Nvidia jumped almost twelve percent.", 0.08)],
                source=("Dec 17, 2026 session: Nvidia +11.75% (StockTitan) / +11.90% (TechFlow), AMD +11.60% (both), "
                        "Philadelphia Semiconductor Index +8.7% (Chip Dispatch; VLSI Daily 8.65%; SOXX ETF +8.73% per StockTitan). "
                        "Nvidia GPUs are fabricated and CoWoS-packaged by TSMC; HBM suppliers SK hynix, Samsung, Micron."),
                url="https://www.stocktitan.net/articles/stock-market-today-live-december-17-2026",
                caption=("Nvidia supply chain explained by an engineer: who actually manufactures Nvidia's AI chips? 🏭\n\n"
                         "Nvidia designs the GPU. TSMC in Taiwan manufactures the main chip and joins it to the memory with its CoWoS packaging. "
                         "The HBM memory stacks come from SK hynix, Samsung and Micron. That's why these stocks often move together: "
                         "on Dec 17, Nvidia rose almost 12%, AMD 11.6% and the chip index about 8.7%.\n\n"
                         "Did you know it was TSMC? Comment below 👇\n\n"
                         "Not financial advice.\n\n"
                         "#nvidia #tsmc #semiconductors #stockmarket"))

SPECS = dict(micron=micron, nvidia=nvidia)
if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    for k in (SPECS if which == "all" else which.split(",")):
        print(k, R.render(SPECS[k](), os.path.join(out, k)), flush=True)
