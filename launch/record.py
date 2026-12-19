#!/usr/bin/env python3
"""Mark a launch folder as posted: record.py NAME state/state.json"""
import datetime as dt, json, os, sys
name, p = sys.argv[1], sys.argv[2]
s = json.load(open(p)) if os.path.exists(p) else {"posts": []}
s.setdefault("launch", []).append(name)
s["launch_last"] = dt.datetime.now(dt.timezone.utc).isoformat()
json.dump(s, open(p, "w"), indent=1)
print(f"Launch post recorded: {name} ({len(s['launch'])} done)")
