"""Pass/fail gate for queued Reels (the automatic part of the growth plan's show rules).
Checks: length on target, cover present, hook text set (meta hook / series hook), hook <= 8 words,
hook_style recorded, A-D + comment prompt + follow line in caption, answer letter not in the hook.
Usage: python3 tools/gate.py [folder ...]   (default: every folder in interview/queue not yet posted)"""
import glob, json, os, re, subprocess, sys
def dur(v): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True).stdout or 0)
posted = set()
try:
    import base64
    raw = subprocess.run(["gh", "api", "repos/stockrushdaily-jpg/stockrush-daily/contents/state.json?ref=watcher-state", "--jq", ".content"], capture_output=True, text=True).stdout
    posted = set(json.loads(base64.b64decode(raw)).get("interview", []))
except Exception: pass
folders = sys.argv[1:] or [f for f in sorted(glob.glob("interview/queue/*")) if os.path.basename(f) not in posted]
bad = 0
for F in folders:
    m = json.load(open(f"{F}/meta.json")) if os.path.exists(f"{F}/meta.json") else {}
    s = json.load(open(f"{F}/series.json")) if os.path.exists(f"{F}/series.json") else {}
    cap = open(f"{F}/caption.txt").read() if os.path.exists(f"{F}/caption.txt") else ""
    hook = " ".join(s.get("hook") or m.get("hook_text") or []) if isinstance(s.get("hook") or m.get("hook_text"), list) else (m.get("hook_text") or "")
    d = dur(f"{F}/video.mp4"); fails = []
    kind = "iq" if "iq" in os.path.basename(F) else ("series" if s else "single")
    if s: d1 = s["cd1"] + 4.0; d2 = (s["dur"] - s["reveal"] + 1.0) + 3.0
    if kind == "series":
        if not 14 <= d1 <= 22: fails.append(f"part 1 ~{d1:.0f}s (want 15-20)")
    elif not 14 <= d <= 30: fails.append(f"{d:.0f}s long (want 15-25)")
    if not os.path.exists(f"{F}/cover.jpg"): fails.append("no cover")
    if not hook: fails.append("no hook line")
    elif len(hook.split()) > 8: fails.append(f"hook {len(hook.split())} words (max 8)")
    if not m.get("hook_style"): fails.append("no hook_style in meta")
    if "iq" not in kind and "dark" not in F and "flat" not in F and "trick" not in F and not re.search(r"\bA\)", cap): fails.append("caption has no A-D")
    if "comment" not in cap.lower(): fails.append("caption has no comment prompt")
    if "like for daily interview questions" not in cap.lower() and not s: fails.append("caption has no follow + like line")
    ans = re.search(r"Answer: ([A-D])", open(f"{F}/source.txt").read()) if os.path.exists(f"{F}/source.txt") else None
    if ans and hook and re.search(rf"\b{ans.group(1)}\b", hook): fails.append("hook gives the answer letter")
    print(("PASS " if not fails else "FAIL ") + os.path.basename(F) + ("" if not fails else ": " + "; ".join(fails))); bad += bool(fails)
print(f"{len(folders) - bad} pass, {bad} fail")
