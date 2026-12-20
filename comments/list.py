#!/usr/bin/env python3
"""Print every comment on the account's recent Reels, with whether @shearpoint.ai has replied (read only)."""
import json, os, urllib.error, urllib.parse, urllib.request
T = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split())
IG = os.environ.get("IG_USER_ID", "17841453490907245")
B = "https://graph.facebook.com/v25.0"
def get(path, **p):
    p["access_token"] = T
    try:
        with urllib.request.urlopen(f"{B}/{path}?{urllib.parse.urlencode(p)}", timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: return {"error": e.read().decode(errors="replace")[:300]}
me = get(IG, fields="username").get("username", "shearpoint.ai")
for m in get(f"{IG}/media", fields="id,caption,timestamp", limit=30).get("data", []):
    cs = get(f"{m['id']}/comments", fields="id,text,username,timestamp,replies{username,text}", limit=50)
    for c in cs.get("data", []):
        if c.get("username") == me: continue
        replied = any(r.get("username") == me for r in c.get("replies", {}).get("data", []))
        print("COMMENT", json.dumps({"id": c["id"], "media": m["id"], "post": (m.get("caption") or "").split("\n")[0][:80],
                                     "user": c.get("username"), "text": c.get("text"), "at": c.get("timestamp"), "replied": replied}))
