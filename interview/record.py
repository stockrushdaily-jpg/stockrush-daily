#!/usr/bin/env python3
"""Mark an interview folder as posted: record.py NAME state/state.json MEDIA_ID"""
import datetime as dt, json, os, sys
name, p = sys.argv[1], sys.argv[2]; mid = sys.argv[3] if len(sys.argv) > 3 else ""
s = json.load(open(p)) if os.path.exists(p) else {}
s.setdefault("interview", []).append(name)
s.setdefault("interview_media", {})[name] = mid
s["interview_last"] = dt.datetime.now(dt.timezone.utc).isoformat()
json.dump(s, open(p, "w"), indent=1)
print(f"Interview post recorded: {name} ({len(s['interview'])} done)")
