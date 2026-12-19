#!/usr/bin/env python3
"""After a successful post, record it in state/state.json.
record.py out/post.json STATE [MEDIA_ID]   -> a breaking post (kept 14 days)
record.py teaching:NAME STATE   -> a lesson that went out (kept forever)"""
import datetime as dt, json, os, sys
post, state_path = sys.argv[1], sys.argv[2]
s = json.load(open(state_path)) if os.path.exists(state_path) else {"posts": []}
s.setdefault("posts", [])
if post.startswith("teaching:"):
    s.setdefault("teaching", []).append(post.split(":", 1)[1])
else:
    entry = json.load(open(post))
    if len(sys.argv) > 3 and sys.argv[3]:
        entry["media_id"] = sys.argv[3]
    s["posts"].append(entry)
cut = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=14)
s["posts"] = [p for p in s["posts"] if dt.datetime.fromisoformat(p["at"]) > cut]
os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
json.dump(s, open(state_path, "w"), indent=1)
print(f"Recorded; {len(s['posts'])} breaking post(s) in the last 14 days.")
