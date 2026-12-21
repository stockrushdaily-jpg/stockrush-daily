#!/usr/bin/env python3
"""Render a carousel (1080x1350 JPEG slides) from spec.json: cover, question/answer pairs, end slide.
Usage: make_carousel.py FOLDER   (writes FOLDER/slides/NN.jpg and FOLDER/caption.txt)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont
W, H = 1080, 1350
BG, INK, MUTED, ACC, ACC2 = (11, 11, 13), (245, 245, 244), (150, 150, 158), (228, 87, 46), (124, 140, 255)
FD = "/usr/share/fonts/opentype/inter/"
def F(name, size):
    for p in (FD + name, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def mono(size): return ImageFont.truetype(MONO, size) if os.path.exists(MONO) else F("Inter-SemiBold.otf", size)
def wrap(d, text, f, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur: cur = t
        else: out.append(cur); cur = w
    return out + ([cur] if cur else [])
def base(glow=(70, 26, 12)):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    for x in range(0, W, 54): d.line([(x, 0), (x, H)], fill=(19, 19, 23))
    for y in range(0, H, 54): d.line([(0, y), (W, y)], fill=(19, 19, 23))
    g = Image.new("RGB", (W, H), (0, 0, 0)); ImageDraw.Draw(g).ellipse([W * .05, H * .15, W * .95, H * .7], fill=glow)
    return Image.blend(im, g.filter(ImageFilter.GaussianBlur(170)), .35)
def chrome(d, n, total, kicker):
    d.text((70, 70), kicker, font=mono(32), fill=ACC)
    t = f"{n}/{total}"; d.text((W - 70 - d.textlength(t, font=mono(30)), 72), t, font=mono(30), fill=MUTED)
    d.text((70, H - 100), "@shearpoint.ai", font=mono(30), fill=MUTED)
def block(d, y, lines, f, fill, lh, accent=None):
    for ln in lines:
        x = 70
        if accent and accent in ln:
            pre, post = ln.split(accent, 1)
            d.text((x, y), pre, font=f, fill=fill); x += d.textlength(pre, font=f)
            d.text((x, y), accent, font=f, fill=ACC); x += d.textlength(accent, font=f)
            d.text((x, y), post, font=f, fill=fill)
        else: d.text((x, y), ln, font=f, fill=fill)
        y += lh
    return y
def main():
    folder = sys.argv[1]; s = json.load(open(os.path.join(folder, "spec.json")))
    out = os.path.join(folder, "slides"); os.makedirs(out, exist_ok=True)
    for f in os.listdir(out): os.remove(os.path.join(out, f))
    total = 2 + 2 * len(s["cards"]); n = 1; slides = []
    # cover
    im = base(); d = ImageDraw.Draw(im); chrome(d, n, total, s["cover"]["kicker"])
    y = block(d, 360, s["cover"]["lines"], F("InterDisplay-Black.otf", 112), INK, 130, s["cover"].get("accent"))
    d.text((70, y + 40), s["cover"]["sub"], font=F("Inter-SemiBold.otf", 46), fill=MUTED)
    d.text((70, H - 230), "SWIPE  →", font=mono(44), fill=ACC)
    slides.append(im)
    for i, c in enumerate(s["cards"], 1):
        n += 1; im = base((30, 30, 70)); d = ImageDraw.Draw(im); chrome(d, n, total, f"Q{i} · {c['field']}")
        y = block(d, 300, wrap(d, c["q"], F("InterDisplay-ExtraBold.otf", 84), 940), F("InterDisplay-ExtraBold.otf", 84), INK, 100)
        d.text((70, y + 60), "Lock in your answer.", font=F("Inter-SemiBold.otf", 46), fill=MUTED)
        d.text((70, H - 230), "SWIPE FOR THE ANSWER  →", font=mono(40), fill=ACC2)
        slides.append(im)
        n += 1; im = base(); d = ImageDraw.Draw(im); chrome(d, n, total, f"A{i} · {c['field']}")
        y = block(d, 230, wrap(d, c["a"], F("InterDisplay-Black.otf", 92), 940), F("InterDisplay-Black.otf", 92), ACC, 108)
        fy = y + 40; ft = mono(44); fw = d.textlength(c["formula"], font=ft)
        d.rounded_rectangle([70, fy, 70 + fw + 60, fy + 90], 18, outline=ACC2, width=3, fill=(18, 18, 24))
        d.text((100, fy + 20), c["formula"], font=ft, fill=INK)
        block(d, fy + 150, wrap(d, c["why"], F("Inter-SemiBold.otf", 44), 940), F("Inter-SemiBold.otf", 44), (220, 220, 226), 62)
        slides.append(im)
    n += 1; im = base(); d = ImageDraw.Draw(im); chrome(d, n, total, "YOUR SCORE")
    y = block(d, 420, s["end"]["lines"], F("InterDisplay-Black.otf", 118), INK, 138)
    d.text((70, y + 40), s["end"]["sub"], font=F("Inter-SemiBold.otf", 52), fill=ACC)
    block(d, y + 160, wrap(d, s["end"]["follow"], F("Inter-SemiBold.otf", 44), 940), F("Inter-SemiBold.otf", 44), MUTED, 60)
    slides.append(im)
    for k, im in enumerate(slides, 1): im.save(os.path.join(out, f"{k:02d}.jpg"), quality=90)
    open(os.path.join(folder, "caption.txt"), "w").write(s["caption"])
    print(f"{len(slides)} slides -> {out}")
if __name__ == "__main__": main()
