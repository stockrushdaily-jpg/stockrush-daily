#!/usr/bin/env python3
"""Launch batch: post the ready-made Reels in launch/queue/<NN-name>/ one at a time, oldest (lowest NN) first.

Prints the next folder when one is due, or nothing. A post is due when:
- it's between 8 AM and 10 PM New York time (when the US audience is awake), and
- at least LAUNCH_GAP_MIN minutes (default 90) have passed since the previous launch post.
Each folder holds caption.txt, optionally cover.jpg, and video.mp4 or video_path.txt (a repo path to the video).
Usage: next.py state/state.json
"""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
GAP = int(os.environ.get("LAUNCH_GAP_MIN", "90"))
state = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
now = dt.datetime.now(dt.timezone.utc)
if os.environ.get("LAUNCH_NOW"):
    now = dt.datetime.fromisoformat(os.environ["LAUNCH_NOW"])
ny = now.astimezone(ZoneInfo("America/New_York"))
done = set(state.get("launch", []))
q = "launch/queue"
def video(n):
    """video.mp4 in the folder, or the repo path written in video_path.txt (to reuse a lesson video)."""
    f = os.path.join(q, n, "video_path.txt")
    v = open(f).read().strip() if os.path.isfile(f) else os.path.join(q, n, "video.mp4")
    return v if os.path.isfile(v) else None


todo = [n for n in sorted(os.listdir(q)) if os.path.isdir(os.path.join(q, n)) and n not in done
        and video(n)] if os.path.isdir(q) else []
if not todo:
    print("Launch batch finished (or empty).", file=sys.stderr); sys.exit(0)
if not (8 <= ny.hour < 22) and not os.environ.get("FORCE"):
    print(f"{ny:%H:%M} New York: outside 8 AM-10 PM, waiting.", file=sys.stderr); sys.exit(0)
last = state.get("launch_last")
if last and now - dt.datetime.fromisoformat(last) < dt.timedelta(minutes=GAP) and not os.environ.get("FORCE"):
    print(f"Last launch post at {last}; next one {GAP} min after that.", file=sys.stderr); sys.exit(0)
print(os.path.join(q, todo[0]))
