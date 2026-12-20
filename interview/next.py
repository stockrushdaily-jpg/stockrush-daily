#!/usr/bin/env python3
"""Interview Reels: post interview/queue/<NN-name>/ one at a time, in order.
Prints the next folder when one is due, or nothing. Due when the time is at or after INTERVIEW_START
(UTC, ISO) and at least INTERVIEW_GAP_MIN minutes have passed since the previous interview post.
Usage: next.py state/state.json"""
import datetime as dt, json, os, sys
GAP = int(os.environ.get("INTERVIEW_GAP_MIN", "110"))
START = dt.datetime.fromisoformat(os.environ.get("INTERVIEW_START", "2026-12-20T02:00:00+00:00"))
state = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
now = dt.datetime.fromisoformat(os.environ["NOW"]) if os.environ.get("NOW") else dt.datetime.now(dt.timezone.utc)
done = set(state.get("interview", [])); q = "interview/queue"
todo = [n for n in sorted(os.listdir(q)) if os.path.isfile(os.path.join(q, n, "video.mp4")) and n not in done]
if not todo: print("All interview Reels posted.", file=sys.stderr); sys.exit(0)
if now < START: print(f"Waiting until {START:%H:%M} UTC.", file=sys.stderr); sys.exit(0)
last = state.get("interview_last")
if last and now - dt.datetime.fromisoformat(last) < dt.timedelta(minutes=GAP) and not os.environ.get("FORCE"):
    print(f"Last interview post at {last}; waiting {GAP} min.", file=sys.stderr); sys.exit(0)
print(os.path.join(q, todo[0]))
