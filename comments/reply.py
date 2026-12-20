#!/usr/bin/env python3
"""Post replies listed in comments/pending.json ([{"comment_id", "reply"}]) once each; skips ones already done.
Usage: reply.py comments/pending.json state/state.json"""
import json, os, sys, urllib.error, urllib.parse, urllib.request
T = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split())
B = "https://graph.facebook.com/v25.0"
todo = json.load(open(sys.argv[1])); st = json.load(open(sys.argv[2])) if os.path.exists(sys.argv[2]) else {}
done = set(st.get("comment_replies", []))
for r in todo:
    cid = r["comment_id"]
    if cid in done: print("already replied", cid); continue
    data = urllib.parse.urlencode({"message": r["reply"], "access_token": T}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{B}/{cid}/replies", data=data), timeout=30) as resp:
            print("replied", cid, json.loads(resp.read()).get("id")); done.add(cid)
    except urllib.error.HTTPError as e:
        print("FAILED", cid, e.read().decode(errors="replace")[:300])
st["comment_replies"] = sorted(done); json.dump(st, open(sys.argv[2], "w"), indent=1)
