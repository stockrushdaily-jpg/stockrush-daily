#!/usr/bin/env python3
r"""Stock Rush Reel cover (1080x1920), clean v3 style.
Clean style (v3): small tag, one small emoji, 1-2 line headline (white + one accent line), optional subtitle, brand footer.
Everything important sits inside the 3:4 grid crop (y 240-1680).

  python3 make_cover.py out.png --kind LEARN --lines "\$10 STOCK" "> \$500 STOCK?" --gold 1 --emoji 🤯 [--num 3] [--sub "..."]
--sticker is accepted but no longer drawn.
kind: LEARN (gold), RECAP (green), BREAKING (red). --gold may repeat. Needs fonts-inter, fonts-noto-color-emoji.
"""
import argparse, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FD = os.environ.get("INTER_DIR", "/usr/share/fonts/opentype/inter/")
EMOJI = os.environ.get("EMOJI_FONT", "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")
def F(n, s): return ImageFont.truetype(FD + n, int(s))
BLK, BLKI, SEMI = "InterDisplay-Black.otf", "InterDisplay-BlackItalic.otf", "Inter-SemiBold.otf"
GOLD, GREEN, RED, WHITE = (255, 200, 61), (34, 214, 122), (255, 77, 94), (255, 255, 255)
NAVY0, NAVY1 = (8, 11, 26), (22, 26, 58)
KIND = {"LEARN": (GOLD, (40, 25, 0), "LEARN"), "RECAP": (GREEN, (5, 20, 12), "DAILY RECAP"), "BREAKING": (RED, WHITE, "BREAKING")}
S = 2; W, H = 1080 * S, 1920 * S

def background(accent):
    """Clean navy gradient with one soft accent glow behind the headline."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.zeros((H, W, 3), np.float32); t = yy / H * 0.8 + 0.2 * xx / W
    for c in range(3): g[..., c] = NAVY0[c] + (NAVY1[c] - NAVY0[c]) * t
    dist = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.47) / W) ** 2)
    k = np.clip(1 - dist / 0.75, 0, 1) ** 2 * 0.16
    for c in range(3): g[..., c] = g[..., c] * (1 - k) + accent[c] * k
    return Image.fromarray(np.clip(g, 0, 255).astype(np.uint8)).convert("RGBA")

def emoji_img(e, px):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new("RGBA", (160, 160))
    ImageDraw.Draw(im).text((10, 10), e, font=f, embedded_color=True)
    bb = im.getbbox() or (0, 0, 160, 160); im = im.crop(bb)
    return im.resize((int(px), int(px * im.height / im.width)), Image.LANCZOS)

def glow(base, draw_fn, blur):
    lay = Image.new("RGBA", base.size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    base.alpha_composite(lay.filter(ImageFilter.GaussianBlur(blur)))

def logo_mark(px):
    """Green circle, navy candles, white rising arrow (same as the profile picture)."""
    n = px * 4; im = Image.new("RGBA", (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse((0, 0, n - 1, n - 1), fill=(30, 200, 115))
    base = n * 0.78; cw = n * 0.11; gap = n * 0.045
    for i, h in enumerate([0.14, 0.24, 0.20, 0.36]):
        x = n * 0.20 + i * (cw + gap); d.rounded_rectangle((x, base - h * n, x + cw, base), radius=n * 0.012, fill=NAVY0)
    pts = [(n * 0.15, n * 0.66), (n * 0.37, n * 0.48), (n * 0.52, n * 0.56), (n * 0.77, n * 0.29)]
    d.line(pts, fill=NAVY0, width=int(n * 0.11), joint="curve"); d.line(pts, fill=WHITE, width=int(n * 0.07), joint="curve")
    a = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0]); s = n * 0.14; p = pts[-1]
    d.polygon([(p[0] + math.cos(a) * s * .55, p[1] + math.sin(a) * s * .55), (p[0] + math.cos(a + 2.4) * s, p[1] + math.sin(a + 2.4) * s),
               (p[0] + math.cos(a - 2.4) * s, p[1] + math.sin(a - 2.4) * s)], fill=WHITE)
    return im.resize((px, px), Image.LANCZOS)

def make_cover(kind, lines, gold=(1,), sticker=None, emoji=None, num=None, sub=None):
    """Clean style: small tag, one small emoji, a 1-2 line headline (white + one accent line), optional
    one-line subtitle, brand footer. Same placement on every cover; all inside the 3:4 grid crop."""
    lines = list(lines)[:2]; col, fg, label = KIND[kind]
    im = background(col); d = ImageDraw.Draw(im)
    # headline block centred at the same height on every cover
    size = W * 0.20
    for ln in lines:
        w = d.textlength(ln, font=F(BLK, size))
        if w > W * 0.86: size *= W * 0.86 / w
    fz = F(BLK, size); gap = W * 0.03
    hs = [fz.getbbox(ln)[3] - fz.getbbox(ln)[1] for ln in lines]
    block = sum(hs) + gap * (len(lines) - 1); y = H * 0.47 - block / 2
    # tag pill + emoji sit a fixed distance above the headline
    t = label + (f"  ·  #{num}" if num else ""); f = F(BLK, W * 0.042)
    tw = d.textlength(t, font=f); bb = f.getbbox(t); ph = bb[3] - bb[1] + W * 0.045
    py = y - W * 0.11 - ph
    if emoji:
        e = emoji_img(emoji, W * 0.13); im.alpha_composite(e, (int(W / 2 - e.width / 2), int(py - W * 0.04 - e.height)))
        d = ImageDraw.Draw(im)
    d.rounded_rectangle((W / 2 - tw / 2 - W * 0.04, py, W / 2 + tw / 2 + W * 0.04, py + ph), radius=ph / 2, fill=col)
    d.text((W / 2 - tw / 2, py + ph / 2 - (bb[1] + bb[3]) / 2), t, font=f, fill=fg)
    accent = GOLD if kind == "LEARN" else col
    for i, ln in enumerate(lines):
        bb = fz.getbbox(ln); w = d.textlength(ln, font=fz)
        d.text((W / 2 - w / 2, y - bb[1]), ln, font=fz, fill=accent if i in gold else WHITE)
        y += hs[i] + gap
    if sub:
        fs = F(SEMI, W * 0.042); w = d.textlength(sub, font=fs); d.text((W / 2 - w / 2, y + W * 0.04), sub, font=fs, fill=(175, 182, 205))
    # brand footer
    lg = logo_mark(int(W * 0.08)); fb = F(BLKI, W * 0.04); bt = "STOCK RUSH"; bw = d.textlength(bt, font=fb)
    x0 = W / 2 - (lg.width + W * 0.02 + bw) / 2; yb = H * 0.80
    im.alpha_composite(lg, (int(x0), int(yb))); d = ImageDraw.Draw(im); bb = fb.getbbox(bt)
    d.text((x0 + lg.width + W * 0.02, yb + lg.height / 2 - (bb[1] + bb[3]) / 2), bt, font=fb, fill=(235, 238, 245))
    return im.convert("RGB").resize((1080, 1920), Image.LANCZOS)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--kind", default="LEARN", choices=KIND)
    ap.add_argument("--lines", nargs="+", required=True); ap.add_argument("--gold", type=int, action="append")
    ap.add_argument("--sticker"); ap.add_argument("--emoji"); ap.add_argument("--num"); ap.add_argument("--sub")
    a = ap.parse_args()
    make_cover(a.kind, a.lines, tuple(a.gold or [len(a.lines) - 1]), a.sticker, a.emoji, a.num, a.sub).save(a.out)
