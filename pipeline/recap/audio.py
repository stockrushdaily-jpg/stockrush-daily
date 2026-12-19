"""Voiceover (Kokoro TTS, phrase by phrase), mic-style processing, synth music bed and whooshes.

    from recap.audio import make_audio
    timing = make_audio(episode, workdir)   # writes workdir/mix.wav, returns timing dict
"""
import os, subprocess
import numpy as np, soundfile as sf

SR = 24000
MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.join(os.path.dirname(__file__), "..", "models"))
DEFAULT_VOICE = "am_puck"   # Voice C, picked by Jack on Dec 19, 2026
_K = None
def kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    return _K

def _trim(s):
    idx = np.where(np.abs(s) > 0.01)[0]
    return s[max(idx[0] - 120, 0): idx[-1] + 1200] if len(idx) else s

def make_audio(ep, workdir, gap=0.10, scene_tail=0.12, music=True):
    os.makedirs(workdir, exist_ok=True)
    k = kokoro(); voice_name = ep.get("voice", DEFAULT_VOICE)
    t = 0.05; scenes = []; clips = []
    for sc in ep["scenes"]:
        st = t; phrases = []
        for spoken, cap, speed in sc["lines"]:
            s, sr = k.create(spoken, voice=voice_name, speed=float(speed), lang="en-us")
            assert sr == SR
            s = _trim(s.astype(np.float32))
            phrases.append({"start": t, "dur": len(s) / SR, "cap": cap}); clips.append((t, s)); t += len(s) / SR + gap
        t += scene_tail - gap
        scenes.append({"start": st, "dur": t - st, "phrases": phrases})
    total = t + 0.45; n = int(total * SR)
    voice = np.zeros(n, np.float32)
    for a, s in clips: i = int(a * SR); voice[i:i + len(s)] += s
    voice /= max(1e-6, np.abs(voice).max()) / 0.9
    raw, fx_path = os.path.join(workdir, "voice_raw.wav"), os.path.join(workdir, "voice_fx.wav")
    sf.write(raw, voice, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
        "highpass=f=80,equalizer=f=200:t=q:w=1:g=2,equalizer=f=3500:t=q:w=1.2:g=3,"
        "acompressor=threshold=-20dB:ratio=3:attack=5:release=80:makeup=2,aecho=0.9:0.6:22|38:0.10|0.06",
        "-ar", str(SR), fx_path], check=True)
    voice, _ = sf.read(fx_path, dtype="float32")
    voice = voice[:n] if len(voice) >= n else np.pad(voice, (0, n - len(voice)))
    voice /= max(1e-6, np.abs(voice).max()) / 0.9
    bed = _music(n, total, voice) if music else np.zeros(n, np.float32)
    fx = _whooshes(n, scenes)
    mix = voice + bed + fx; mix /= max(1.0, np.abs(mix).max() / 0.95)
    sf.write(os.path.join(workdir, "mix.wav"), mix, SR)
    return {"scenes": scenes, "total": total}

def _music(n, total, voice, bpm=128, seed=3):
    rng = np.random.default_rng(seed); m = np.zeros(n, np.float32); beat = 60 / bpm
    def env(L, a, d): x = np.arange(L) / SR; return np.minimum(x / a, 1) * np.exp(-x / d)
    def place(sig, at):
        a = int(at * SR)
        if 0 <= a < n: b = min(n, a + len(sig)); m[a:b] += sig[:b - a]
    L = int(0.3 * SR); x = np.arange(L) / SR
    kick = np.sin(2 * np.pi * (48 + 110 * np.exp(-x * 35)) * x) * np.exp(-x * 10)
    hl = int(0.05 * SR); hat = np.diff(rng.standard_normal(hl), prepend=0) * env(hl, 0.001, 0.012)
    cl = int(0.18 * SR); clap = np.diff(rng.standard_normal(cl), prepend=0) * env(cl, 0.002, 0.05)
    roots = [55.0, 43.65, 65.41, 49.0]
    chords = [[220, 261.63, 329.63], [174.61, 220, 261.63], [261.63, 329.63, 392], [196, 246.94, 293.66]]
    for b in range(int(total / beat) + 1):
        at = b * beat; bar = (b // 4) % 4
        place(kick, at); place(hat * 0.3, at + beat / 2); place(hat * 0.15, at + beat * 0.25); place(hat * 0.15, at + beat * 0.75)
        if b % 2 == 1: place(clap * 0.35, at)
        for h in (0, 0.5):
            Lb = int(beat / 2 * SR); xb = np.arange(Lb) / SR; f = roots[bar] * (2 if h else 1)
            place((np.sign(np.sin(2 * np.pi * f * xb)) * 0.4 + np.sin(2 * np.pi * f * xb) * 0.6) * env(Lb, 0.003, 0.1) * 0.25, at + h * beat)
        Ls = int(0.25 * SR); xs = np.arange(Ls) / SR
        place(sum(np.sin(2 * np.pi * f * xs) + 0.4 * np.sin(4 * np.pi * f * xs) for f in chords[bar]) * env(Ls, 0.003, 0.07) * 0.06, at + beat * 0.5)
    m /= max(1e-6, np.abs(m).max())
    fo = min(n, int(0.25 * SR)); m[-fo:] *= np.linspace(1, 0.3, fo)  # short tail: the video loops
    act = np.convolve((np.abs(voice) > 0.03).astype(np.float32), np.ones(int(0.2 * SR)) / int(0.2 * SR), "same")
    return m * (0.32 - 0.2 * np.clip(act * 3, 0, 1))

def _whooshes(n, scenes, seed=5):
    rng = np.random.default_rng(seed); fx = np.zeros(n, np.float32); wl = int(0.3 * SR)
    for sc in scenes[1:]:
        w = np.convolve(rng.standard_normal(wl), np.ones(5) / 5, "same") * np.sin(np.linspace(0, np.pi, wl)) ** 2 * 0.16
        a = int((sc["start"] - 0.1) * SR)
        if a >= 0: fx[a:a + wl] += w[:max(0, min(wl, n - a))]
    return fx
