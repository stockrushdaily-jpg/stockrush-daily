"""Turn script lines into Gemini text-to-speech clips (voice Aoede, same as the Shearpoint interview mode).
Reads voice/requests/<name>.json (a list of lines), writes voice/out/<sha1[:16]>.wav at 24 kHz mono."""
import base64, hashlib, json, os, sys, time, urllib.request, urllib.error, wave
name = sys.argv[1]; key = os.environ.get("GEMINI_API_KEY")
if not key: sys.exit("GEMINI_API_KEY secret is not set yet")
model = os.environ.get("TTS_MODEL", "gemini-2.5-flash-preview-tts"); voice = os.environ.get("TTS_VOICE", "Aoede")
style = "Read this like a friendly engineer talking to a friend, relaxed and natural, not like an announcer: "
lines = json.load(open(f"voice/requests/{name}.json")); os.makedirs("voice/out", exist_ok=True)
import subprocess  # keep clips made by earlier runs so no request is spent twice
subprocess.run("git fetch -q origin voice-out && git archive origin/voice-out out | tar -x -C voice", shell=True)
url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
for t in lines:
    out = f"voice/out/{hashlib.sha1(t.strip().encode()).hexdigest()[:16]}.wav"
    if os.path.exists(out): continue
    body = {"contents": [{"parts": [{"text": style + t}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    for attempt in range(5):
        req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json", "x-goog-api-key": key})
        try:
            r = json.load(urllib.request.urlopen(req, timeout=120)); break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:1500]
            if e.code in (429, 500, 503) and attempt < 4: time.sleep(30 * (attempt + 1)); continue
            print(f"Gemini error {e.code}: {msg}"); print("STOPPED_EARLY"); sys.exit(0)
    pcm = base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    with wave.open(out, "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(pcm)
    print("made", out, len(pcm) / 48000, "s"); time.sleep(int(os.environ.get("TTS_GAP", "22")))
