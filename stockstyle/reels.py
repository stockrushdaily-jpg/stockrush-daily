"""Animated engineering interview question Reels (samples).
Usage: python3 reels.py spacex|boeing|tesla|amazon|all OUTDIR"""
import os, sys, math, subprocess, wave, json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 14.5
S = 2                                    # supersample factor for the diagram region
RX, RY, RW, RH = 0, 590, 1080, 720       # diagram region on screen
HERE = os.path.dirname(os.path.abspath(__file__))
INTER = "/usr/share/fonts/opentype/inter/"
F = dict(
    wide=os.path.join(HERE, "fonts", "Michroma-Regular.ttf"),
    disp=INTER + "InterDisplay-Bold.otf",
    sansb=INTER + "Inter-ExtraBold.otf",
    sans=INTER + "Inter-SemiBold.otf",
    q="/usr/share/fonts/X11/Type1/c0632bt_.pfb",               # Charter Bold
    serif="/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    serifr="/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
    serifi="/usr/share/fonts/truetype/liberation/LiberationSerif-BoldItalic.ttf",
    hand=os.path.join(HERE, "fonts", "Kalam-Bold.ttf"))
INK = (17, 17, 17); GREEN = (22, 150, 74); RED = (220, 38, 38); TEAL = (13, 139, 141); GRAY = (115, 122, 132)
_fc = {}
def font(k, size):
    key = (k, int(size))
    if key not in _fc: _fc[key] = ImageFont.truetype(F[k], int(size))
    return _fc[key]
CD = [0.0]   # video time when the countdown ends (status text stays hidden before it)
RATE = 1.7   # story speed during the explanation
VT = [0.0]   # video time, for looping motion that keeps going while the story pauses
def ease(x): x = min(max(x, 0.0), 1.0); return 1 - (1 - x) ** 3
def ramp(t, a, b): return min(max((t - a) / (b - a), 0.0), 1.0)
def clayer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

class Pen:
    """Draws in region-local coordinates on a supersampled canvas."""
    def __init__(self, img): self.img = img; self.d = ImageDraw.Draw(img)
    def P(self, pts): return [(x * S, y * S) for x, y in pts]
    def line(self, pts, fill, w, joint="curve"): self.d.line(self.P(pts), fill=fill, width=max(1, int(w * S)), joint=joint)
    def poly(self, pts, fill=None, outline=None, w=1): self.d.polygon(self.P(pts), fill=fill, outline=outline, width=int(w * S) if outline else 0)
    def rect(self, b, fill=None, outline=None, w=1): self.d.rectangle([v * S for v in b], fill=fill, outline=outline, width=int(w * S) if outline else 0)
    def rrect(self, b, r, fill=None, outline=None, w=1): self.d.rounded_rectangle([v * S for v in b], radius=r * S, fill=fill, outline=outline, width=int(w * S) if outline else 0)
    def ell(self, b, fill=None, outline=None, w=1): self.d.ellipse([v * S for v in b], fill=fill, outline=outline, width=int(w * S) if outline else 0)
    def dot(self, x, y, r, fill): self.ell([x - r, y - r, x + r, y + r], fill=fill)
    def arc(self, b, a0, a1, fill, w): self.d.arc([v * S for v in b], a0, a1, fill=fill, width=int(w * S))
    def text(self, xy, txt, fk, size, fill, anchor="la"): self.d.text((xy[0] * S, xy[1] * S), txt, font=font(fk, size * S), fill=fill, anchor=anchor)
    def tw(self, txt, fk, size): return self.d.textlength(txt, font=font(fk, size * S)) / S
    def arrow(self, a, b, fill, w, head=26):
        ang = math.atan2(b[1] - a[1], b[0] - a[0]); bx, by = b[0] - head * 0.8 * math.cos(ang), b[1] - head * 0.8 * math.sin(ang)
        self.line([a, (bx, by)], fill, w)
        self.poly([b, (b[0] - head * math.cos(ang - 0.45), b[1] - head * math.sin(ang - 0.45)),
                   (b[0] - head * math.cos(ang + 0.45), b[1] - head * math.sin(ang + 0.45))], fill=fill)
    def grad_poly(self, pts, top, bot, outline=None, w=2):
        xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
        x0, y0, x1, y1 = int(min(xs) * S) - 2, int(min(ys) * S) - 2, int(max(xs) * S) + 3, int(max(ys) * S) + 3
        hh = max(1, y1 - y0); a = np.linspace(0, 1, hh)[:, None, None]
        g = (np.array(top)[None, None, :3] * (1 - a) + np.array(bot)[None, None, :3] * a).repeat(x1 - x0, 1)
        gi = Image.fromarray(np.dstack([g, np.full((hh, x1 - x0, 1), 255)]).astype(np.uint8), "RGBA")
        m = Image.new("L", (x1 - x0, hh), 0); ImageDraw.Draw(m).polygon([(x * S - x0, y * S - y0) for x, y in pts], fill=255)
        self.img.paste(gi, (x0, y0), m)
        if outline: self.d.polygon(self.P(pts), outline=outline, width=int(w * S))
    def label_pill(self, cx, cy, txt, fk, size, fg, bg=(255, 255, 255, 235), border=None):
        tw = self.tw(txt, fk, size); self.rrect([cx - tw / 2 - 16, cy - size * 0.75, cx + tw / 2 + 16, cy + size * 0.75], size * 0.75, fill=bg, outline=border, w=3)
        self.text((cx, cy), txt, fk, size, fg, anchor="mm")
    def check_box(self, b, alpha=1.0):
        g = GREEN + (int(255 * alpha),); self.rrect(b, 26, outline=g, w=7)
        cx, cy, r = b[2] - 4, b[1] + 4, 30; self.dot(cx, cy, r, g)
        self.line([(cx - 13, cy + 1), (cx - 3, cy + 11), (cx + 15, cy - 11)], (255, 255, 255, int(255 * alpha)), 7)

def region_canvas(): return Image.new("RGBA", (RW * S, RH * S), (0, 0, 0, 0))
def shrink(c): return c.reduce(S)
def with_alpha(img, a):
    if a >= 0.999: return img
    o = img.copy(); o.putalpha(img.getchannel("A").point(lambda v: int(v * a))); return o

# ---------------- shared frame pieces ----------------
def background():
    a = np.linspace(0, 1, H)[:, None]; g = np.clip((a - 0.6) / 0.4, 0, 1) ** 1.5
    v = (250 - 34 * g).repeat(W, 1); img = np.stack([v, v, v + 1.5 * g], -1)
    return Image.fromarray(img.clip(0, 255).astype(np.uint8)).convert("RGBA")

def company_layer(c):
    L = clayer(); d = ImageDraw.Draw(L); f = font(c["font"], c["size"]); txt = c["text"]; sp = c.get("track", 0)
    widths = [d.textlength(ch, font=f) for ch in txt]; tw = sum(widths) + sp * (len(txt) - 1); x = (W - tw) / 2
    top = 250; bb = d.textbbox((0, 0), txt, font=f); y = top - bb[1]
    for ch, w in zip(txt, widths): d.text((x, y), ch, font=f, fill=c["color"]); x += w + sp
    return L, ((W - tw) / 2, top, (W + tw) / 2, top + (bb[3] - bb[1]))

def arrow_layer(bbox, prog, color):
    tip = (bbox[2] - 18, bbox[1] - 10); p0, p1 = (W + 40, 110), (tip[0] + 70, 40)
    pts = [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * tip[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * tip[1]) for t in np.linspace(0, 1, 50)]
    big = Image.new("RGBA", (W * S, 330 * S), (0, 0, 0, 0)); d = ImageDraw.Draw(big)
    n = max(2, int(len(pts) * min(prog, 1)))
    for i in range(n - 1):
        w = (17 - 7 * i / len(pts)) * S
        d.line([(pts[i][0] * S, pts[i][1] * S), (pts[i + 1][0] * S, pts[i + 1][1] * S)], fill=color, width=int(w))
        x, y = pts[i + 1]; d.ellipse([x * S - w / 2, y * S - w / 2, x * S + w / 2, y * S + w / 2], fill=color)
    if prog >= 1:
        tx, ty = pts[-1]; ax, ay = pts[-5]; ang = math.atan2(ty - ay, tx - ax)
        for da in (2.5, -2.6):
            ex, ey = tx + 66 * math.cos(ang + da), ty + 66 * math.sin(ang + da)
            d.line([(tx * S, ty * S), (ex * S, ey * S)], fill=color, width=12 * S)
            d.ellipse([ex * S - 6 * S, ey * S - 6 * S, ex * S + 6 * S, ey * S + 6 * S], fill=color)
        d.ellipse([tx * S - 6 * S, ty * S - 6 * S, tx * S + 6 * S, ty * S + 6 * S], fill=color)
    out = clayer(); out.paste(big.reduce(S), (0, 0)); return out

def wrap(txt, f, maxw):
    d = ImageDraw.Draw(Image.new("L", (1, 1))); out, cur = [], ""
    for w in txt.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: out.append(cur); cur = w
    return out + [cur]

def question_layers(q):
    f = font("q", 50); out = []
    for i, ln in enumerate(wrap(q, f, 960)):
        L = clayer(); d = ImageDraw.Draw(L); tw = d.textlength(ln, font=f); d.text(((W - tw) / 2, 418 + i * 62), ln, font=f, fill=INK); out.append(L)
    return out

def hand_layers(name):
    f = font("hand", 84); art = "an" if name[0] in "AEIOU" else "a"; out = []
    for i, ln in enumerate([f"This is {art} {name}", "interview question"]):
        L = clayer(); d = ImageDraw.Draw(L); tw = d.textlength(ln, font=f); x0 = (W - tw) / 2 + 12; y = 1355 + i * 96
        d.text((x0, y), ln, font=f, fill=INK)
        k = 0.17; yc = y + 60                  # slant like handwriting
        L = L.transform(L.size, Image.AFFINE, (1, k, -k * yc, 0, 1, 0), resample=Image.BICUBIC)
        out.append((L, x0 - 20, x0 + tw + 10))
    return out

def reveal_x(Lx, prog):
    L, x0, x1 = Lx; xe = int(x0 + (x1 - x0) * prog)
    o = clayer(); o.paste(L.crop((0, 0, max(1, xe), H)), (0, 0)); return o

# ---------------- 1. SpaceX: airplane windows ----------------
def spacex():
    pan = [(60, 40, 470, 470), (610, 40, 1020, 470)]; ctr = [(265, 255), (815, 255)]
    def window_pts(i, steps=80):
        cx, cy = ctr[i]
        if i == 0: return [(cx - 85, cy - 105), (cx + 85, cy - 105), (cx + 85, cy + 105), (cx - 85, cy + 105)]
        pts = []
        for k in range(steps):
            a = 2 * math.pi * k / steps; c, s_ = math.cos(a), math.sin(a)
            # superellipse-like rounded window
            x = 85 * math.copysign(abs(c) ** 0.7, c); y = 118 * math.copysign(abs(s_) ** 0.7, s_); pts.append((cx + x, cy + y))
        return pts
    def static(p):
        for i, (x0, y0, x1, y1) in enumerate(pan):
            dpt = 16
            p.poly([(x1, y0), (x1 + dpt, y0 + dpt), (x1 + dpt, y1 + dpt), (x1, y1)], fill=(140, 151, 164))
            p.poly([(x0, y1), (x1, y1), (x1 + dpt, y1 + dpt), (x0 + dpt, y1 + dpt)], fill=(160, 170, 182))
            p.grad_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], (226, 231, 236), (186, 194, 204), outline=(112, 124, 137), w=3)
            for k in range(9):
                for (xx, yy) in ((x0 + 22 + k * (x1 - x0 - 44) / 8, y0 + 20), (x0 + 22 + k * (x1 - x0 - 44) / 8, y1 - 20)):
                    p.dot(xx, yy, 5, (130, 141, 154)); p.dot(xx - 1.5, yy - 1.5, 2, (235, 239, 243))
            wp = window_pts(i)
            fr = [(ctr[i][0] + (x - ctr[i][0]) * 1.13, ctr[i][1] + (y - ctr[i][1]) * 1.1) for x, y in wp]
            p.poly(fr, fill=(150, 160, 172), outline=(90, 101, 114), w=3)
            p.grad_poly(wp, (205, 230, 248), (120, 168, 214), outline=(70, 80, 92), w=3)
            p.line([(ctr[i][0] - 40, ctr[i][1] - 70), (ctr[i][0] - 60, ctr[i][1] - 20)], (255, 255, 255, 150), 6)
        p.text((265, 492), "Square corners", "q", 40, INK, anchor="ma"); p.text((815, 492), "Rounded", "q", 40, INK, anchor="ma")
    def heat(p, i, amp):
        if amp <= 0: return
        if i == 0:
            for (x, y) in window_pts(0):
                for k in range(10, 0, -1):
                    r = 6 + k * 7; p.dot(x, y, r, (230, 30, 30, int(amp * (16 + 9 * (10 - k)))))
        else:
            wp = window_pts(1, 40)
            for (x, y) in wp:
                for k in (3, 2, 1): p.dot(x, y, 7 + k * 6, (245, 160, 40, int(amp * 22)))
    def dynamic(p, t):
        pul = 0.5 - 0.5 * math.cos(2 * math.pi * VT[0] / 1.3) if 2.4 < t < 10.4 else 0
        on = ramp(t, 2.4, 2.9)
        if on > 0:
            col = (37, 99, 175, int(255 * on))
            cy, L = 255, 10 + 14 * pul
            p.arrow((52, cy), (40 - L, cy), col, 7, 20); p.arrow((1044, cy), (1056 + L, cy), col, 7, 20)
            p.arrow((540 - 6, cy), (510 - L, cy), col, 7, 20); p.arrow((546, cy), (576 + L, cy), col, 7, 20)
        amp = ramp(t, 4.6, 6.2) * (0.55 + 0.45 * pul if t < 10.4 else 1)
        heat(p, 0, amp); heat(p, 1, amp * 0.7)
        cp = ramp(t, 8.3, 10.0)
        if cp > 0:
            x, y = 350, 150; segs = [(0, 0), (14, -12), (22, -9), (34, -26), (45, -24), (58, -44), (70, -47), (82, -66)]
            n = max(2, int(len(segs) * cp)); p.line([(x + a, y + b) for a, b in segs[:n]], (25, 25, 25), 5)
            if cp > 0.6: p.line([(x + 34, y - 26), (x + 50, y - 8), (x + 62, y - 6)], (25, 25, 25), 3)
        if t > 10.6: p.check_box((592, 22, 1044, 548), ease(ramp(t, 10.6, 11.0)))
        msg = ("Cabin pressurizes, the skin stretches" if t < 5.4 else "Stress piles up at the sharp corners" if t < 8.3
               else "A fatigue crack starts at the corner" if t < 10.6 else "Rounded corners spread the stress out")
        if VT[0] >= CD[0]: p.text((540, 585), msg, "q", 50, GREEN if t >= 10.6 else INK, anchor="ma")
        if 2.4 < t < 10.6:
            n = int(round(10 ** (min(1, ramp(t, 2.6, 9.8)) * 4.3)))
            if VT[0] >= CD[0]: p.text((540, 655), f"Pressure cycles: {n:,}", "serifr", 36, GRAY, anchor="ma")
    return dict(key="spacex", name="SpaceX", company=dict(text="SPACEX", font="wide", size=92, track=10, color=INK), arrow=INK,
                q="Why are airplane windows rounded instead of square?", static=static, dynamic=dynamic, answer_t=10.6,
                hook_say="Real SpaceX interview question.", q_say="Why are plane windows rounded, not square?", a_pre=2.3,
                end_say="Did you get it? Comment below.",
                cues=[(2.6, "Every flight, cabin pressure stretches the skin.", 0.08),
                      (5.4, "Stress piles up at sharp corners, and over time, a crack starts.", 0.08),
                      (10.6, "Round corners spread it out. That's why windows are oval.", 0.08)],
                source="Glassdoor, SpaceX Mechanical Engineer interview review dated Jun 8, 2026: \"Why are airplane windows ovals\"",
                url="https://www.glassdoor.com/Interview/SpaceX-Interview-E40371-RVW83662620.htm",
                caption=('SpaceX mechanical engineering interview question: why are airplane windows round, not square? ✈️\n\nCabin pressure stretches the skin on every flight. Sharp corners concentrate that stress, and after thousands of cycles a fatigue crack starts right at the corner. Rounded corners spread the stress around the opening.\n\nDid you get it? Comment your answer 👇 Save this for your next interview.\n\n#mechanicalengineering #engineeringstudent #interviewprep #spacex'))

# ---------------- 2. Boeing: how lift is generated ----------------
def naca(chord, m=0.02, pp=0.4, tk=0.12, n=70):
    xs = (1 - np.cos(np.linspace(0, np.pi, n))) / 2
    yt = 5 * tk * (0.2969 * np.sqrt(xs) - 0.126 * xs - 0.3516 * xs ** 2 + 0.2843 * xs ** 3 - 0.1036 * xs ** 4)
    yc = np.where(xs < pp, m / pp ** 2 * (2 * pp * xs - xs ** 2), m / (1 - pp) ** 2 * ((1 - 2 * pp) + 2 * pp * xs - xs ** 2))
    return xs * chord, (yc + yt) * chord, (yc - yt) * chord

def boeing():
    chord, cx0, cy0, aoa = 600, 240, 300, math.radians(7)
    xs, yu, yl = naca(chord)
    def tr(x, y):  # local airfoil coords (y up) -> region coords, rotated nose-up
        X, Y = x - chord * 0.35, y
        xr = X * math.cos(aoa) + Y * math.sin(aoa); yr = -X * math.sin(aoa) + Y * math.cos(aoa)
        return (cx0 + chord * 0.35 + xr, cy0 - yr)
    up = [tr(x, y) for x, y in zip(xs, yu)]; lo = [tr(x, y) for x, y in zip(xs, yl)]
    foil = up + lo[::-1]
    upx = np.array([p[0] for p in up]); upy = np.array([p[1] for p in up]); lox = np.array([p[0] for p in lo]); loy = np.array([p[1] for p in lo])
    xle, xte = min(upx.min(), lox.min()), max(upx.max(), lox.max())
    gx = np.linspace(10, 1070, 400)
    def surf(arrx, arry, x): return np.interp(x, arrx, arry, left=np.nan, right=np.nan)
    lines = []
    for off in (-72, -140, -212, -290, 78, 150, 225):
        above = off < 0; f = math.exp(-abs(off) / 240)
        y = cy0 + off - 40 * np.exp(-((gx - (xle - 40)) / 120) ** 2) * f + 115 * f / (1 + np.exp(-(gx - xte + 20) / 80))
        su = surf(upx, upy, gx) if above else surf(lox, loy, gx)
        clr = abs(off) * 0.62
        bump = np.where(np.isnan(su), 0, 0)
        if above:
            lim = np.where(np.isnan(su), np.inf, su - clr); y = np.minimum(y, lim)
        else:
            lim = np.where(np.isnan(su), -np.inf, su + clr); y = np.maximum(y, lim)
        k = np.exp(-np.linspace(-3, 3, 41) ** 2); k /= k.sum()
        yp = np.pad(y, 20, mode="edge"); y = np.convolve(yp, k, "valid")
        speed = 1 + (0.9 if above else -0.25) * np.exp(-((gx - (xle + xte) / 2) / 230) ** 2) * f * 1.6
        seg = np.hypot(np.diff(gx), np.diff(y)); tcum = np.concatenate([[0], np.cumsum(seg / (speed[:-1] * 260))])
        lines.append(dict(x=gx, y=y, T=tcum, above=above))
    def static(p):
        sh = [(x + 8, y + 12) for x, y in foil]; p.poly(sh, fill=(0, 0, 0, 30))
        p.grad_poly(foil, (214, 222, 231), (110, 124, 140), outline=(60, 72, 86), w=3)
        p.line(up[3:45], (255, 255, 255, 170), 4)
    def dynamic(p, t):
        dp = ramp(t, 1.9, 3.3)
        for L in lines:
            n = int(len(L["x"]) * dp)
            if n > 1: p.line(list(zip(L["x"][:n], L["y"][:n])), (150, 185, 212), 3)
        if t > 3.3:
            for L in lines:
                Tt = L["T"][-1]; gap = 0.16
                for k in range(int(Tt / gap) + 1):
                    tt = (k * gap + VT[0] * 0.55) % Tt
                    x = np.interp(tt, L["T"], L["x"]); y = np.interp(tt, L["T"], L["y"])
                    p.dot(x, y, 6, TEAL if L["above"] else (40, 110, 160))
        a = ease(ramp(t, 5.0, 5.5))
        if a > 0:
            p.label_pill(400, 176, "−  Low pressure", "sansb", 34, (37, 99, 235, int(255 * a)), (255, 255, 255, int(235 * a)))
            p.label_pill(470, 432, "+  High pressure", "sansb", 34, (221, 107, 32, int(255 * a)), (255, 255, 255, int(235 * a)))
        b = ease(ramp(t, 7.6, 8.6))
        if b > 0:
            p.arrow((600, 262), (600, 262 - 200 * b), GREEN, 15, 40)
            p.label_pill(675, 110, "LIFT", "sansb", 44, GREEN + (int(255 * b),), (255, 255, 255, int(235 * b)))
            p.arrow((930, 390), (930 + 45 * b, 390 + 110 * b), (221, 107, 32), 10, 30)
            p.label_pill(905, 535, "Air pushed down", "sansb", 30, (221, 107, 32, int(255 * b)), (255, 255, 255, int(235 * b)))
        msg = ("Air bends around the tilted wing" if t < 5.0 else "Air on top speeds up, pressure drops" if t < 7.6
               else "Wing pushes air down, air pushes it up")
        if VT[0] >= CD[0]: p.text((540, 585), msg, "q", 50, GREEN if t >= 7.6 else INK, anchor="ma")
        if t > 10.2: p.text((540, 652), "(\"Equal transit time\" is a myth: top air arrives first.)", "serifr", 32, GRAY + (int(255 * ramp(t, 10.2, 10.7)),), anchor="ma")
    return dict(key="boeing", name="Boeing", company=dict(text="Boeing", font="disp", size=130, track=2, color=(16, 48, 110)), arrow=INK,
                q="How does a wing actually generate lift?", static=static, dynamic=dynamic, answer_t=7.6,
                hook_say="Real Boeing interview question.", q_say="How does a wing actually make lift?", a_pre=1.85,
                end_say="Did you get it? Comment below.",
                cues=[(2.0, "The tilted wing bends the air around it.", 0.08),
                      (5.0, "Air on top speeds up, so its pressure drops.", 0.08),
                      (7.6, "The wing shoves air down, so the air pushes it up. That's lift.", 0.08)],
                source="Glassdoor, Boeing Engineer interview review posted Dec 24, 2025 (interview June 2024): \"Aerodynamics of an airplane, how lift is generated\"",
                url="https://www.glassdoor.com.au/Interview/Boeing-Interview-E102-RVW101961109.htm",
                caption=('Boeing aerospace engineering interview question: how does a wing actually generate lift? 🛫\n\nThe tilted, curved wing turns the airflow downward. Air over the top speeds up and its pressure drops, while the bottom sees higher pressure. Push air down and the air pushes the wing up. The "equal transit time" explanation is a myth.\n\nDid you get it? Comment your answer 👇 Save this for your next interview.\n\n#aerospaceengineering #aerodynamics #engineeringstudent #boeing'))

# ---------------- 3. Tesla: buck converter ----------------
def tesla():
    top, bot = 115, 335; xb, xs0, xs1, xn, xl0, xl1, xc, xr = 90, 225, 320, 385, 455, 680, 770, 930
    def coil(p, x0, x1, y):
        p.line([(x0 - 8, y), (x0 + 6, y)], (150, 85, 30), 9)
        n = 8; w = (x1 - x0) / n
        for k in range(n):
            a = x0 + k * w
            p.arc([a - 4, y - 36, a + w + 18, y + 22], 180, 360, (165, 92, 32), 13)
        for k in range(n):
            a = x0 + k * w
            p.arc([a - 4, y - 36, a + w + 18, y + 22], 180, 360, (214, 136, 62), 6)
    def static(p):
        wire = (40, 44, 50)
        segs = [[(xb, top), (xs0, top)], [(xs1, top), (xl0, top)], [(xl1, top), (xr, top)], [(xr, top), (xr, bot)],
                [(xr, bot), (xb, bot)], [(xb, bot), (xb, 250)], [(xb, 200), (xb, top)], [(xc, top), (xc, 175)], [(xc, 287), (xc, bot)],
                [(xn, top), (xn, 185)], [(xn, 263), (xn, bot)], [(xr, top), (xr, 150)]]
        for sgm in segs: p.line(sgm, wire, 6)
        p.line([(xb - 50, 200), (xb + 50, 200)], wire, 7); p.line([(xb - 28, 250), (xb + 28, 250)], wire, 15)
        p.text((xb + 62, 225), "12 V", "q", 46, INK, anchor="lm"); p.text((xb - 74, 172), "+", "sansb", 36, INK)
        # diode (cathode at the top)
        p.poly([(xn - 34, 263), (xn + 34, 263), (xn, 200)], fill=(30, 30, 34)); p.line([(xn - 36, 195), (xn + 36, 195)], (30, 30, 34), 9)
        p.line([(xn, 185), (xn, 197)], wire, 6); p.text((xn + 48, 230), "D", "q", 46, INK, anchor="lm")
        coil(p, xl0, xl1, top + 4); p.text(((xl0 + xl1) / 2, top - 40), "L", "q", 54, INK, anchor="mb")
        # capacitor: blue box
        p.rrect([xc - 36, 175, xc + 36, 287], 8, fill=(37, 86, 140), outline=(22, 52, 90), w=3)
        p.rrect([xc - 36, 175, xc + 36, 191], 6, fill=(70, 120, 175)); p.text((xc + 14, 201), "+", "sansb", 24, (200, 220, 240))
        p.text((xc - 56, 230), "C", "q", 54, INK, anchor="rm")
        # load resistor: beige cylinder
        p.rect([xr - 12, 150, xr + 12, 165], fill=(170, 176, 184)); p.rect([xr - 12, 295, xr + 12, 310], fill=(170, 176, 184))
        p.grad_poly([(xr - 30, 165), (xr + 30, 165), (xr + 30, 295), (xr - 30, 295)], (236, 222, 190), (196, 176, 136), outline=(140, 122, 90), w=2)
        p.line([(xr, 310), (xr, bot)], wire, 6)
        p.text((xr + 44, 230), "Load", "q", 38, INK, anchor="lm")
        for (x, y) in [(xb, top), (xn, top), (xc, top), (xr, top), (xn, bot), (xc, bot), (xr, bot), (xb, bot)]:
            p.dot(x, y, 7, (20, 140, 150))
        # graph axes
        p.line([(110, 660), (1010, 660)], INK, 4); p.arrow((990, 660), (1020, 660), INK, 4, 18)
        p.line([(110, 660), (110, 440)], INK, 4); p.arrow((110, 455), (110, 425), INK, 4, 18)
        p.text((128, 440), "Vout", "q", 40, INK, anchor="lm"); p.text((1010, 676), "Time", "q", 40, INK, anchor="ra")
    gy0, gscale = 660, 200 / 12
    def vout(tau):
        v = 5 * (1 - np.exp(-tau / 0.16) * (np.cos(2 * np.pi * tau / 0.34) + 0.35 * np.sin(2 * np.pi * tau / 0.34)))
        tri = 2 * np.abs((tau * 42) % 1 - 0.5) - 0.5
        return v + 0.35 * tri * np.clip(tau / 0.1, 0, 1)
    def flow_path(on):
        if on: return [(xb, 225), (xb, top), (xs0, top), (xs1, top), (xn, top), (xl1, top), (xr, top), (xr, bot), (xb, bot), (xb, 250)]
        return [(xn, 263), (xn, top), (xl1, top), (xr, top), (xr, bot), (xn, bot), (xn, 263)]
    def along(path, u):
        segs = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]; L = sum(segs); u = u % L
        for i, sl in enumerate(segs):
            if u <= sl: f = u / sl; return (path[i][0] + (path[i + 1][0] - path[i][0]) * f, path[i][1] + (path[i + 1][1] - path[i][1]) * f)
            u -= sl
        return path[-1]
    def state(t):
        if t < 4.4: return True, 1
        if t < 7.0: return False, 1
        ph = (VT[0] * 2.5) % 1; return ph < 0.42, 2
    def dynamic(p, t):
        on, mode = state(t); wire = (40, 44, 50)
        end = (xs1 - 9, top - 5) if on else (xs1 - 22, top - 58)
        p.line([(xs0, top), end], (55, 60, 68), 8)
        for x in (xs0, xs1): p.ell([x - 10, top - 10, x + 10, top + 10], fill=(255, 255, 255), outline=(40, 44, 50), w=4)
        p.dot(xs0, top, 4, (40, 44, 50))
        p.text(((xs0 + xs1) / 2, top + 24), "Switch", "q", 34, INK, anchor="ma")
        p.text(((xs0 + xs1) / 2, top + 62), "ON" if on else "OFF", "sansb", 26, (200, 120, 0) if on else GRAY, anchor="ma")
        if 2.0 < t:
            path = flow_path(on); col = (255, 170, 0) if on else (20, 160, 170)
            Lp = sum(math.dist(path[i], path[i + 1]) for i in range(len(path) - 1))
            for k in range(int(Lp / 60)):
                x, y = along(path, k * 60 + VT[0] * 170); p.dot(x, y, 7, col)
        if t > 6.0:
            p.line([(110, gy0 - 5 * gscale), (1000, gy0 - 5 * gscale)], (22, 150, 74, 170), 3)
            p.text((1000, gy0 - 5 * gscale - 10), "5 V", "sansb", 30, GREEN, anchor="rb")
            tau_now = ramp(t, 6.5, 9.5) * 1.0
            if tau_now > 0.002:
                taus = np.linspace(0, tau_now, max(2, int(500 * tau_now)))
                xs_ = 110 + taus * 880; ys_ = gy0 - vout(taus) * gscale
                p.line(list(zip(xs_, ys_)), TEAL, 4); p.dot(xs_[-1], ys_[-1], 8, TEAL)
        if t < 7.0:
            msg = "Switch ON: inductor stores energy" if on else "Switch OFF: diode keeps current flowing"
        elif t < 9.6: msg = "Switch fast: LC averages the pulses"
        else: msg = "Vout = D × Vin, so D = 5/12 ≈ 42%"
        if VT[0] >= CD[0]: p.text((540, 362), msg, "serif", 44, GREEN if t >= 9.6 else INK, anchor="ma")
    return dict(key="tesla", name="Tesla", company=dict(text="TESLA", font="wide", size=104, track=22, color=(227, 25, 55)), arrow=(227, 25, 55),
                q="How does a buck converter turn 12 V into 5 V? What duty cycle does it need?", static=static, dynamic=dynamic, answer_t=9.6,
                hook_say="Real Tesla interview question.", q_say="How does a buck converter turn twelve volts into five?", a_pre=1.95,
                end_say="Did you get it? Comment below.",
                cues=[(2.3, "Switch on: current builds in the inductor.", 0.08),
                      (4.4, "Switch off: the diode keeps it flowing.", 0.08),
                      (9.6, "Flip it fast, and the output is duty cycle times input. About forty two percent.", 0.08)],
                source="Glassdoor, Tesla Low Voltage Engineer interview, Oct 23, 2021: \"Do you know what a buck converter is?\" (plus questions on current and voltage in a buck circuit)",
                url="https://www.glassdoor.com/Interview/Tesla-Interview-E43129-RVW54395936.htm",
                caption=("Tesla electrical engineering interview question: how does a buck converter turn 12 V into 5 V? ⚡\n\nThe switch chops 12 V on and off. When it's on, the inductor stores energy; when it's off, the diode keeps current flowing. The LC filter averages the pulses, so Vout = D × Vin: a duty cycle of about 42%.\n\nDid you get it? Comment your answer 👇 Save this for your next interview.\n\n#electricalengineering #powerelectronics #engineeringstudent #tesla"))

# ---------------- 4. Amazon: trapping rain water ----------------
def amazon():
    Hs = [4, 1, 3, 0, 2, 5, 1, 2]; n = len(Hs); bw, gap = 96, 10; x0 = (W - (n * bw + (n - 1) * gap)) / 2; base, unit = 470, 64
    def bx(i): return x0 + i * (bw + gap)
    # two-pointer trace
    steps = []; l, r, lm, rm, tot = 0, n - 1, 0, 0, 0
    while l < r:
        if Hs[l] < Hs[r]:
            lm = max(lm, Hs[l]); add = lm - Hs[l]; tot += add; steps.append(("L", l, l, r, lm, rm, add, tot)); l += 1
        else:
            rm = max(rm, Hs[r]); add = rm - Hs[r]; tot += add; steps.append(("R", r, l, r, lm, rm, add, tot)); r -= 1
    level = {s[1]: Hs[s[1]] + s[6] for s in steps}
    T0, DT = 4.2, 0.72
    def bar(p, i, h):
        x = bx(i); yt = base - h * unit; d = 14
        if h > 0:
            p.poly([(x + bw, yt), (x + bw + d, yt - d), (x + bw + d, base - d), (x + bw, base)], fill=(110, 122, 136))
            p.poly([(x, yt), (x + d, yt - d), (x + bw + d, yt - d), (x + bw, yt)], fill=(196, 204, 214))
            p.grad_poly([(x, yt), (x + bw, yt), (x + bw, base), (x, base)], (160, 170, 182), (120, 132, 146), outline=(85, 96, 110), w=2)
    def static(p):
        p.line([(x0 - 30, base), (x0 + n * (bw + gap) + 10, base)], INK, 5)
        for i in range(n): p.text((bx(i) + bw / 2, base + 14), str(i), "serifr", 28, GRAY, anchor="ma")
    def dynamic(p, t):
        for i, h in enumerate(Hs):
            g = ease(ramp(t, 1.4 + i * 0.12, 2.0 + i * 0.12)); hh = h * g
            # water first (behind bar outline), only after its step
            for k, s in enumerate(steps):
                if s[1] == i and s[6] > 0:
                    w = ease(ramp(t, T0 + k * DT + 0.15, T0 + k * DT + 0.55))
                    if w > 0:
                        y1 = base - Hs[i] * unit; y0 = y1 - s[6] * unit * w
                        p.rect([bx(i) - gap / 2 - 1, y0, bx(i) + bw + gap / 2 + 1, y1], fill=(96, 165, 250, 205))
                        p.line([(bx(i) - gap / 2, y0), (bx(i) + bw + gap / 2, y0)], (191, 219, 254), 4)
            bar(p, i, hh)
            if g > 0.9: p.text((bx(i) + bw / 2, base - h * unit - 26), str(h), "q", 34, INK, anchor="mb")
        if 2.6 < t < 4.2:   # rain
            rng = np.random.default_rng(int(VT[0] * 30))
            for _ in range(26):
                x = rng.uniform(x0, x0 + n * (bw + gap)); y = rng.uniform(-10, 400); p.line([(x, y), (x - 6, y + 26)], (96, 165, 250, 190), 4)
        k = int((t - T0) // DT) if t >= T0 else -1
        if 0 <= k < len(steps):
            side, idx, l, r, lm, rm, add, tot = steps[k]
            for pos, lab, col in ((l, "L", TEAL), (r, "R", (221, 107, 32))):
                cx = bx(pos) + bw / 2; p.poly([(cx, 520), (cx - 18, 548), (cx + 18, 548)], fill=col)
                p.text((cx, 552), lab, "sansb", 30, col, anchor="ma")
            p.text((540, 600), f"left max {lm}  ·  right max {rm}  →  move the smaller side", "serif", 36, INK, anchor="ma")
            p.text((540, 652), f"Water trapped: {tot}", "sansb", 44, (37, 99, 235), anchor="ma")
        elif k >= len(steps):
            tot = steps[-1][7]
            p.text((540, 570), f"Answer: {tot} units of water", "sansb", 52, GREEN, anchor="ma")
            p.text((540, 645), "Two pointers, one pass: O(n) time, O(1) space", "serif", 38, INK, anchor="ma")
    return dict(key="amazon", name="Amazon", company=dict(text="Amazon", font="disp", size=130, track=0, color=INK), arrow=INK,
                q="Rain falls on these bars. How many units of water stay trapped between them?", static=static, dynamic=dynamic, answer_t=T0 + len(steps) * DT,
                hook_say="Real Amazon coding question.", q_say="Rain falls on these bars. How much water gets trapped?", a_pre=3.0,
                end_say="Did you get eleven? Comment below.",
                cues=[(T0, "Pointers at both ends. Track the tallest bar on each side.", 0.08),
                      (T0 + 3 * DT, "Move the smaller side. Water is that max, minus the bar.", 0.08),
                      (T0 + len(steps) * DT, "Eleven units. One pass, O of n.", 0.08)],
                source="Glassdoor, Amazon SDE interview question posted May 24, 2022: \"minimum substring and trap water problem\"",
                url="https://www.glassdoor.ca/Interview/minimum-substring-and-trap-water-problem-QTN_5461714.htm",
                caption=('Amazon coding interview question (LeetCode-style): how much rain water gets trapped between bars of height 4, 1, 3, 0, 2, 5, 1, 2? 🌧️\n\nWater above each bar = min(tallest on the left, tallest on the right) minus its height. Two pointers do it in one pass: always move the side with the smaller max. Answer: 11 units, O(n) time, O(1) space.\n\nDid you get 11? Drop your solution in the comments 👇 Save this for your next interview.\n\n#leetcode #codinginterview #softwareengineer #dsa'))

# ---------------- audio ----------------
SR = 24000
KOKORO_DIR = os.environ.get("KOKORO_DIR", "/tmp/kokoro"); PB_PATH = os.environ.get("PLAYBOOK", "/mnt/project-files/instagram-video/pipeline-posting/interview/playbook.json")
PB = json.load(open(PB_PATH)) if os.path.exists(PB_PATH) else {}
PBR = PB.get("render", {})
VOICE = PBR.get("voice", "af_heart")   # most natural Kokoro voice
_K = None
def kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    return _K

def synth(text):
    s, sr = kokoro().create(text, voice=VOICE, speed=float(PBR.get("speed", 1.1)), lang="en-us"); assert sr == SR
    s = s.astype(np.float32); idx = np.where(np.abs(s) > 0.01)[0]
    return s[max(idx[0] - 120, 0): idx[-1] + 1200] if len(idx) else s

def plan_voice(spec, anim_end):
    """Lay voice lines out in time and build the anim-time <-> video-time map."""
    clips, pts = [], [(0.0, 0.0)]; prev_a, prev_v, prev_end = 0.0, 0.0, 0.3
    for a, text, gap in spec["cues"]:
        v = max(prev_end, prev_v + (a - prev_a)); s = synth(text)
        clips.append((v, s)); pts.append((a, v)); prev_end = v + len(s) / SR + gap; prev_a, prev_v = a, v
    v_end = max(prev_end + 1.0, prev_v + min(anim_end - prev_a, 3.2)); pts.append((anim_end, v_end))
    return clips, pts, v_end

def warp(v, pts):
    """Video time -> story time: play in real time up to the next voice cue, then hold until the voice gets there."""
    for (a0, v0), (a1, v1) in zip(pts, pts[1:]):
        if v <= v1 or (a1, v1) == pts[-1]:
            if (a1, v1) == pts[-1] and (v1 - v0) * RATE < a1 - a0:     # last stretch: compress to fit
                return a0 + (a1 - a0) * min(1.0, (v - v0) / max(1e-6, v1 - v0))
            return a0 + min(max(v - v0, 0.0) * RATE, a1 - a0)
    return pts[-1][0]

def unwarp(a, pts):
    for (a0, v0), (a1, v1) in zip(pts, pts[1:]):
        if a <= a1: return v0 + (a - a0) * ((v1 - v0) / (a1 - a0) if (a1, v1) == pts[-1] and v1 - v0 < a1 - a0 else 1.0 / RATE)
    return pts[-1][1]

def music_bed(dur):
    n = int(dur * SR); a = np.zeros(n, np.float32); rng = np.random.default_rng(3); beat = 60 / 112
    def add(sig, at):
        i = int(at * SR)
        if i < n: j = min(n, i + len(sig)); a[i:j] += sig[:j - i]
    def env(L, at, dc): x = np.arange(L) / SR; return np.minimum(x / at, 1) * np.exp(-x / dc)
    L = int(0.3 * SR); x = np.arange(L) / SR
    kick = np.sin(2 * np.pi * (48 + 100 * np.exp(-x * 35)) * x) * np.exp(-x * 11)
    hl = int(0.05 * SR); hat = np.diff(rng.standard_normal(hl), prepend=0) * env(hl, 0.001, 0.012)
    roots = [55.0, 43.65, 65.41, 49.0]; chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [261.63, 329.63, 392], [196, 246.94, 293.66]]
    for b in range(int(dur / beat) + 1):
        at = b * beat; bar = (b // 4) % 4
        add(kick * 0.22, at); add(hat * 0.07, at + beat / 2)
        Lb = int(beat * SR); xb = np.arange(Lb) / SR; add(np.sin(2 * np.pi * roots[bar] * xb) * env(Lb, 0.005, 0.25) * 0.08, at)
        if b % 2 == 0:
            Ls = int(0.6 * SR); xs = np.arange(Ls) / SR
            add(sum(np.sin(2 * np.pi * f * xs) for f in chords[bar]) * env(Ls, 0.01, 0.35) * 0.025, at)
    return a / max(1e-6, np.abs(a).max())

def make_audio(path, dur, clips, chime_t, workdir, ticks=(), whoosh_t=None):
    import soundfile as sf
    n = int(dur * SR); voice = np.zeros(n, np.float32)
    for v, s in clips: i = int(v * SR); j = min(n, i + len(s)); voice[i:j] += s[:j - i]
    voice /= max(1e-6, np.abs(voice).max()) / 0.9
    raw, fx = os.path.join(workdir, "voice_raw.wav"), os.path.join(workdir, "voice_fx.wav"); sf.write(raw, voice, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                    "highpass=f=80,equalizer=f=200:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=3,"
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2", "-ar", str(SR), fx], check=True)
    voice, _ = sf.read(fx, dtype="float32"); voice = voice[:n] if len(voice) >= n else np.pad(voice, (0, n - len(voice)))
    voice /= max(1e-6, np.abs(voice).max()) / 0.9
    act = np.convolve((np.abs(voice) > 0.03).astype(np.float32), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
    bed = music_bed(dur) * (0.22 - 0.14 * np.clip(act * 3, 0, 1))
    fxs = np.zeros(n, np.float32)
    x = np.arange(int(1.2 * SR)) / SR; ch = (np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1318.5 * x)) * np.exp(-x * 3.5) * 0.12
    i = int(chime_t * SR); j = min(n, i + len(ch)); fxs[i:j] += ch[:j - i]
    xt = np.arange(int(0.06 * SR)) / SR; tk = (np.sin(2 * np.pi * 1500 * xt) + 0.5 * np.sin(2 * np.pi * 3000 * xt)) * np.exp(-xt * 90) * 0.35
    for tt in ticks:
        i = int(tt * SR); j = min(n, i + len(tk)); fxs[i:j] += tk[:j - i]
    if whoosh_t is not None:
        wl = int(0.45 * SR); rng = np.random.default_rng(7)
        w = np.convolve(rng.standard_normal(wl), np.ones(9) / 9, "same") * np.sin(np.linspace(0, np.pi, wl)) ** 2 * 0.28
        i = max(0, int((whoosh_t - 0.3) * SR)); j = min(n, i + wl); fxs[i:j] += w[:j - i]
    mix = voice + bed + fxs; mix[-int(0.4 * SR):] *= np.linspace(1, 0, int(0.4 * SR)); mix /= max(1.0, np.abs(mix).max() / 0.95)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes())
    os.remove(raw); os.remove(fx)

# ---------------- render ----------------
def hook_sticker(prog):
    L = clayer(); d = ImageDraw.Draw(L); f = font("sansb", 36); txt = "3-SECOND CHALLENGE"
    tw = d.textlength(txt, font=f); w, h = int(tw + 56), 68
    st = Image.new("RGBA", (w + 20, h + 20), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([10, 10, 10 + w, 10 + h], radius=34, fill=(225, 29, 46))
    sd.text((10 + w / 2, 10 + h / 2), txt, font=f, fill="white", anchor="mm")
    sc = 0.6 + 0.4 * ease(prog) + 0.08 * math.sin(min(prog, 1) * math.pi)
    st = st.rotate(3, resample=Image.BICUBIC, expand=True)
    st = st.resize((max(1, int(st.width * sc)), max(1, int(st.height * sc))), Image.BICUBIC)
    L.paste(st, (int(540 - st.width / 2), int(588 - st.height / 2)), st); return L

def countdown_zone(n, frac):
    L = clayer(); d = ImageDraw.Draw(L); cx, cy, r = 250, 1450, 74
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(225, 225, 228), width=12)
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, -90 + 360 * frac, fill=(225, 29, 46), width=12)
    d.text((cx, cy + 4), str(n), font=font("sansb", 86), fill=INK, anchor="mm")
    f = font("hand", 74); d.text((370, 1395), "Lock in", font=f, fill=INK); d.text((370, 1480), "your answer!", font=f, fill=INK)
    return L

def end_zone():
    L = clayer(); d = ImageDraw.Draw(L); f = font("hand", 84)
    for i, ln in enumerate(["Did you get it?", "Comment below!"]):
        tw = d.textlength(ln, font=f); d.text(((W - tw) / 2, 1355 + i * 96), ln, font=f, fill=(225, 29, 46) if i else INK)
    return L

def highlight_layer(nlines, prog):
    L = clayer(); d = ImageDraw.Draw(L); f = font("q", 50)
    return L

def render(spec, outdir):
    os.makedirs(outdir, exist_ok=True)
    bg = background(); comp, bbox = company_layer(spec["company"]); arrow_full = arrow_layer(bbox, 1, spec["arrow"])
    base = bg.copy(); base.alpha_composite(comp); base.alpha_composite(arrow_full)
    qtxt = wrap(spec["q"], font("q", 50), 960)
    qls = question_layers(spec["q"]); hands = hand_layers(spec["name"]); ident = clayer()
    for h in hands: ident.alpha_composite(h[0])
    endz = end_zone()
    sc = region_canvas(); spec["static"](Pen(sc)); static_small = shrink(sc)

    # --- voice plan in video time
    clips = []; v = 0.12
    for txt in (spec["hook_say"], spec["q_say"]):
        sm = synth(txt); clips.append((v, sm)); v += len(sm) / SR + 0.12
    NCD = int(PBR.get("countdown_s", 3)); cd_start = v + 0.1; cd_end = cd_start + NCD; CD[0] = cd_end
    pts = [(spec["a_pre"], cd_end)]; prev_a, prev_v, prev_end = spec["a_pre"], cd_end, cd_end + 0.15
    for a, txt, gap in spec["cues"]:
        vv = max(prev_end, prev_v + (a - prev_a) / RATE); sm = synth(txt); clips.append((vv, sm)); pts.append((a, vv))
        prev_end = vv + len(sm) / SR + gap; prev_a, prev_v = a, vv
    a_end = min(DUR, prev_a + 2.5); v_end = max(prev_end + 0.2, prev_v + (a_end - prev_a) / RATE); pts.append((a_end, v_end))
    end_start = prev_end + 0.15; sm = synth(spec["end_say"]); clips.append((end_start, sm))
    vdur = max(end_start + len(sm) / SR + 0.6, v_end); XF = 0.45
    def anim_at(vt):
        if vt < cd_end: return spec["a_pre"]
        return warp(vt, pts)
    answer_v = unwarp(spec["answer_t"], pts) if spec["answer_t"] > spec["a_pre"] else cd_end

    def frame(vt):
        VT[0] = vt; t = anim_at(vt); im = base.copy()
        hp = ease(ramp(vt, 0.12, 0.6))
        if hp > 0:
            hl = clayer(); hd = ImageDraw.Draw(hl); f = font("q", 50)
            for i, ln in enumerate(qtxt):
                tw = hd.textlength(ln, font=f); x0 = (W - tw) / 2 - 10; y0 = 418 + i * 62 + 6
                hd.rounded_rectangle([x0, y0, x0 + (tw + 20) * hp, y0 + 52], radius=8, fill=(255, 226, 92, 200))
            im.alpha_composite(hl)
        for L in qls: im.alpha_composite(L)
        reg = clayer(); reg.paste(static_small, (RX, RY))
        dc = region_canvas(); spec["dynamic"](Pen(dc), t); tmp = clayer(); tmp.paste(shrink(dc), (RX, RY)); reg.alpha_composite(tmp)
        im.alpha_composite(reg)
        if vt < cd_end: im.alpha_composite(hook_sticker(ramp(vt, 0.15, 0.45)))
        if cd_start <= vt < cd_end:
            k = int(vt - cd_start); im.alpha_composite(countdown_zone(NCD - k, 1 - ((vt - cd_start) % 1.0)))
        elif vt >= end_start: im.alpha_composite(endz)
        else: im.alpha_composite(ident)
        if vt < 0.3:   # punch-in
            s = 1.0 + 0.06 * (1 - ease(vt / 0.3)); big = im.resize((int(W * s), int(H * s)), Image.BILINEAR)
            im = big.crop(((big.width - W) // 2, (big.height - H) // 2, (big.width - W) // 2 + W, (big.height - H) // 2 + H))
        return im.convert("RGB")

    f0 = frame(0.0); fx0 = None
    frame(cd_start - 0.05).save(os.path.join(outdir, "cover.jpg"), quality=92)
    frame(end_start - 0.3).save(os.path.join(outdir, "answer-frame.jpg"), quality=88)
    with open(os.path.join(outdir, "caption.txt"), "w") as f: f.write(spec["caption"] + "\n")
    with open(os.path.join(outdir, "source.txt"), "w") as f: f.write(spec["source"] + "\n" + spec["url"] + "\n")
    wav = os.path.join(outdir, "audio.wav")
    if spec.get("meta"):
        json.dump({**spec["meta"], "company": spec["name"], "length_s": round(vdur, 1), "voice": VOICE, "countdown_s": NCD, "version": "v2"},
                  open(os.path.join(outdir, "meta.json"), "w"), indent=1)
    make_audio(wav, vdur, clips, answer_v, outdir, ticks=[cd_start + i for i in range(NCD)], whoosh_t=cd_end)
    mp4 = os.path.join(outdir, "video.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
                           "-af", "loudnorm=I=-14:TP=-1:LRA=11,aresample=48000", "-ac", "2", "-c:a", "aac", "-profile:a", "aac_low", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
    for i in range(int(vdur * FPS)):
        vt = i / FPS; fr = frame(vt)
        if vt > vdur - XF: fr = Image.blend(fr, f0, ease((vt - (vdur - XF)) / XF))
        ff.stdin.write(fr.tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print(spec["key"], f"{vdur:.1f}s", flush=True); return mp4


# ---------------- 5. Tesla: electron drift ----------------
def tesla_drift():
    top, bot, xl, xr = 110, 390, 110, 960; bx, by = xr, 250
    rng = np.random.default_rng(11); N = 34
    ex = np.linspace(xl + 30, xr - 30, N) + rng.uniform(-8, 8, N); ey = top + rng.uniform(-16, 16, N); ph = rng.uniform(0, 6.28, N)
    loop = [(xl, 200), (xl, top), (xr, top), (xr, by - 60)]
    def static(p):
        wire = (60, 64, 70)
        p.line([(xr, by + 62), (xr, bot), (xl, bot), (xl, 300)], wire, 7)
        p.line([(xl, 200), (xl, top + 26)], wire, 7); p.line([(xr, top + 26), (xr, by - 60)], wire, 7)
        p.line([(xl - 50, 200), (xl + 50, 200)], wire, 7); p.line([(xl - 28, 250), (xl + 28, 250)], wire, 15); p.line([(xl, 250), (xl, 300)], wire, 7)
        p.text((xl + 60, 222), "Battery", "q", 34, INK, anchor="lm")
        p.grad_poly([(xl - 4, top - 27), (xr + 4, top - 27), (xr + 4, top + 27), (xl - 4, top + 27)], (232, 168, 120), (176, 104, 60), outline=(120, 70, 40), w=3)
        p.rrect([xl + 120, top - 19, xr - 120, top + 19], 16, fill=(250, 222, 196))
        p.text((540, top - 62), "Copper wire (zoomed in)", "q", 34, INK, anchor="ma")
        p.line([(bx, by + 40), (bx, by + 62)], wire, 7)
    def bulb(p, lit):
        if lit > 0:
            for k in range(12, 0, -1):
                r = 52 + k * 9; p.dot(bx, by - 8, r, (255, 210, 60, int(lit * (8 + 6 * (12 - k)))))
        glass = tuple(int(a + (b - a) * lit) for a, b in zip((236, 240, 244), (255, 236, 150)))
        p.ell([bx - 52, by - 60, bx + 52, by + 44], fill=glass, outline=(120, 128, 138), w=4)
        p.line([(bx - 16, by + 30), (bx - 12, by - 10), (bx, by - 18), (bx + 12, by - 10), (bx + 16, by + 30)], (255, 140, 0) if lit > 0.3 else (120, 110, 100), 4)
        for i in range(3): p.rrect([bx - 24, by + 44 + i * 9, bx + 24, by + 52 + i * 9], 3, fill=(170, 176, 184))
    def dynamic(p, t):
        on = t >= 2.0; wire = (60, 64, 70)
        end = (575, bot) if on else (565, bot - 46)
        p.line([(500, bot), end], (55, 60, 68), 8)
        for x in (500, 575): p.ell([x - 10, bot - 10, x + 10, bot + 10], fill=(255, 255, 255), outline=wire, w=4)
        p.text((537, bot + 18), "Switch", "q", 32, INK, anchor="ma")
        lit = ease(ramp(t, 2.25, 2.4)); bulb(p, lit)
        if on:   # the field: a fast glow sweeping the loop, then the wire stays energized
            f = ramp(t, 2.0, 2.3)
            pts = [(xl, bot), (xl, top), (xr, top), (xr, by)]
            L = [math.dist(pts[i], pts[i + 1]) for i in range(3)]; u = f * sum(L)
            for i in range(3):
                if u <= 0: break
                seg = min(u, L[i]) / L[i]; a, b = pts[i], pts[i + 1]
                p.line([a, (a[0] + (b[0] - a[0]) * seg, a[1] + (b[1] - a[1]) * seg)], (255, 200, 40, 200), 10); u -= L[i]
        drift = max(0.0, t - 2.0) * 3.0
        for i in range(N):
            x = ex[i] + 3 * math.sin(VT[0] * 9 + ph[i]) + drift; y = ey[i] + 3 * math.cos(VT[0] * 11 + ph[i] * 1.3)
            if xl + 120 < x < xr - 120: p.dot(x, y, 7, (37, 99, 235)); p.text((x, y), "−", "sansb", 12, (255, 255, 255), anchor="mm")
        if t >= 3.8:
            k = 15; x = ex[k] + drift; p.ell([x - 14, ey[k] - 14, x + 14, ey[k] + 14], outline=(225, 29, 46), w=4)
        a = ease(ramp(t, 4.0, 4.4))
        if a > 0:
            for row, (lab, sp, col) in enumerate((("Electron", 1.0, (37, 99, 235)), ("Snail", 14.0, (150, 110, 60)))):
                y = 470 + row * 62; p.line([(220, y), (1000, y)], (200, 204, 210, int(255 * a)), 4)
                p.text((40, y), lab, "q", 36, INK + (int(255 * a),), anchor="lm")
                x = min(990, 230 + max(0.0, t - 4.2) * 28 * sp)
                if lab == "Snail":
                    p.dot(x, y - 14, 16, (190, 140, 80, int(255 * a))); p.ell([x - 30, y - 4, x + 22, y + 8], fill=(210, 170, 110, int(255 * a)))
                else: p.dot(x, y, 11, col + (int(255 * a),))
        msg = ("Flip the switch: the field races down the wire" if t < 4.0 else "Each electron drifts only ≈ 0.07 mm/s" if t < 7.0
               else "The push travels fast. Electrons barely move.")
        if VT[0] >= CD[0]: p.text((540, 600), msg, "serif", 46, GREEN if t >= 7.0 else INK, anchor="ma")
        if t >= 4.0 and VT[0] >= CD[0]: p.text((540, 662), "v = I / (n·A·q), for 1 A in a 1 mm² copper wire", "serifr", 32, GRAY, anchor="ma")
    return dict(key="tesla_drift", folder="tesla-drift", name="Tesla", company=dict(text="TESLA", font="wide", size=104, track=22, color=(227, 25, 55)), arrow=(227, 25, 55),
                q="How fast do electrons actually move through a wire when current flows?", static=static, dynamic=dynamic, answer_t=7.0,
                hook_say="Electrons in a wire are slower than a snail. So why are lights instant?", q_say="Real Tesla interview question.", a_pre=1.95,
                end_say="Did you get it? Comment below.",
                cues=[(2.0, "Flip the switch, and the field races down the wire at nearly light speed.", 0.08),
                      (4.0, "Each electron only drifts about point zero seven millimeters a second.", 0.08),
                      (7.0, "The push is fast. The electrons barely move.", 0.08)],
                meta=dict(field="electrical", topic="electron drift velocity", topic_kind="intuition", hook_type="twist"),
                source="Glassdoor, Tesla Electrical Engineer interview, Mar 26, 2026: \"how electrons drift while current flows\"",
                url="https://www.glassdoor.co.in/Interview/Tesla-Interview-E43129-RVW92788655.htm",
                caption=("Tesla electrical engineering interview question: how fast do electrons move in a wire? ⚡\n\n"
                         "Slower than a snail. In a 1 mm² copper wire carrying 1 A, electrons drift about 0.07 mm/s (v = I / nAq). "
                         "The light still turns on instantly because the electric field, the push, travels down the wire at close to light speed.\n\n"
                         "Did you get it? Comment your answer 👇 Save this for your next interview.\n\n#electricalengineering #physics #engineeringstudent #tesla"))

# ---------------- 6. Amazon: number of islands ----------------
def amazon_islands():
    G = ["1100011", "1001001", "0011000", "0000010", "1100110", "1000000"]
    R_, C_ = len(G), len(G[0]); cs = 78; gx0, gy0 = (W - C_ * cs) / 2, 40
    cols = [(239, 68, 68), (245, 158, 11), (16, 185, 129), (139, 92, 246), (236, 72, 153)]
    events = []; seen = set(); t = 2.0; count = 0; scan = []
    for r in range(R_):
        for c in range(C_):
            scan.append((t, r, c)); t += 0.06
            if G[r][c] == "1" and (r, c) not in seen:
                count += 1; q = [(r, c)]; seen.add((r, c))
                while q:
                    rr, cc = q.pop(0); events.append((t, rr, cc, count - 1)); t += 0.11
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        n2 = (rr + dr, cc + dc)
                        if 0 <= n2[0] < R_ and 0 <= n2[1] < C_ and G[n2[0]][n2[1]] == "1" and n2 not in seen: seen.add(n2); q.append(n2)
    t_end = t + 0.1; total = count
    def cell(r, c): x = gx0 + c * cs; y = gy0 + r * cs; return x, y
    def static(p):
        for r in range(R_):
            for c in range(C_):
                x, y = cell(r, c)
                if G[r][c] == "1":
                    p.rrect([x + 3, y + 3, x + cs - 3, y + cs - 3], 10, fill=(134, 180, 98), outline=(88, 130, 64), w=2)
                    p.rrect([x + 3, y + 3, x + cs - 3, y + 16], 8, fill=(160, 204, 120))
                else:
                    p.rrect([x + 3, y + 3, x + cs - 3, y + cs - 3], 10, fill=(147, 197, 253), outline=(96, 150, 220), w=2)
                p.text((x + cs / 2, y + cs / 2 + 2), G[r][c], "sansb", 30, (255, 255, 255, 220), anchor="mm")
        ly = gy0 + R_ * cs + 22
        p.rrect([300, ly, 330, ly + 30], 6, fill=(134, 180, 98)); p.text((342, ly + 15), "1 = land", "q", 32, INK, anchor="lm")
        p.rrect([600, ly, 630, ly + 30], 6, fill=(147, 197, 253)); p.text((642, ly + 15), "0 = water", "q", 32, INK, anchor="lm")
    def dynamic(p, t):
        found = 0
        for (te, r, c, k) in events:
            if t >= te:
                x, y = cell(r, c); a = ease(ramp(t, te, te + 0.15))
                p.rrect([x + 3, y + 3, x + cs - 3, y + cs - 3], 10, fill=cols[k % 5] + (int(230 * a),))
                p.text((x + cs / 2, y + cs / 2 + 2), str(k + 1), "sansb", 34, (255, 255, 255, int(255 * a)), anchor="mm")
                found = max(found, k + 1)
        if 2.0 <= t < t_end:
            cur = [s_ for s_ in scan if s_[0] <= t][-1]; x, y = cell(cur[1], cur[2])
            p.rrect([x, y, x + cs, y + cs], 10, outline=INK, w=5)
        if VT[0] >= CD[0]:
            if t < t_end:
                p.text((540, 580), "Scan each cell. Land? Count it, then flood it.", "serif", 42, INK, anchor="ma")
                p.text((540, 640), f"Islands: {found}", "sansb", 46, (37, 99, 235), anchor="ma")
            else:
                p.text((540, 575), f"Answer: {total} islands", "sansb", 52, GREEN, anchor="ma")
                p.text((540, 645), "Each cell visited once: O(rows × cols)", "serif", 38, INK, anchor="ma")
    return dict(key="amazon_islands", folder="amazon-islands", name="Amazon", company=dict(text="Amazon", font="disp", size=130, track=0, color=INK), arrow=INK,
                q="1 is land, 0 is water. How many islands are in this grid?", static=static, dynamic=dynamic, answer_t=t_end,
                hook_say="Real Amazon coding question.", q_say="Ones are land, zeros are water. How many islands do you see?", a_pre=1.95,
                end_say="Did you get five? Comment below.",
                cues=[(2.0, "Scan each cell. Hit land? Count it, and flood the island.", 0.08),
                      (t_end, "Five islands. O of rows times columns.", 0.08)],
                meta=dict(field="cs", topic="number of islands", topic_kind="coding", hook_type="company"),
                source="Glassdoor, Amazon Software Engineer Intern interview (Sep 2022, review Aug 15, 2023): \"I got the number of islands question\"",
                url="https://www.glassdoor.com/Interview/Amazon-Interview-E6036-RVW79141155.htm",
                caption=("Amazon coding interview question (LeetCode-style): how many islands are in this grid? 🏝️\n\n"
                         "Scan every cell. When you hit unvisited land, count one island and flood-fill it with DFS or BFS so it's never counted again. "
                         "Answer: 5. Every cell is visited once, so it's O(rows × cols) time.\n\n"
                         "Did you get 5? Drop your solution in the comments 👇 Save this for your next interview.\n\n#leetcode #codinginterview #softwareengineer #dsa"))

# ---------------- 7. Blue Origin: stiffness per weight ----------------
def blueorigin():
    mats = [("Aluminum", 69, 2.70, (205, 211, 218)), ("Titanium", 114, 4.43, (150, 160, 178)), ("Steel", 200, 7.85, (96, 104, 116))]
    xs = [220, 540, 860]; base = 380
    def static(p): pass
    def dynamic(p, t):
        ph2 = ease(ramp(t, 4.0, 5.0)); bars_a = 1 - ease(ramp(t, 6.4, 6.9)); pl_a = ease(ramp(t, 6.8, 7.2))
        if bars_a > 0:
            g = ease(ramp(t, 1.0, 1.6)) if t < 2.0 else 1.0
            for (nm, E, rho, col), x in zip(mats, xs):
                h1 = 270 * E / 200 * g; h2 = 270 * (E / rho) / 26.5 * g; h = h1 + (h2 - h1) * ph2
                c = col + (int(255 * bars_a),)
                p.poly([(x + 60, base - h), (x + 74, base - h - 12), (x + 74, base - 12), (x + 60, base)], fill=tuple(int(v * 0.8) for v in col) + (int(255 * bars_a),))
                p.poly([(x - 60, base - h), (x - 46, base - h - 12), (x + 74, base - h - 12), (x + 60, base - h)], fill=tuple(min(255, int(v * 1.12)) for v in col) + (int(255 * bars_a),))
                p.rect([x - 60, base - h, x + 60, base], fill=c, outline=(70, 76, 86, int(255 * bars_a)), w=2)
                val = f"{E} GPa" if ph2 < 0.5 else f"{E / rho:.1f}"
                p.text((x, base - h - 22), val, "q", 36, INK + (int(255 * bars_a),), anchor="mb")
                p.text((x, base + 14), nm, "q", 40, INK + (int(255 * bars_a),), anchor="ma")
                p.text((x, base + 62), f"density {rho:g}", "serifr", 30, GRAY + (int(255 * bars_a),), anchor="ma")
            lab = "Stiffness (E)" if ph2 < 0.5 else "Stiffness ÷ density"
            p.text((540, 20), lab, "sansb", 34, (37, 99, 235, int(255 * bars_a)), anchor="ma")
        if pl_a > 0:
            p.text((540, 20), "Same weight plate, same load", "sansb", 34, (37, 99, 235, int(255 * pl_a)), anchor="ma")
            bend = ease(ramp(t, 7.4, 8.6))
            for i, ((nm, E, rho, col), y0) in enumerate(zip(mats, (130, 270, 410))):
                tpx = 62 * 2.70 / rho; dmax = 14 * (rho ** 3 / E) / (2.70 ** 3 / 69) * bend; dmax = min(dmax, 110)
                x0, x1 = 270, 830; n = 40
                top = [(x0 + (x1 - x0) * k / n, y0 + dmax * math.sin(math.pi * k / n)) for k in range(n + 1)]
                botl = [(x, y + tpx) for x, y in top][::-1]
                p.poly(top + botl, fill=col + (int(255 * pl_a),), outline=(60, 66, 76, int(255 * pl_a)), w=2)
                for xx in (x0 + 10, x1 - 10): p.poly([(xx, y0 + tpx), (xx - 16, y0 + tpx + 26), (xx + 16, y0 + tpx + 26)], fill=(60, 66, 76, int(255 * pl_a)))
                p.arrow((550, y0 - 58 + dmax * 0), (550, y0 - 6 + dmax), (225, 29, 46, int(255 * pl_a)), 7, 22)
                p.text((240, y0 + tpx / 2), nm, "q", 34, INK + (int(255 * pl_a),), anchor="rm")
                if bend > 0.5: p.text((860, y0 + tpx / 2 + dmax * 0.4), f"bends {'1×' if i == 0 else f'{(rho**3/E)/(2.70**3/69):.0f}×'}", "sansb", 30, (GREEN if i == 0 else INK) + (int(255 * pl_a),), anchor="lm")
        msg = ("Steel is about 3× stiffer than aluminum" if t < 4.0 else "Per kilogram, it's almost a tie" if t < 6.9
               else "Same weight: aluminum is thicker, bends ~8× less")
        if VT[0] >= CD[0]: p.text((540, 600), msg, "serif", 46, GREEN if t >= 6.9 else INK, anchor="ma")
    return dict(key="blueorigin", folder="blueorigin-stiffness", name="Blue Origin", company=dict(text="BLUE ORIGIN", font="wide", size=72, track=10, color=(18, 40, 90)), arrow=INK,
                q="Aluminum, titanium or steel: which gives the stiffest part for the same weight?", static=static, dynamic=dynamic, answer_t=6.9,
                hook_say="Steel's three times stiffer than aluminum. So why do rockets use aluminum?", q_say="Real Blue Origin interview question.", a_pre=1.95,
                end_say="Did you get it? Comment below.",
                cues=[(4.0, "Divide by density, and they're basically tied.", 0.08),
                      (7.0, "Same weight, aluminum's thicker, so it bends about eight times less.", 0.08)],
                meta=dict(field="aerospace", topic="stiffness per weight of metals", topic_kind="intuition", hook_type="twist"),
                source="Glassdoor, Blue Origin Structural Design Engineer interview, Jul 19, 2022: \"Do you know the stiffness values of aluminum, steel, and titanium? What about densities?\"",
                url="https://www.glassdoor.ie/Interview/Blue-Origin-Structural-Design-Engineer-Interview-Questions-EI_IE782684.0,11_KO12,38.htm",
                caption=("Blue Origin aerospace engineering interview question: aluminum, titanium or steel, which is stiffest for the same weight? 🚀\n\n"
                         "Steel's modulus (about 200 GPa) is roughly 3× aluminum's (69 GPa), but divide by density and all three land near 25. "
                         "For the same weight, an aluminum plate is much thicker, and bending stiffness grows with thickness cubed, so it bends about 8× less than steel.\n\n"
                         "Did you get it? Comment your answer 👇 Save this for your next interview.\n\n#aerospaceengineering #materialsscience #engineeringstudent #blueorigin"))

SPECS = dict(spacex=spacex, boeing=boeing, tesla=tesla, amazon=amazon, tesla_drift=tesla_drift, amazon_islands=amazon_islands, blueorigin=blueorigin)
if __name__ == "__main__":
    which, out = sys.argv[1], sys.argv[2]
    for k in (SPECS if which == "all" else which.split(",")):
        sp = SPECS[k](); print(k, render(sp, os.path.join(out, sp.get("folder", k))), flush=True)
