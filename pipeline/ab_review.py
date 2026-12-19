#!/usr/bin/env python3
"""Monday hook review: which hook style gets the most views, shares and saves, per video type.

Reads state["slot_posts"] (each post should carry "kind" and "hook_style" copied from the video's meta.json),
uses the same score as scripts/tune.py (views + 20 x (shares + saves)) on posts at least 3 days old, and writes
state["hooks"][kind] = {"weights": {style: w}, "medians": {...}, "posts": {...}, "updated": date}.

Rule: a style needs 3+ scored posts to count. The best style gets 60% of future picks, the rest share 40%
so the test keeps learning. Fewer than 2 styles with enough posts: equal weights (keep testing).

Usage: [IG_ACCESS_TOKEN=...] ab_review.py STATE [--dry-run]
Metrics come from the post's stored "metrics"; missing ones are read from the Instagram API when a key is set.
"""
import datetime as dt, json, os, statistics, sys, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/")
MIN_POSTS, MIN_AGE_DAYS, WIN_SHARE = 3, 3, 0.6
STYLES = {"daily": ["number", "question", "owned"], "lesson": ["claim", "question", "mistake"], "breaking": ["number", "question", "owned"]}

def insights(mid, token):
    q = urllib.parse.urlencode({"metric": "views,reach,shares,saved,ig_reels_avg_watch_time", "access_token": token})
    try:
        with urllib.request.urlopen(f"{BASE}/{mid}/insights?{q}", timeout=30) as r:
            data = json.loads(r.read().decode()).get("data", [])
    except urllib.error.HTTPError as e:
        print(f"  insights failed for {mid}: {e.code}"); return None
    return {m["name"]: (m.get("values") or [{}])[0].get("value", 0) for m in data}

def score(m): return (m.get("views") or 0) + 20 * ((m.get("shares") or 0) + (m.get("saved") or 0))

def review(state, token=None, now=None):
    now = now or dt.datetime.now(dt.timezone.utc); by = {}
    for p in state.get("slot_posts", []) + state.get("posts", []):
        kind, style = p.get("kind"), p.get("hook_style")
        if not kind or not style or not p.get("at"): continue
        if now - dt.datetime.fromisoformat(p["at"]) < dt.timedelta(days=MIN_AGE_DAYS): continue
        m = p.get("metrics")
        if m is None and token and p.get("media_id"): m = insights(p["media_id"], token)
        if not m: continue
        by.setdefault(kind, {}).setdefault(style, []).append(score(m))
    hooks = state.setdefault("hooks", {}); lines = ["| Video type | Hook style | Posts | Median score |", "|---|---|---|---|"]
    for kind, styles in STYLES.items():
        got = by.get(kind, {}); med = {s: statistics.median(v) for s, v in got.items() if len(v) >= MIN_POSTS}
        for s in styles:
            if s in got: lines.append(f"| {kind} | {s} | {len(got[s])} | {statistics.median(got[s]):,.0f} |")
        if len(med) >= 2:
            best = max(med, key=med.get); rest = [s for s in styles if s != best]
            w = {s: round((1 - WIN_SHARE) / len(rest), 3) for s in rest}; w[best] = WIN_SHARE
        else:
            best = None; w = {s: 1.0 for s in styles}
        hooks[kind] = {"weights": w, "best": best, "medians": {s: round(v) for s, v in med.items()},
                       "posts": {s: len(v) for s, v in got.items()}, "updated": now.date().isoformat()}
    return "\n".join(lines)

if __name__ == "__main__":
    path = sys.argv[1]; state = json.load(open(path)) if os.path.exists(path) else {}
    table = review(state, os.environ.get("IG_ACCESS_TOKEN", "").strip() or None)
    print(table); print(json.dumps(state["hooks"], indent=1))
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write("\n### Hook A/B\n" + table + "\n")
    if "--dry-run" not in sys.argv: json.dump(state, open(path, "w"), indent=1)
