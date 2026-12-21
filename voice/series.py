"""Turn a queued Reel into a two-part series once its voice is final.
Part 1 asks and ends with "Comment your letter. The answer's in the next Reel." (no reveal).
Part 2 opens with "Here's the answer to yesterday's question." and shows the reveal.
A folder is split when it has series.json, its voice is done (or it has no voice pack), and both fixed lines exist in voice/out.
The two parts become <folder>-p1 and <folder>-p2 (posted in that order) and the original folder is removed."""
import glob, hashlib, json, os
POSTED = set(os.environ.get("POSTED", "").split(",")), shutil, subprocess, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
SR = 24000; W, H = 1080, 1920
L1 = "Comment your letter. The answer's in the next Reel. Follow and like for daily interview questions."; L2 = "Here's the answer to yesterday's question."
def clip(t): return f"voice/out/{hashlib.sha1(t.strip().encode()).hexdigest()[:16]}.wav"
def trim(s):
    idx = np.where(np.abs(s) > 0.01)[0]; return s[max(idx[0] - 120, 0): idx[-1] + 1200] if len(idx) else s
FONT = next(os.path.join(r, f) for r, _, fs in os.walk("/usr/share/fonts") for f in fs if f in ("DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"))
def card(lines, accent, path, y=760, shade=150):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im); size = 112
    while max(d.textlength(l, font=ImageFont.truetype(FONT, size)) for l in lines) > W - 120: size -= 4
    f = ImageFont.truetype(FONT, size); lh = int(size * 1.2); y0 = y - lh * len(lines) // 2
    d.rectangle([0, y0 - 60, W, y0 + lh * len(lines) + 40], fill=(0, 0, 0, shade))
    for k, l in enumerate(lines):
        col = (255, 140, 40) if k == accent else (255, 255, 255); x = (W - d.textlength(l, font=f)) / 2
        d.text((x, y0 + k * lh), l, font=f, fill=col, stroke_width=5, stroke_fill=(0, 0, 0))
    im.save(path)
def run(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
def voiced(bed, t0, n_s, line, at=0.25, gain=0.6):
    n = int(n_s * SR); b = bed[int(t0 * SR): int(t0 * SR) + n]; b = np.pad(b, (0, n - len(b))) * gain
    s, _ = sf.read(clip(line), dtype="float32"); s = trim(s); s = s / max(1e-6, np.abs(s).max()) * 0.85
    i = int(at * SR); j = min(n, i + len(s)); b[i:j] += s[:j - i]; return b / max(1.0, np.abs(b).max() / 0.95), len(s) / SR
made = 0
for sj in sorted(glob.glob("interview/queue/*/series.json")):
    F = os.path.dirname(sj); S = json.load(open(sj))
    if os.path.basename(F) in POSTED: continue
    if os.path.exists(f"{F}/voice_cues.json") and not os.path.exists(f"{F}/voice.done"): print("waiting on voice:", F); continue
    if not (os.path.exists(clip(L1)) and os.path.exists(clip(L2))): print("waiting on series lines"); break
    bed = sf.read(f"{F}/bed.wav", dtype="float32")[0] if os.path.exists(f"{F}/bed.wav") else np.zeros(SR * 60, np.float32)
    v = f"{F}/video.mp4"; cd1, rv, dur = S["cd1"], S["reveal"], S["dur"]
    with tempfile.TemporaryDirectory() as td:
        # part 1: question up to the end of the countdown, then a held frame asking for comments
        _, ln = voiced(bed, 1.0, 4.2, L1); hold = max(3.4, ln + 0.7); b_aud, _ = voiced(bed, 1.0, hold, L1)
        sf.write(f"{td}/b.wav", b_aud, SR); card(["Comment your letter", "Answer in the next Reel", "Follow + like for daily questions"], 0, f"{td}/c1.png")
        run("-ss", f"{cd1 - 0.05:.3f}", "-i", v, "-frames:v", "1", f"{td}/f.png")
        if S.get("hook"):
            card(S["hook"], 1, f"{td}/h.png", y=700, shade=120)
            run("-t", f"{cd1 + 0.2:.3f}", "-i", v, "-loop", "1", "-t", "2", "-i", f"{td}/h.png", "-filter_complex",
                "[1:v]format=rgba,fade=t=out:st=1.35:d=0.3:alpha=1[h];[0:v][h]overlay=0:0:enable='lt(t,1.7)'[v]", "-map", "[v]", "-map", "0:a", *ENC, f"{td}/A.mp4")
        else: run("-t", f"{cd1 + 0.2:.3f}", "-i", v, *ENC, f"{td}/A.mp4")
        run("-loop", "1", "-t", f"{hold:.3f}", "-i", f"{td}/f.png", "-loop", "1", "-t", f"{hold:.3f}", "-i", f"{td}/c1.png", "-i", f"{td}/b.wav",
            "-filter_complex", "[0:v]scale=1080:1920,format=yuv420p[bg];[1:v]format=rgba,fade=t=in:st=0:d=0.25:alpha=1[t];[bg][t]overlay=0:0[v]",
            "-map", "[v]", "-map", "2:a", "-shortest", *ENC, f"{td}/B.mp4")
        # part 2: opening shot with "The answer", then the grid and the reveal
        _, ln2 = voiced(bed, 0.0, 4.0, L2); intro = max(3.0, ln2 + 0.6); c_aud, _ = voiced(bed, 0.0, intro, L2)
        sf.write(f"{td}/c.wav", c_aud, SR); card(["THE ANSWER", S.get("p2_hook", "to yesterday's question")], 0, f"{td}/c2.png", y=1150, shade=215)
        run("-t", f"{intro:.3f}", "-i", v, "-loop", "1", "-t", f"{intro:.3f}", "-i", f"{td}/c2.png", "-i", f"{td}/c.wav",
            "-filter_complex", "[1:v]format=rgba[t];[0:v][t]overlay=0:0[v]", "-map", "[v]", "-map", "2:a", "-shortest", *ENC, f"{td}/C.mp4")
        run("-ss", f"{rv - 1.0:.3f}", "-i", v, *ENC, f"{td}/D.mp4")
        for name, parts in (("p1", "AB"), ("p2", "CD")):
            out = f"{F}-{name}"; os.makedirs(out, exist_ok=True)
            run(*sum([["-i", f"{td}/{p}.mp4"] for p in parts], []), "-filter_complex",
                "".join(f"[{k}:v][{k}:a]" for k in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=1[v][a0];[a0]loudnorm=I=-14:TP=-1.5:LRA=11[a]",
                "-map", "[v]", "-map", "[a]", *ENC, "-movflags", "+faststart", f"{out}/video.mp4")
            run("-ss", "0.3", "-i", f"{out}/video.mp4", "-frames:v", "1", "-q:v", "2", f"{out}/cover.jpg")
            open(f"{out}/caption.txt", "w").write(S[f"{name}_caption"])
            for extra in ("source.txt",):
                if os.path.exists(f"{F}/{extra}"): shutil.copy(f"{F}/{extra}", out)
            m = json.load(open(f"{F}/meta.json")) if os.path.exists(f"{F}/meta.json") else {}
            m.update(series_part=name, series_of=os.path.basename(F)); json.dump(m, open(f"{out}/meta.json", "w"))
    shutil.rmtree(F); print("split", F); made += 1
print("series made", made)
