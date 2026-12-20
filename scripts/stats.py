#!/usr/bin/env python3
"""Print every Reel on the account with its numbers (views, reach, likes, comments, saves, shares, avg watch)."""
import json, os, sys, urllib.error, urllib.parse, urllib.request
T = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split())
IG = os.environ.get("IG_USER_ID", "17841453490907245")
B = "https://graph.facebook.com/v25.0"
def get(path, **p):
    p["access_token"] = T
    try:
        with urllib.request.urlopen(f"{B}/{path}?{urllib.parse.urlencode(p)}", timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: return {"error": e.read().decode(errors="replace")[:300]}
acct = get(IG, fields="username,followers_count,follows_count,media_count,biography,website")
print("ACCOUNT", json.dumps(acct))
media = get(f"{IG}/media", fields="id,timestamp,caption,media_product_type,like_count,comments_count,permalink", limit=50).get("data", [])
for m in media:
    ins = get(f"{m['id']}/insights", metric=os.environ.get("METRICS","views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time,ig_reels_video_view_total_time,follows,profile_visits"))
    cm = get(f"{m['id']}/comments", fields="id,timestamp", limit=50)
    ncm = len(cm.get("data", [])) if "data" in cm else ("comments error: " + str(cm.get("error", ""))[:120])
    vals = {d["name"]: d["values"][0]["value"] for d in ins.get("data", [])} if "data" in ins else ins
    print("POST", json.dumps({"time": m["timestamp"], "first_line": (m.get("caption") or "").split("\n")[0][:70],
                              "likes": m.get("like_count"), "comments": m.get("comments_count"), "link": m.get("permalink"), "comments_read": ncm, **vals}))
