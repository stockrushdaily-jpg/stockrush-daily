#!/usr/bin/env python3
"""Decide tonight's teaching post.
Prints the folder to post (teaching/queue/<name>, holding video.mp4 + caption.txt), or nothing when:
- a breaking video already went out this New York evening (after 4 PM), or
- every queued lesson has been posted already.
Usage: next.py state/state.json"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
NY = ZoneInfo("America/New_York")
state = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
now = dt.datetime.now(dt.timezone.utc)
today = now.astimezone(NY).date().isoformat()
for p in state.get("posts", []):
    if p.get("et_date") == today and p.get("session") == "post":
        print(f"Breaking video {p['ticker']} already posted this evening; no lesson tonight.", file=sys.stderr)
        sys.exit(0)
done = set(state.get("teaching", []))
# lessons that went out in the launch batch
if os.path.exists("teaching/launched.txt"):
    done |= {l.strip() for l in open("teaching/launched.txt") if l.strip()}
q = "teaching/queue"
for name in sorted(os.listdir(q)) if os.path.isdir(q) else []:
    f = os.path.join(q, name)
    if name not in done and os.path.isfile(os.path.join(f, "video.mp4")) and os.path.isfile(os.path.join(f, "caption.txt")):
        print(f)
        sys.exit(0)
print("No new lesson in teaching/queue; nothing to post tonight.", file=sys.stderr)
