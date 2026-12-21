"""Swap a queued Reel's voice for the Gemini Aoede clips, keeping every timing.
A folder is ready when it has voice_cues.json + bed.wav and every line's clip exists in voice/out.
Each clip is stretched to the old line's length, run through the same voice polish, laid over the
music/effects bed, loudness-normalised and muxed back into video.mp4 (video stream untouched)."""
import glob, hashlib, json, os
POSTED = set(os.environ.get("POSTED", "").split(",")), subprocess, sys, tempfile
import numpy as np, soundfile as sf
SR = 24000
def clip(t): return f"voice/out/{hashlib.sha1(t.strip().encode()).hexdigest()[:16]}.wav"
def trim(s):
    idx = np.where(np.abs(s) > 0.01)[0]; return s[max(idx[0] - 120, 0): idx[-1] + 1200] if len(idx) else s
def squeeze(s, keep=0.18):
    """Shorten pauses inside a line to at most `keep` seconds."""
    hop = 240; q = [np.abs(s[i:i + hop]).max() < 0.015 for i in range(0, len(s), hop)]; outp = []; run = 0
    for k, quiet in enumerate(q):
        run = run + 1 if quiet else 0
        if not quiet or run * hop <= keep * SR: outp.append(s[k * hop:(k + 1) * hop])
    return np.concatenate(outp) if outp else s
def fit(s, n, td):
    r = len(s) / n; chain = []
    while r > 2.0: chain.append("atempo=2.0"); r /= 2.0
    while r < 0.5: chain.append("atempo=0.5"); r /= 0.5
    chain.append(f"atempo={r:.5f}"); sf.write(f"{td}/i.wav", s, SR)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{td}/i.wav", "-af", ",".join(chain), "-ar", str(SR), f"{td}/o.wav"], check=True)
    o, _ = sf.read(f"{td}/o.wav", dtype="float32"); return o[:n] if len(o) >= n else np.pad(o, (0, n - len(o)))
done = 0
for d in sorted(glob.glob("interview/queue/*/voice_cues.json")):
    F = os.path.dirname(d)
    if os.path.basename(F) in POSTED or os.path.exists(f"{F}/voice.done"): continue
    cues = json.load(open(d))
    if not all(os.path.exists(clip(c["text"])) for c in cues["cues"]): print("waiting on clips:", F); continue
    with tempfile.TemporaryDirectory() as td:
        bed, _ = sf.read(f"{F}/bed.wav", dtype="float32"); n = len(bed); v = np.zeros(n, np.float32)
        cl = cues["cues"]
        for k, c in enumerate(cl):
            s, sr = sf.read(clip(c["text"]), dtype="float32"); assert sr == SR
            s = squeeze(trim(s)); end = cl[k + 1]["t"] if k + 1 < len(cl) else cues["dur"] - 0.4
            room = int((end - c["t"] - 0.1) * SR)            # space before the next line starts
            tgt = min(len(s), room); tgt = max(tgt, int(len(s) / 1.3))   # never faster than 1.3x
            s = fit(s, tgt, td) if tgt != len(s) else s; i = int(c["t"] * SR); j = min(n, i + len(s)); v[i:j] += s[:j - i]
        v /= max(1e-6, np.abs(v).max()) / 0.9; sf.write(f"{td}/v.wav", v, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{td}/v.wav", "-af",
                        "highpass=f=70,equalizer=f=180:t=q:w=1:g=1.5,equalizer=f=3000:t=q:w=1.5:g=1,deesser=i=0.4,"
                        "acompressor=threshold=-18dB:ratio=1.8:attack=15:release=200:makeup=1.5", "-ar", str(SR), f"{td}/vf.wav"], check=True)
        vf, _ = sf.read(f"{td}/vf.wav", dtype="float32"); vf = vf[:n] if len(vf) >= n else np.pad(vf, (0, n - len(vf)))
        vf /= max(1e-6, np.abs(vf).max()) / 0.9; mix = vf + bed; mix /= max(1.0, np.abs(mix).max() / 0.95); sf.write(f"{td}/m.wav", mix, SR)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{F}/video.mp4", "-i", f"{td}/m.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                        "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-shortest",
                        "-movflags", "+faststart", f"{td}/new.mp4"], check=True)
        os.replace(f"{td}/new.mp4", f"{F}/video.mp4")
    open(f"{F}/voice.done", "w").write("aoede\n"); print("voiced", F); done += 1
print("remixed", done)
