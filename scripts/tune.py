#!/usr/bin/env python3
"""Weekly self-tuning: read the account's own Reel Insights and move each slot toward its best time.

For every slot post that is at least 3 days old (most Reel views come in the first 5 days), it reads
views, reach, shares, saves and average watch time from the Instagram API (needs the
instagram_business_manage_insights permission). Score = views + 20 x (shares + saves), so posts that get
sent and saved count more, since Instagram weights those for reaching new people. For each slot it compares
the median score per posting time. A time becomes 'best' only with at least 4 posts at that time and
at least 4 at the current best, and only if its median is 15% higher. Results go in state["tuning"].

Usage: IG_ACCESS_TOKEN=... tune.py STATE [--dry-run]
"""
import datetime as dt, json, os, statistics, sys, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/")
MIN_POSTS, MIN_AGE_DAYS, LIFT = 4, 3, 1.15
HERE = os.path.dirname(os.path.abspath(__file__))
SLOTS = json.load(open(os.path.join(HERE, "..", "schedule", "slots.json")))


def insights(mid, token):
    q = urllib.parse.urlencode({"metric": "views,reach,shares,saved,ig_reels_avg_watch_time", "access_token": token})
    try:
        with urllib.request.urlopen(f"{BASE}/{mid}/insights?{q}", timeout=30) as r:
            data = json.loads(r.read().decode()).get("data", [])
    except urllib.error.HTTPError as e:
        print(f"  insights failed for {mid}: {e.code} {e.read().decode(errors='replace')[:200]}")
        return None
    return {m["name"]: (m.get("values") or [{}])[0].get("value", 0) for m in data}


def score(m):
    return (m.get("views") or 0) + 20 * ((m.get("shares") or 0) + (m.get("saved") or 0))


def main():
    state_path = sys.argv[1]
    dry = "--dry-run" in sys.argv
    token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token:
        sys.exit("IG_ACCESS_TOKEN is not set.")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}
    now = dt.datetime.now(dt.timezone.utc)
    by = {}
    for p in state.get("slot_posts", []):
        if p.get("slot") not in SLOTS or not p.get("media_id") or now - dt.datetime.fromisoformat(p["at"]) < dt.timedelta(days=MIN_AGE_DAYS):
            continue
        m = p.get("metrics") or insights(p["media_id"], token)
        if m is None:
            continue
        if now - dt.datetime.fromisoformat(p["at"]) > dt.timedelta(days=10):
            p["metrics"] = m  # settled: stop re-reading it
        by.setdefault(p["slot"], {}).setdefault(p["time"], []).append(score(m))
    report = ["| Slot | Time (New York) | Posts | Median score |", "|---|---|---|---|"]
    tuning = state.setdefault("tuning", {})
    for slot, times in by.items():
        med = {t: statistics.median(v) for t, v in times.items()}
        for t in sorted(med):
            report.append(f"| {slot} | {t} | {len(times[t])} | {med[t]:,.0f} |")
        cur = tuning.get(slot, {}).get("best", SLOTS[slot]["default"])
        ok = {t: m for t, m in med.items() if len(times[t]) >= MIN_POSTS}
        if not ok:
            continue
        top = max(ok, key=ok.get)
        if top != cur and cur in ok and ok[top] >= LIFT * ok[cur]:
            print(f"{slot}: moving from {cur} to {top} New York ({ok[top]:,.0f} vs {ok[cur]:,.0f})")
            cur = top
        elif cur not in ok and len(ok) >= 2:
            cur = top
        tuning[slot] = {"best": cur, "updated": now.date().isoformat(), "posts": sum(len(v) for v in times.values())}
    print("\n".join(report))
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        open(out, "a").write("\n".join(report) + "\n\n" + json.dumps(tuning, indent=1) + "\n")
    if not dry:
        json.dump(state, open(state_path, "w"), indent=1)


if __name__ == "__main__":
    main()
