"""Speak Reel scripts with Gemini text-to-speech (voice Aoede, the same as the Shearpoint interview mode).
Each request file voice/requests/<name>.json is a list of lines for ONE Reel. All its lines go in one request
(the free plan allows about 10 requests a day), then the audio is split at the pauses into one clip per line.
Clips land in voice/out/<sha1(line)[:16]>.wav at 24 kHz mono.  Usage: gen_voice.py NAME|--all"""
import base64, hashlib, json, os, sys, time, glob, subprocess, urllib.request, urllib.error, wave
import numpy as np
key = os.environ.get("GEMINI_API_KEY")
if not key: sys.exit("GEMINI_API_KEY secret is not set yet")
model = os.environ.get("TTS_MODEL") or "gemini-2.5-flash-preview-tts"; voice = os.environ.get("TTS_VOICE", "Aoede"); SR = 24000
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
os.makedirs("voice/out", exist_ok=True)
subprocess.run("git fetch -q origin voice-out && git archive FETCH_HEAD out | tar -x -C voice", shell=True)
def h(t): return hashlib.sha1(t.strip().encode()).hexdigest()[:16]
def out(t): return f"voice/out/{h(t)}.wav"
def speak(text):
    body = {"contents": [{"parts": [{"text": text}]}], "generationConfig": {"responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for attempt in range(4):
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=180)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")
            if "PerDay" in msg: print("Daily free limit reached"); return None
            if e.code in (429, 500, 503) and attempt < 3: time.sleep(40 * (attempt + 1)); continue
            print(f"Gemini error {e.code}: {msg[:600]}"); return None
    time.sleep(int(os.environ.get("TTS_GAP", "22")))
    pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
def save(path, s):
    with wave.open(path, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(s, -1, 1) * 32767).astype(np.int16).tobytes())
def split(s, n):
    """Cut at the n-1 longest pauses."""
    hop = int(0.01 * SR); env = np.array([np.abs(s[i:i + hop]).max() for i in range(0, len(s) - hop, hop)])
    quiet = env < 0.02; gaps = []; i = 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]: j += 1
            if i > 0 and j < len(quiet): gaps.append((j - i, (i + j) // 2 * hop))
            i = j
        else: i += 1
    gaps = sorted(gaps, reverse=True)[:n - 1]
    if len(gaps) < n - 1 or (n > 1 and gaps[-1][0] < 25): return None   # pauses under 0.25 s: not a line break
    cuts = [0] + sorted(c for _, c in gaps) + [len(s)]
    return [s[a:b] for a, b in zip(cuts, cuts[1:])]
STYLE = ("Read these lines like a friendly engineer talking to a friend, relaxed and natural, not like an announcer. "
         "Leave a clear one-second pause after each line:\n\n")
names = [os.path.basename(p)[:-5] for p in sorted(glob.glob("voice/requests/*.json"))] if sys.argv[1] == "--all" else [sys.argv[1]]
for name in names:
    lines = [t for t in json.load(open(f"voice/requests/{name}.json")) if not os.path.exists(out(t))]
    if not lines: continue
    print("request", name, len(lines), "lines")
    s = speak(STYLE + "\n\n".join(lines))
    if s is None: break
    parts = split(s, len(lines))
    if parts is None:
        print("could not split", name, "- speaking line by line")
        for t in lines:
            s1 = speak("Say this like a friendly engineer talking to a friend, relaxed and natural: " + t)
            if s1 is None: break
            save(out(t), s1)
        continue
    for t, p in zip(lines, parts): save(out(t), p); print("made", out(t), round(len(p) / SR, 2))
