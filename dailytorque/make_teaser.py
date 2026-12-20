#!/usr/bin/env python3
"""Daily Torque teaser Reel: shows today's first prompt (the other 4 stay locked) and sends people to /play.

  make_teaser.py PROMPTS_JSON OUT_DIR
PROMPTS_JSON comes from prompts.js ({"n", "date", "prompts"}). Writes OUT_DIR/video.mp4, cover.jpg, caption.txt, meta.json.
Voice: Kokoro af_heart when KOKORO_DIR holds the model (pipeline/setup.sh downloads it); otherwise music only.
"""
import datetime as dt, json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS, SR = 1080, 1920, 30, 24000
BG, INK, MUTED, ACC = (11, 11, 13), (245, 245, 244), (150, 150, 158), (228, 87, 46)
TIERS = [("Topsoil", (231, 229, 228)), ("Clay", (184, 179, 174)), ("Bedrock", (107, 102, 97)),
         ("Crystal", (70, 64, 58)), ("Core", ACC)]
FD = "/usr/share/fonts/opentype/inter/"


def font(name, size):
    for p in (FD + name, "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_HOOK = font("InterDisplay-Black.otf", 104)
F_BIG = font("InterDisplay-ExtraBold.otf", 92)
F_MED = font("Inter-SemiBold.otf", 46)
F_SMALL = font("Inter-SemiBold.otf", 36)
F_MONO = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 38) \
    if os.path.exists("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf") else F_SMALL


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def wrap(d, text, f, width):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= width or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])


def background():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(20, 20, 24))
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(20, 20, 24))
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse([W * 0.1, H * 0.25, W * 0.9, H * 0.6], fill=(70, 26, 12))
    return Image.blend(im, glow.filter(ImageFilter.GaussianBlur(160)), 0.35)


def centered(d, y, text, f, fill):
    d.text(((W - d.textlength(text, font=f)) / 2, y), text, font=f, fill=fill)


def hook(d, t, a):
    """'Can you dig to the Core?' with Core in the accent color."""
    y0 = 700 - 40 * (1 - ease(a))
    for i, (line, accent) in enumerate([("Can you dig", None), ("to the Core?", "Core")]):
        x = (W - d.textlength(line, font=F_HOOK)) / 2; y = y0 + i * 124
        if accent:
            pre = line[: line.index(accent)]
            d.text((x, y), pre, font=F_HOOK, fill=INK)
            x2 = x + d.textlength(pre, font=F_HOOK)
            d.text((x2, y), accent, font=F_HOOK, fill=ACC)
            d.text((x2 + d.textlength(accent, font=F_HOOK), y), "?", font=F_HOOK, fill=INK)
        else:
            d.text((x, y), line, font=F_HOOK, fill=INK)
    centered(d, y0 + 300, "5 engineering prompts · 20 seconds each", F_MED, MUTED)


def prompt_scene(d, p1, t, dur):
    centered(d, 520, "PROMPT 1 OF 5", F_MONO, ACC)
    lines = wrap(d, p1, F_BIG, 880)
    box_h = 90 + 108 * len(lines)
    d.rounded_rectangle([70, 600, W - 70, 600 + box_h], 28, outline=ACC, width=4, fill=(18, 18, 21))
    for i, ln in enumerate(lines):
        centered(d, 640 + i * 108, ln, F_BIG, INK)
    # 20-second timer bar, sped up
    by = 600 + box_h + 40; frac = max(0.0, 1 - t / max(dur, 0.1))
    d.rounded_rectangle([70, by, W - 70, by + 18], 9, fill=(40, 40, 46))
    d.rounded_rectangle([70, by, 70 + (W - 140) * frac, by + 18], 9, fill=ACC)
    centered(d, by + 36, f"{max(0, math.ceil(20 * frac))} s", F_SMALL, MUTED)
    for k in range(4):  # locked prompts 2-5
        y = by + 130 + k * 110; a = ease((t - 0.3 - k * 0.15) * 3)
        if a <= 0:
            continue
        d.rounded_rectangle([140, y, W - 140, y + 86], 20, fill=(24, 24, 28), outline=(48, 48, 54), width=2)
        d.text((180, y + 22), f"Prompt {k + 2}", font=F_SMALL, fill=MUTED)
        d.text((W - 300, y + 22), "locked", font=F_SMALL, fill=(90, 90, 98))


def tier_scene(d, t):
    centered(d, 420, "Rarer answer,", F_BIG, INK)
    centered(d, 525, "deeper dig", F_BIG, ACC)
    for i, (name, col) in enumerate(TIERS):
        a = ease((t - i * 0.25) * 2.5)
        y = 680 + i * 150; w = int((W - 200) * a)
        if w <= 0:
            continue
        d.rounded_rectangle([100, y, 100 + w, y + 120], 22, fill=col)
        txt = (0, 0, 0) if i < 2 else (255, 255, 255)
        if a > 0.6:
            d.text((140, y + 34), name, font=F_MED, fill=txt)


def end_scene(d, t, n, date):
    a = ease(t * 2)
    centered(d, 700 - 30 * (1 - a), "Play free", F_HOOK, INK)
    centered(d, 840 - 30 * (1 - a), "link in bio", F_HOOK, ACC)
    centered(d, 1010, f"Daily Torque #{n} · {date}", F_MED, MUTED)
    centered(d, 1080, "Comment your rarest answer", F_MED, INK)


def synth_lines(lines):
    kd = os.environ.get("KOKORO_DIR", "")
    try:
        from kokoro_onnx import Kokoro
        k = Kokoro(os.path.join(kd, "kokoro-v1.0.onnx"), os.path.join(kd, "voices-v1.0.bin"))
    except Exception as e:  # no voice model: music only
        print("voice off:", e, file=sys.stderr)
        return [None] * len(lines)
    out = []
    for text in lines:
        s, sr = k.create(text, voice="af_heart", speed=1.05, lang="en-us")
        s = s.astype(np.float32); idx = np.where(np.abs(s) > 0.01)[0]
        out.append(s[max(idx[0] - 120, 0): idx[-1] + 1200] if len(idx) else s)
    return out


def pad(dur):
    n = int(dur * SR); x = np.arange(n) / SR; a = np.zeros(n, np.float32)
    for f in (110, 164.8, 220, 329.6):
        a += np.sin(2 * np.pi * f * x) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * x + f))
    beat = 60 / 100
    for b in range(int(dur / beat)):
        i = int(b * beat * SR); L = min(int(0.25 * SR), n - i); xx = np.arange(L) / SR
        a[i:i + L] += 3 * np.sin(2 * np.pi * (45 + 90 * np.exp(-xx * 30)) * xx) * np.exp(-xx * 12)
    return a / max(1e-6, np.abs(a).max())


def main():
    info = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
    n, p1 = info["n"], info["prompts"][0]
    date = dt.date.fromisoformat(info["date"]).strftime("%b %-d")
    lines = [f"Today's Daily Torque is live.",
             f"First prompt. {p1}. You've got twenty seconds.",
             "The rarer your answer, the deeper you dig.",
             "Can you hit the core? Play free. Link in bio."]
    voice = synth_lines(lines)
    mins = [2.6, 5.2, 3.4, 3.4]
    durs = [max(m, (len(v) / SR + 0.45) if v is not None else 0) for m, v in zip(mins, voice)]
    starts = np.cumsum([0] + durs[:-1]); total = float(sum(durs)) + 0.6
    bg = background()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                           "-preset", "medium", os.path.join(out, "silent.mp4")], stdin=subprocess.PIPE)
    cover = None
    for fi in range(int(total * FPS)):
        t = fi / FPS; im = bg.copy(); d = ImageDraw.Draw(im)
        d.text((70, 150), f"DAILY TORQUE  #{n}", font=F_MONO, fill=ACC)
        d.text((W - 70 - d.textlength("@shearpoint.ai", font=F_MONO), 150), "@shearpoint.ai", font=F_MONO, fill=MUTED)
        s = int(np.searchsorted(starts, t, side="right") - 1); lt = t - starts[s]
        if s == 0:
            hook(d, lt, lt * 3)
        elif s == 1:
            prompt_scene(d, p1, lt, durs[1])
        elif s == 2:
            tier_scene(d, lt)
        else:
            end_scene(d, lt, n, date)
        if fi == int(1.2 * FPS):
            cover = im.copy()
        ff.stdin.write(im.tobytes())
    ff.stdin.close(); ff.wait()
    # audio: voice over a soft pad
    nS = int(total * SR); mix = np.zeros(nS, np.float32); act = np.zeros(nS, np.float32)
    for st, v in zip(starts, voice):
        if v is None:
            continue
        i = int((st + 0.15) * SR); j = min(nS, i + len(v)); mix[i:j] += v[: j - i]; act[i:j] = 1
    if np.abs(mix).max() > 0:
        mix = mix / np.abs(mix).max() * 0.9
    bed = pad(total) * (0.16 - 0.1 * act)
    audio = np.clip(mix + bed, -1, 1)
    fade = int(0.5 * SR); audio[-fade:] *= np.linspace(1, 0, fade)
    import wave
    with wave.open(os.path.join(out, "audio.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(out, "silent.mp4"), "-i", os.path.join(out, "audio.wav"),
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2", "-af", "loudnorm=I=-14:TP=-1.5",
                    "-shortest", "-movflags", "+faststart", os.path.join(out, "video.mp4")], check=True)
    os.remove(os.path.join(out, "silent.mp4")); os.remove(os.path.join(out, "audio.wav"))
    cover.save(os.path.join(out, "cover.jpg"), quality=90)
    caption = (f"Daily Torque #{n} is live: 5 engineering prompts, 20 seconds each 🔧\n\n"
               f"Prompt 1: {p1}. The rarer your answer, the deeper you dig, from Topsoil down to the Core.\n\n"
               f"Comment your rarest answer for prompt 1 👇 Then play all 5 free (link in bio). "
               f"Send this to a friend and compare depths.\n\n"
               "#engineering #engineeringstudent #dailypuzzle #braingames #stem")
    open(os.path.join(out, "caption.txt"), "w").write(caption)
    json.dump({"kind": "dailytorque", "hook_style": "question", "n": n, "date": info["date"], "voice": voice[0] is not None},
              open(os.path.join(out, "meta.json"), "w"))
    print(os.path.join(out, "video.mp4"))


if __name__ == "__main__":
    main()
