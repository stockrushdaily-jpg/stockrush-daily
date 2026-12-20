"""Vertical 1080x1920 Reel renderer. Draws any episode (see EPISODE_SCHEMA.md) with Pillow and encodes with ffmpeg.

    from recap.render import render
    render(episode_dict, timing_dict, "out.mp4", "mix.wav")
"""
import glob, math, os, random, subprocess
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
GREEN = (34, 214, 122); RED = (255, 77, 94); GOLD = (255, 200, 61); WHITE = (255, 255, 255)
MUTED = (150, 160, 190); PANEL = (24, 31, 58); DARK = (5, 20, 12)
ACC = {"gold": GOLD, "green": GREEN, "red": RED}

# ---------- fonts (Ubuntu packages fonts-inter + fonts-noto-color-emoji; DejaVu as fallback) ----------
def _find(*names):
    for n in names:
        hits = glob.glob(f"/usr/share/fonts/**/{n}", recursive=True)
        if hits: return hits[0]
    return None
FONT_FILES = {
    "BLK": _find("InterDisplay-Black.otf", "Inter-Black.otf", "DejaVuSans-Bold.ttf"),
    "XB": _find("InterDisplay-ExtraBold.otf", "Inter-ExtraBold.otf", "DejaVuSans-Bold.ttf"),
    "BOLD": _find("Inter-Bold.otf", "DejaVuSans-Bold.ttf"),
    "SEMI": _find("Inter-SemiBold.otf", "DejaVuSans.ttf"),
}
BLK, XB, BOLD, SEMI = "BLK", "XB", "BOLD", "SEMI"
EMOJI_FILE = _find("NotoColorEmoji.ttf")
@lru_cache(None)
def font(name, size): return ImageFont.truetype(FONT_FILES[name], size)
EF = ImageFont.truetype(EMOJI_FILE, 109) if EMOJI_FILE else None

@lru_cache(None)
def emoji_base(e):
    im = Image.new("RGBA", (180, 160))
    if EF: ImageDraw.Draw(im).text((4, 4), e, font=EF, embedded_color=True)
    bb = im.getbbox()
    return im.crop(bb) if bb else Image.new("RGBA", (2, 2))
@lru_cache(1024)
def emoji(e, size, angle=0):
    b = emoji_base(e); s = size / max(b.size)
    im = b.resize((max(1, int(b.width * s)), max(1, int(b.height * s))), Image.LANCZOS)
    return im.rotate(angle, resample=Image.BICUBIC, expand=True) if angle else im
def pe(img, e, cx, cy, size, angle=0):
    if e and size >= 4:
        im = emoji(e, int(size), int(angle)); img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def eb(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def pr(t, s, d): return clamp((t - s) / d)
def bob(t, a=14, sp=2.2, ph=0): return math.sin(t * sp * math.pi + ph) * a

_yy = np.linspace(0, 1, H)[:, None]; _xx = np.linspace(0, 1, W)[None, :]
@lru_cache(None)
def bg(kind):
    tint = {"gold": (70, 50, 0), "green": (0, 60, 30), "red": (80, 10, 20), "blue": (20, 30, 80)}[kind]
    g = np.zeros((H, W, 3), np.float32)
    for c, (a, b) in enumerate(zip((8, 11, 26), (22, 26, 58))): g[..., c] = a + (b - a) * (_yy * 0.8 + 0.2 * _xx)
    glow = np.exp(-(((_xx - 0.5) / 0.55) ** 2 + ((_yy - 0.4) / 0.32) ** 2))
    g += glow[..., None] * np.array(tint, np.float32)
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")

def tc(d, txt, cx, y, f, fill, stroke=0):
    w = d.textlength(txt, font=f); d.text((cx - w / 2, y), txt, font=f, fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0)); return w
def fit(d, txt, name, size, maxw):
    f = font(name, size); w = d.textlength(txt, font=f)
    return f if w <= maxw else font(name, max(10, int(size * maxw / w)))
def pill(d, cx, cy, txt, f, bg_, fg=WHITE, px=40, py=22, sc=1.0):
    if sc <= 0.02: return
    w = d.textlength(txt, font=f); bb = f.getbbox(txt); h = bb[3] - bb[1]
    pw, ph = (w + 2 * px) * sc, (h + 2 * py) * sc
    d.rounded_rectangle((cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2), radius=ph / 2, fill=bg_)
    if sc > 0.6: d.text((cx - w / 2, cy - h / 2 - bb[1]), txt, font=f, fill=fg)
def rays(img, cx, cy, col, t, n=16, sp=0.5, alpha=26):
    ov = Image.new("RGBA", (W, H)); od = ImageDraw.Draw(ov)
    for i in range(n):
        a = i * 2 * math.pi / n + t * sp
        od.polygon([(cx, cy), (cx + 1500 * math.cos(a - 0.08), cy + 1500 * math.sin(a - 0.08)),
                    (cx + 1500 * math.cos(a + 0.08), cy + 1500 * math.sin(a + 0.08))], fill=col + (alpha,))
    img.alpha_composite(ov)
def is_up(s): return not str(s).strip().startswith(("-", "−"))

# ---------- scenes: each gets (ctx, img, draw, local_time, scene) ----------
def s_hook(cx, img, d, t, sc):
    acc = ACC.get(sc.get("accent", "gold"), GOLD)
    rays(img, W / 2, 760, acc, t, 18, 0.6, 30); d = ImageDraw.Draw(img)
    tc(d, sc.get("top", ""), W / 2, 430, fit(d, sc.get("top", ""), XB, 64, 980), WHITE, 4)
    p = eb(pr(t, -0.1, 0.25)); f = fit(d, sc["big"], BLK, max(8, int(165 * p)), 960)
    bb = f.getbbox(sc["big"]); tc(d, sc["big"], W / 2, 620 - (bb[3] - bb[1]) / 2 + 60, f, acc, 8)
    if sc.get("pill"):
        up = sc.get("pill_up", True)
        pill(d, W / 2, 920, sc["pill"], fit(d, sc["pill"], BLK, 58, 900), GREEN if up else RED, DARK if up else WHITE, sc=eb(pr(t, 0.4, 0.3)))
    e = sc.get("emoji", ["🤯", "🚀", "💰"])
    pe(img, e[0], W / 2, 1180 + bob(t, 12, 2), 280 * eb(pr(t, 0.2, 0.35)), bob(t, 6, 1.3))
    pe(img, e[1], 190 + t * 60, 1250 - t * 120, 170, 0)
    pe(img, e[2], 880, 1180 + bob(t, 12, 2, 1), 170 * eb(pr(t, 0.5, 0.3)))

def s_timer(cx, img, d, t, sc):
    for i, ln in enumerate(sc["text"]):
        p = eb(pr(t, i * 0.12, 0.25))
        if p > 0.02: tc(d, ln, W / 2, 560 + i * 170, fit(d, ln, BLK, int(140 * p), 1000), WHITE if i == 0 else GREEN, 6)
    pe(img, sc.get("emoji", "👇"), W / 2, 1110 + bob(t, 30, 3), 260 * eb(pr(t, 0.2, 0.3)))

def s_streak(cx, img, d, t, sc):
    up = sc.get("up", True); col = GREEN if up else RED
    tc(d, sc["text"], W / 2, 460, fit(d, sc["text"], BLK, 78, 1000), WHITE, 5)
    days = sc["days"][-5:]; n = len(days); gap = min(310, 900 / max(n, 1))
    for i, day in enumerate(days):
        x = W / 2 + (i - (n - 1) / 2) * gap; p = eb(pr(t, 0.15 + i * 0.2, 0.3)); r = min(120, gap * 0.4) * p
        if r > 2: d.ellipse((x - r, 800 - r, x + r, 800 + r), fill=col)
        if p > 0.5:
            pe(img, "✅" if up else "❌", x, 800, r * 1.25); d = ImageDraw.Draw(img)
            tc(d, day, x, 950, font(XB, 56), WHITE)
    mid = "📈" if up else "📉"; dot = "🟢" if up else "🔴"
    pe(img, dot, 180, 1170 + bob(t, 10), 90 * eb(pr(t, 0.9, 0.3))); pe(img, mid, W / 2, 1180 + bob(t, 14, 2, 1), 200 * eb(pr(t, 0.9, 0.3)))
    pe(img, dot, 900, 1170 + bob(t, 10, 2, 2), 90 * eb(pr(t, 0.9, 0.3)))

def s_indices(cx, img, d, t, sc):
    tc(d, sc.get("title", "THE BIG 3"), W / 2, 330, font(BLK, 70), WHITE, 4)
    ph = cx["tm"]["scenes"][cx["cur"]]["phrases"]; base = cx["tm"]["scenes"][cx["cur"]]["start"]
    for i, (nm, v, chg) in enumerate(sc["rows"]):
        appear = ph[min(i, len(ph) - 1)]["start"] - base - 0.05
        q = eo(pr(t, appear, 0.25))
        if q <= 0: continue
        up = is_up(chg); col = GREEN if up else RED
        y = 470 + i * 300; x0 = 70 - (1 - q) * 900
        d.rounded_rectangle((x0, y, x0 + 940, y + 250), radius=36, fill=PANEL, outline=col if t >= appear else PANEL, width=5)
        d.text((x0 + 45, y + 30), nm, font=font(XB, 58), fill=WHITE)
        d.text((x0 + 45, y + 120), v, font=fit(d, v, BLK, 88, 560), fill=WHITE)
        pill(d, x0 + 760, y + 125, ("▲ " if up else "▼ ") + chg.lstrip("+-−"), font(BLK, 56), col, DARK if up else WHITE, px=28, py=20,
             sc=eb(pr(t, appear + 0.1, 0.25)))

def s_mover(cx, img, d, t, sc):
    up = sc.get("up", is_up(sc["pct"])); acc = sc.get("accent", "green" if up else "red"); col = ACC[acc]
    if acc == "gold": rays(img, W / 2, 640, GOLD, t, 18, -0.6, 24); d = ImageDraw.Draw(img)
    tagfg = (40, 25, 0) if acc == "gold" else (DARK if acc == "green" else WHITE)
    pill(d, W / 2, 330, sc["tag"], font(BLK, 60), col, tagfg, sc=eb(pr(t, -0.05, 0.25)))
    e = sc.get("emoji", ["🚀", "📈", "💰"] if up else ["📉", "😬", "🧊"])
    shake = 0 if up else math.sin(t * 34) * 8 * clamp(1 - pr(t, 0.3, 1.0))
    pe(img, e[0], W / 2 + shake, 600 + bob(t, 12, 1.8), 290 * eb(pr(t, 0.0, 0.3)), bob(t, 5, 1))
    pe(img, e[1], 190, 540 + bob(t, 12, 2.2, 1), 150 * eb(pr(t, 0.2, 0.3)), -12)
    pe(img, e[2], 890, 680 + bob(t, 12, 2.2, 2), 150 * eb(pr(t, 0.3, 0.3)), 12)
    p = eo(pr(t, 0.1, 0.25))
    tc(d, sc["ticker"], W / 2, 790 + (1 - p) * 40, fit(d, sc["ticker"], BLK, 180, 1000), WHITE, 5)
    tc(d, sc["name"], W / 2, 990, fit(d, sc["name"], BOLD, 50, 980), MUTED)
    txt = ("▲ " if up else "▼ ") + sc["pct"] + "   " + sc["price"]
    pill(d, W / 2, 1130, txt, fit(d, txt, BLK, 76, 900), GREEN if up else RED, DARK if up else WHITE, sc=eb(pr(t, 0.3, 0.3)))
    q = eo(pr(t, 0.6, 0.3))
    if q > 0 and sc.get("why"): tc(d, sc["why"], W / 2, 1245 + (1 - q) * 25, fit(d, sc["why"], SEMI, 46, 980), (215, 220, 235))
    if acc == "gold":
        for i in range(50):
            r = random.Random(i); x = r.uniform(0, W); y = r.uniform(-1400, 0) + t * r.uniform(280, 560)
            if 120 < y < 1400:
                c = r.choice([GOLD, GREEN, WHITE, (120, 170, 255)]); xx_ = x + math.sin(t * 3 + i) * 25
                d.rectangle((xx_, y, xx_ + 14, y + 22), fill=c)

def s_cta(cx, img, d, t, sc):
    for i, ln in enumerate(sc["q"]):
        p = eb(pr(t, i * 0.15, 0.3))
        if p > 0.02: tc(d, ln, W / 2, 420 + i * 165, fit(d, ln, BLK, int((150 if i == 1 else 110) * p), 1000), GOLD if i == 1 else WHITE, 6)
    e = sc.get("emoji", ["🤔", "💬", "👇"])
    pe(img, e[0], 250, 1010 + bob(t, 12), 190 * eb(pr(t, 0.4, 0.3)), bob(t, 8, 1))
    pe(img, e[1], W / 2, 1000 + bob(t, 12, 2, 1), 220 * eb(pr(t, 0.5, 0.3)))
    pe(img, e[2], 830, 1010 + bob(t, 22, 3, 2), 190 * eb(pr(t, 0.6, 0.3)))
    if sc.get("follow"): pill(d, W / 2, 1250, sc["follow"], font(BLK, 56), WHITE, (10, 12, 30), sc=eb(pr(t, 1.6, 0.3)))

def s_card(cx, img, d, t, sc):
    """Teaching card: tag pill, emoji, big text lines (e.g. a formula), small line under it."""
    acc = sc.get("accent", "gold"); col = ACC.get(acc, GOLD)
    if sc.get("tag"): pill(d, W / 2, 330, sc["tag"], fit(d, sc["tag"], BLK, 58, 900), col, (40, 25, 0) if acc == "gold" else (DARK if acc == "green" else WHITE), sc=eb(pr(t, -0.05, 0.25)))
    e = sc.get("emoji", ["💡", "📚", "✨"])
    pe(img, e[0], W / 2, 590 + bob(t, 12, 1.8), 260 * eb(pr(t, 0.0, 0.3)), bob(t, 5, 1))
    pe(img, e[1], 180, 540 + bob(t, 12, 2.2, 1), 130 * eb(pr(t, 0.2, 0.3)), -12)
    pe(img, e[2], 900, 650 + bob(t, 12, 2.2, 2), 130 * eb(pr(t, 0.3, 0.3)), 12)
    big = sc.get("big", []); big = [big] if isinstance(big, str) else big
    for i, ln in enumerate(big):
        p = eb(pr(t, 0.15 + i * 0.15, 0.3))
        if p > 0.02: tc(d, ln, W / 2, 790 + i * 130, fit(d, ln, BLK, int(110 * p), 1000), WHITE if i % 2 == 0 else col, 6)
    q = eo(pr(t, 0.6, 0.3))
    if q > 0 and sc.get("sub"): tc(d, sc["sub"], W / 2, 820 + len(big) * 130 + (1 - q) * 25, fit(d, sc["sub"], SEMI, 46, 980), (215, 220, 235))

def s_table(cx, img, d, t, sc):
    """Worked example: rows appear as each spoken phrase starts; the last row is highlighted."""
    tc(d, sc.get("title", "EXAMPLE"), W / 2, 330, fit(d, sc.get("title", "EXAMPLE"), BLK, 70, 1000), WHITE, 4)
    ph = cx["tm"]["scenes"][cx["cur"]]["phrases"]; base = cx["tm"]["scenes"][cx["cur"]]["start"]
    rows = sc["rows"]; n = len(rows)
    for i, (label, val) in enumerate(rows):
        appear = ph[min(i, len(ph) - 1)]["start"] - base - 0.05
        q = eo(pr(t, appear, 0.25))
        if q <= 0: continue
        last = i == n - 1; y = 470 + i * 270; x0 = 70 - (1 - q) * 900
        d.rounded_rectangle((x0, y, x0 + 940, y + 230), radius=36, fill=(60, 48, 10) if last else PANEL, outline=GOLD if last else PANEL, width=5)
        d.text((x0 + 45, y + 28), label, font=fit(d, label, XB, 52, 850), fill=MUTED if not last else (255, 230, 160))
        d.text((x0 + 45, y + 100), val, font=fit(d, val, BLK, 92, 850), fill=GOLD if last else WHITE)
    e = sc.get("emoji")
    if e and n < 3: pe(img, e, W / 2, 470 + n * 270 + 110 + bob(t, 10, 2), 150 * eb(pr(t, 0.3, 0.3)))

def s_list(cx, img, d, t, sc):
    """Teaser list: a red banner headline in white caps, then numbered rows that start as '1) ........'
    and reveal one by one (emoji + ticker + short green label) as each spoken phrase starts.
    Everything is on screen from the very first frame so the scroll-stopping title is the first thing seen.
    rows: [[ticker, label, emoji?], ...] (up to 6); phrase 0 is the headline, phrase k reveals row k."""
    RED_B = (214, 30, 48); pulse = 1 + 0.015 * math.sin(t * 2 * math.pi * 1.2)
    bw, bh = 960 * pulse, 320 * pulse
    rays(img, W / 2, 400, (255, 90, 100), t, 14, 0.4, 18); d = ImageDraw.Draw(img)
    d.rounded_rectangle((W / 2 - bw / 2 + 6, 246, W / 2 + bw / 2 + 6, 246 + bh + 10), radius=30, fill=(90, 8, 18))
    d.rounded_rectangle((W / 2 - bw / 2, 236, W / 2 + bw / 2, 236 + bh), radius=30, fill=RED_B)
    for i, ln in enumerate(sc.get("title", ["THE LIST"])[:2]):
        tc(d, ln, W / 2, 292 + i * 128, fit(d, ln, BLK, 112, 900), WHITE, 4)
    if sc.get("sub"):
        tc(d, sc["sub"], W / 2, 584, fit(d, sc["sub"], XB, 48, 960), GOLD, 3)
    ph = cx["tm"]["scenes"][cx["cur"]]["phrases"]; base = cx["tm"]["scenes"][cx["cur"]]["start"]
    rows = sc["rows"][:6]
    for i, row in enumerate(rows):
        tk, label = row[0], row[1]; em = row[2] if len(row) > 2 else None
        y = 652 + i * 158; x0 = 60
        appear = ph[min(i + 1, len(ph) - 1)]["start"] - base - 0.05
        shown = t >= appear; k = eb(pr(t, appear, 0.3))
        if not shown:
            wob = 6 * math.sin(t * 6 + i)   # the hidden rows breathe a little so the eye waits for them
            d.rounded_rectangle((x0, y, x0 + 960, y + 138), radius=69, fill=RED_B, outline=(255, 120, 130), width=3)
            d.text((x0 + 40, y + 32), f"{i + 1})", font=font(BLK, 70), fill=WHITE)
            d.text((x0 + 175 + wob, y + 26), "?  ?  ?  ?", font=font(BLK, 70), fill=(255, 210, 215))
            continue
        grow = 1 + 0.06 * (1 - k)
        x1, x2 = x0 - 30 * (grow - 1) * 10, x0 + 960 + 30 * (grow - 1) * 10
        d.rounded_rectangle((x1, y, x2, y + 138), radius=69, fill=PANEL, outline=GREEN, width=6)
        d.text((x0 + 40, y + 32), f"{i + 1})", font=font(BLK, 70), fill=GOLD)
        d.text((x0 + 165, y + 34), tk, font=fit(d, tk, BLK, 72, 250), fill=WHITE)
        n = int(len(label) * clamp((t - appear - 0.1) / 0.4))
        if n > 0: d.text((x0 + 435, y + 46), label[:n], font=fit(d, label, XB, 52, 350), fill=GREEN)
        if em and k > 0.05: pe(img, em, x0 + 905, y + 69, 84 * k)

SCENES = {"list": s_list, "hook": s_hook, "timer": s_timer, "streak": s_streak, "indices": s_indices, "mover": s_mover, "cta": s_cta, "card": s_card, "table": s_table}
DEFAULT_BG = {"list": "blue", "hook": "gold", "timer": "blue", "streak": "green", "indices": "green", "cta": "blue", "mover": "green", "card": "blue", "table": "blue"}

def _tape(ticker):
    f = font(BOLD, 40); parts = []
    for item in ticker:
        if isinstance(item, str):   # plain scrolling text, e.g. for lessons
            parts += [(item, WHITE), ("   •   ", GOLD)]; continue
        nm, v, p = item
        up = is_up(p)
        parts += [(nm + "  ", WHITE), (v + "  ", MUTED), (("▲" if up else "▼") + str(p).lstrip("+-−"), GREEN if up else RED), ("        ", WHITE)]
    one = Image.new("RGBA", (8000, 80)); d = ImageDraw.Draw(one); x = 0
    for s_, c in parts: d.text((x, 16), s_, font=f, fill=c); x += d.textlength(s_, font=f)
    tot = max(int(x), W); one = one.crop((0, 0, tot, 80)); im = Image.new("RGBA", (tot * 3, 80))
    for r in range(3): im.paste(one, (r * tot, 0))
    return im, tot

def _words(tm):
    out = []; gid = 0
    for sc in tm["scenes"]:
        for ph in sc["phrases"]:
            ws = ph["cap"].split()
            if not ws: continue
            wts = [len(w) + 2 + 3 * sum(c.isdigit() for c in w) for w in ws]; tot = sum(wts); t = ph["start"]; k = 0
            for g in [ws[i:i + 3] for i in range(0, len(ws), 3)]:
                for w in g:
                    dd = ph["dur"] * wts[k] / tot; out.append((t, t + dd, w, gid)); t += dd; k += 1
                gid += 1
    return out

def _caption(d, T, words):
    cur = [w for w in words if w[0] <= T < w[1] + 0.15]
    if not cur: return
    grp = [w for w in words if w[3] == cur[-1][3]]
    txt = " ".join(w[2].upper() for w in grp); f = fit(d, txt, BLK, 92, 980)
    x = W / 2 - d.textlength(txt, font=f) / 2; y = 1470
    for w in grp:
        s = w[2].upper(); active = w[0] <= T
        col = GOLD if active and w is cur[-1] else (WHITE if active else (200, 205, 220))
        lift = -10 * (1 - eo(pr(T, w[0], 0.12))) if active else 0
        d.text((x, y + lift), s, font=f, fill=col, stroke_width=9, stroke_fill=(0, 0, 0)); x += d.textlength(s + " ", font=f)

def make_frame_fn(ep, tm):
    tape, tw = _tape(ep.get("ticker", []))
    words = _words(tm); ctx = {"tm": tm, "cur": 0}
    header = ep.get("header", "MARKET RECAP"); right = ep.get("header_right", ep.get("date_label", "") + " · US CLOSE")
    disclaimer = ep.get("disclaimer", "Not financial advice")
    def raw(T):
        si = 0
        for i, s in enumerate(tm["scenes"]):
            if s["start"] <= T: si = i
        ctx["cur"] = si; sc = ep["scenes"][si]; lt = T - tm["scenes"][si]["start"]
        img = bg(sc.get("bg") or sc.get("accent") or DEFAULT_BG.get(sc["type"], "blue")).copy(); d = ImageDraw.Draw(img)
        off = (T * 60) % 120
        for y in np.arange(-120 + off, H, 120): d.line((0, y, W, y), fill=(32, 40, 78), width=1)
        for x in range(0, W, 120): d.line((x, 0, x, H), fill=(32, 40, 78), width=1)
        SCENES[sc["type"]](ctx, img, d, lt, sc)
        z = 1 + 0.07 * (1 - eo(pr(lt, 0, 0.22)))
        if z > 1.001:
            cw, ch = int(W / z), int(H / z)
            img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, 92), fill=(4, 6, 16)); x = int((T * 170) % tw)
        img.alpha_composite(tape.crop((x, 0, x + W, 80)), (0, 6)); d = ImageDraw.Draw(img)
        d.rectangle((0, 92, W, 98), fill=GREEN)
        d.text((48, 140), header, font=font(BLK, 44), fill=WHITE)
        d.text((W - 48 - d.textlength(right, font=font(BOLD, 34)), 147), right, font=font(BOLD, 34), fill=MUTED)
        _caption(d, T, words)
        tc(d, disclaimer, W / 2, 1832, font(SEMI, 30), (170, 175, 200))
        d.rectangle((0, H - 12, W * T / tm["total"], H), fill=GOLD)
        if si > 0 and lt < 0.08: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - lt / 0.08)))))
        return img.convert("RGB")
    # Loop: the last 0.35 s dissolves into the opening frame, so a replay starts seamlessly (rewatches count).
    loop = ep.get("loop", True); first = {}
    def frame(T):
        img = raw(T); fade_start = tm["total"] - 0.35
        if loop and T > fade_start:
            if "img" not in first: first["img"] = raw(0.0)
            img = Image.blend(img, first["img"], clamp((T - fade_start) / 0.35))
        return img
    return frame

def render(ep, tm, out_mp4, audio_wav, crf=19):
    frame = make_frame_fn(ep, tm); nf = int(tm["total"] * FPS)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", audio_wav, "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-profile:v", "high",
                           "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out_mp4], stdin=subprocess.PIPE)
    for i in range(nf): ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close()
    if ff.wait() != 0: raise RuntimeError("ffmpeg encode failed")
    return out_mp4

def previews(ep, tm, prefix):
    frame = make_frame_fn(ep, tm); out = []
    for i, s in enumerate(tm["scenes"]):
        p = f"{prefix}{i:02d}.png"; frame(s["start"] + min(1.6, s["dur"] - 0.15)).save(p); out.append(p)
    return out
