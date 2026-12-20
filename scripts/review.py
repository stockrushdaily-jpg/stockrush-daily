#!/usr/bin/env python3
"""Hourly snapshot + daily review of every Reel (read only).
Saves followers and each Reel's numbers into state["snapshots"]; prints a review table:
views, reach, avg watch, saves and shares per 1,000 views, and the follower change in the 24 h after each post
(Instagram's API gives no per-Reel follows, so this is the account's change in that window; windows overlap).
Usage: review.py state/state.json"""
import datetime as dt, json, os, sys, urllib.error, urllib.parse, urllib.request
T = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split()); IG = os.environ.get("IG_USER_ID", "17841453490907245")
B = "https://graph.facebook.com/v25.0"
def get(path, **p):
    p["access_token"] = T
    try:
        with urllib.request.urlopen(f"{B}/{path}?{urllib.parse.urlencode(p)}", timeout=30) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: return {"error": e.read().decode(errors="replace")[:200]}
sp = sys.argv[1]; st = json.load(open(sp)) if os.path.exists(sp) else {}
now = dt.datetime.now(dt.timezone.utc)
acct = get(IG, fields="followers_count,media_count")
snap = {"at": now.isoformat(), "followers": acct.get("followers_count"), "media": {}}
media = get(f"{IG}/media", fields="id,timestamp,caption,permalink,like_count,comments_count", limit=60).get("data", [])
M = "views,reach,saved,shares,total_interactions,ig_reels_avg_watch_time"
for m in media:
    ins = get(f"{m['id']}/insights", metric=M)
    v = {d["name"]: d["values"][0]["value"] for d in ins.get("data", [])}
    v.update(likes=m.get("like_count"), comments=m.get("comments_count"))
    snap["media"][m["id"]] = v
snaps = st.setdefault("snapshots", []); snaps.append(snap); st["snapshots"] = snaps[-24 * 21:]
json.dump(st, open(sp, "w"))
def ts(s): return dt.datetime.fromisoformat(s.replace("+0000", "+00:00"))
def followers_at(t):
    best = None
    for s in snaps:
        if s.get("followers") is None: continue
        if best is None or abs(ts(s["at"]) - t) < abs(ts(best["at"]) - t): best = s
    return (best["followers"], abs(ts(best["at"]) - t)) if best else (None, None)
def at_age(mid, posted, hours):
    """Numbers closest to `hours` after posting (from snapshots), else latest."""
    want = posted + dt.timedelta(hours=hours); best = None
    for s in snaps:
        if mid in s["media"] and ts(s["at"]) <= want + dt.timedelta(hours=1):
            best = s
    return (best or snap)["media"].get(mid, {}), ts((best or snap)["at"])
print(f"FOLLOWERS {acct.get('followers_count')} at {now:%Y-%m-%d %H:%M} UTC, {len(snaps)} snapshots")
rows = []
for m in media:
    posted = ts(m["timestamp"]); age = (now - posted).total_seconds() / 3600
    v, when = at_age(m["id"], posted, 24)
    views = v.get("views") or 0
    f0, e0 = followers_at(posted); f1, e1 = followers_at(min(now, posted + dt.timedelta(hours=24)))
    fol = (f1 - f0) if (f0 is not None and f1 is not None and e0 < dt.timedelta(hours=2) and e1 < dt.timedelta(hours=2)) else None
    rows.append({"posted": f"{posted:%m-%d %H:%M}", "age_h": round(age, 1), "first_line": (m.get("caption") or "").split("\n")[0][:60],
                 "views": views, "reach": v.get("reach"), "avg_watch_s": round((v.get("ig_reels_avg_watch_time") or 0) / 1000, 1),
                 "saves_per_1k": round(1000 * (v.get("saved") or 0) / views, 1) if views else None,
                 "shares_per_1k": round(1000 * (v.get("shares") or 0) / views, 1) if views else None,
                 "likes": v.get("likes"), "comments": v.get("comments"), "followers_24h_after": fol,
                 "numbers_from": f"{when:%m-%d %H:%M}"})
for r in sorted(rows, key=lambda r: -r["views"]): print("REEL", json.dumps(r, ensure_ascii=False))
