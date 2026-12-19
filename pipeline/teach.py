#!/usr/bin/env python3
"""Evening teaching Reel: one beginner stock concept, ~30 s, Voice C.

    python3 teach.py OUT_DIR [--topic ID] [--date YYYY-MM-DD] [--no-video] [--list]
    python3 teach.py teaching/queue --queue 7      # pre-render the next 7 lessons for the posting queue

The topic rotates by date through topics.json, so nothing repeats until the whole list has run
(31 topics, about a month of nightly posts). Add topics to topics.json to lengthen the cycle.
Writes OUT_DIR/video.mp4, caption.txt, episode.json.
"""
import argparse, json, os, sys
from datetime import date, datetime
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from recap.hooks import pick as pick_hook
EPOCH = date(2026, 12, 21)  # lesson 1

def pick(topics, day):
    i = (day - EPOCH).days % len(topics); return i, topics[i]

def build(topic, lesson_no, seed=None):
    e = topic["emoji"]; h, d, x, k, a = topic["hook"], topic["define"], topic["example"], topic["takeaway"], topic["ask"]
    style = pick_hook("lesson", ["claim", "question", "mistake"], seed or topic["id"])
    tag_q = topic["tag"].rstrip("?") + "?"
    hook = {"claim": (h["top"], h["big"], h["say"], h["cap"]),
            "question": ("DO YOU ACTUALLY UNDERSTAND", tag_q, f"Do you actually understand {topic['say_name']}? Give me twenty seconds.", "Do you actually understand this?"),
            "mistake": ("MOST BEGINNERS GET THIS WRONG", topic["tag"], f"Most beginners get {topic['say_name']} wrong. Here's the fix.", "Most beginners get this wrong")}[style]
    scenes = [
        {"type": "hook", "top": hook[0], "big": hook[1], "accent": "gold", "pill": "STOCKS 101", "pill_up": True,
         "emoji": [e[0], "🚀", e[1]], "lines": [[hook[2], hook[3], 1.05]]},
        {"type": "card", "tag": topic["tag"], "big": d["big"], "sub": d.get("sub", ""), "accent": "gold", "emoji": e,
         "lines": [[d["say"], d["cap"], 1.05]]},
        {"type": "table", "title": x["title"], "rows": [[r[0], r[1]] for r in x["rows"]], "emoji": x.get("emoji"),
         "lines": [[r[2], r[3], 1.08] for r in x["rows"]]},
        {"type": "card", "tag": "THE TAKEAWAY", "big": k["big"], "sub": k.get("sub", ""), "accent": "green", "emoji": ["💡", "✅", "🧠"],
         "lines": [[k["say"], k["cap"], 1.05]]},
        {"type": "cta", "q": a["q"], "emoji": ["🤔", "💬", "👇"], "follow": "FOLLOW FOR MORE",
         "lines": [[a["say"], a["cap"], 1.12], ["Follow for a new lesson every night.", "Follow for a new lesson every night", 1.2]]},
    ]
    ep = {"header": "INVESTING FOR BEGINNERS", "header_right": f"LESSON #{lesson_no}", "voice": "am_puck", "loop": True,
          "ticker": ["STOCKS 101", topic["search"].upper(), "NEW LESSON EVERY NIGHT", "NOT FINANCIAL ADVICE"], "scenes": scenes}
    cap_lines = [f"{topic['search']} | Stock market basics for beginners 📚", "", f"{h['cap']} 👇", f"📌 {d['cap']}"]
    cap_lines += [f"• {r[3]}" for r in x["rows"]]
    cap_lines += [f"💡 {k['cap']}", "", f"{a['cap']} Comment below 👇", "Save this for later and send it to a friend who's new to investing 📲",
                  "", "Educational only. Not financial advice.", "", f"#investingforbeginners #stockmarketforbeginners #financeeducation {topic['hashtag']} #stocks"]
    meta = {"kind": "lesson", "hook_style": style, "topic": topic["id"], "lesson": lesson_no}
    return ep, "\n".join(cap_lines) + "\n", meta

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out", nargs="?"); ap.add_argument("--topic"); ap.add_argument("--date")
    ap.add_argument("--no-video", action="store_true"); ap.add_argument("--list", action="store_true")
    ap.add_argument("--queue", type=int, metavar="N", help="render the next N lessons not yet in OUT (e.g. teaching/queue) as NNN-topic folders")
    a = ap.parse_args()
    topics = json.load(open(os.path.join(HERE, "topics.json")))
    if a.list:
        for i, t in enumerate(topics): print(i + 1, t["id"], "-", t["tag"])
        return
    if a.queue:
        from make_video import make_video
        os.makedirs(a.out, exist_ok=True); made = 0
        for i, t in enumerate(topics):
            if made >= a.queue: break
            folder = os.path.join(a.out, f"{i + 1:03d}-{t['id']}")
            if os.path.isfile(os.path.join(folder, "video.mp4")): continue
            ep, caption, meta = build(t, i + 1); os.makedirs(folder, exist_ok=True)
            json.dump(meta, open(os.path.join(folder, "meta.json"), "w"), indent=1)
            json.dump(ep, open(os.path.join(folder, "episode.json"), "w"), indent=1, ensure_ascii=False)
            open(os.path.join(folder, "caption.txt"), "w").write(caption)
            path, dur = make_video(ep, folder); made += 1
            import shutil; shutil.rmtree(os.path.join(folder, "_work"), ignore_errors=True)
            print(f"{folder} ({dur:.1f}s)", flush=True)
        return
    day = datetime.strptime(a.date, "%Y-%m-%d").date() if a.date else datetime.now(ZoneInfo("America/New_York")).date()
    if a.topic:
        i = next(j for j, t in enumerate(topics) if t["id"] == a.topic); topic = topics[i]
    else:
        i, topic = pick(topics, day)
    ep, caption, meta = build(topic, i + 1, seed=day.isoformat())
    os.makedirs(a.out, exist_ok=True)
    json.dump(meta, open(os.path.join(a.out, "meta.json"), "w"), indent=1)
    json.dump(ep, open(os.path.join(a.out, "episode.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(a.out, "caption.txt"), "w").write(caption)
    print(f"Lesson #{i + 1}: {topic['id']}")
    if a.no_video: return
    from make_video import make_video
    path, dur = make_video(ep, a.out, with_previews=True); print(f"Video ready: {path} ({dur:.1f}s)")

if __name__ == "__main__":
    main()
