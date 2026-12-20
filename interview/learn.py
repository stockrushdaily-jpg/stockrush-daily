#!/usr/bin/env python3
"""Interview Reels learning loop: learn.py state/state.json

1. Reads every posted interview Reel (state["interview_media"]) and pulls its numbers from the Graph API:
   views, reach, saves, shares, average watch time (Insights) plus likes and comments (media fields).
2. Joins them with each Reel's interview/queue/<name>/meta.json (field, company, topic, hook type, length, voice).
3. Scores each Reel: views + 20 x (shares + saves) + 5 x comments, and completion = avg watch / length.
   Only Reels at least 3 days old are used to pick winners (most Reel views come in the first days).
4. Rewrites the "learned" part of interview/playbook.json and interview/PLAYBOOK.md, which the next render reads.

Insights need the instagram_business_manage_insights permission (Instagram Login keys) or
instagram_manage_insights (Facebook Login keys). Without it, likes and comments are used alone and the
playbook says so.
"""
import datetime as dt, json, os, statistics, sys, urllib.error, urllib.parse, urllib.request

BASE = os.environ.get("IG_GRAPH_BASE", "https://graph.facebook.com/v25.0").rstrip("/")
HERE = os.path.dirname(os.path.abspath(__file__))
QUEUE, PB_JSON, PB_MD = os.path.join(HERE, "queue"), os.path.join(HERE, "playbook.json"), os.path.join(HERE, "PLAYBOOK.md")
MIN_AGE_DAYS, SETTLE_DAYS, MIN_GROUP = 3, 10, 2

def get(path, token, **p):
    p["access_token"] = token
    try:
        with urllib.request.urlopen(f"{BASE}/{path}?{urllib.parse.urlencode(p)}", timeout=30) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return {"error": e.read().decode(errors="replace")[:300]}

def fetch(mid, token):
    m = get(mid, token, fields="timestamp,like_count,comments_count,permalink")
    out = {"likes": m.get("like_count"), "comments": m.get("comments_count"), "at": m.get("timestamp"), "link": m.get("permalink")}
    ins = get(f"{mid}/insights", token, metric="views,reach,saved,shares,ig_reels_avg_watch_time")
    if "data" in ins:
        out.update({d["name"]: (d.get("values") or [{}])[0].get("value", 0) for d in ins["data"]})
        out["insights"] = True
    else:
        out["insights"] = False; out["insights_error"] = ins.get("error", "")[:200]
    return out

def score(m):
    return (m.get("views") or 0) + 20 * ((m.get("shares") or 0) + (m.get("saved") or 0)) + 5 * (m.get("comments") or 0) + (m.get("likes") or 0)

def bucket(sec):
    return "under 15 s" if sec < 15 else "15-20 s" if sec <= 20 else "over 20 s"

def main():
    state_path = sys.argv[1]; token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not token: sys.exit("IG_ACCESS_TOKEN is not set.")
    state = json.load(open(state_path)) if os.path.exists(state_path) else {}
    store = state.setdefault("interview_metrics", {}); now = dt.datetime.now(dt.timezone.utc)
    rows, blocked = [], False
    for name, mid in state.get("interview_media", {}).items():
        if not mid: continue
        old = store.get(name)
        m = old if old and old.get("settled") else fetch(mid, token)
        if m.get("at"):
            age = (now - dt.datetime.fromisoformat(m["at"].replace("+0000", "+00:00"))).total_seconds() / 86400
            m["age_days"] = round(age, 1); m["settled"] = age > SETTLE_DAYS
        store[name] = m; blocked |= not m.get("insights")
        meta_p = os.path.join(QUEUE, name, "meta.json")
        meta = json.load(open(meta_p)) if os.path.exists(meta_p) else {}
        watch = (m.get("ig_reels_avg_watch_time") or 0) / 1000
        rows.append({"name": name, **meta, **m, "score": score(m),
                     "completion": round(watch / meta["length_s"], 2) if meta.get("length_s") and watch else None})
    ready = [r for r in rows if (r.get("age_days") or 0) >= MIN_AGE_DAYS]
    pb = json.load(open(PB_JSON)) if os.path.exists(PB_JSON) else {}
    learned = {"updated": now.isoformat(timespec="minutes"), "reels_counted": len(ready), "reels_total": len(rows),
               "insights_blocked": blocked, "groups": {}, "notes": []}
    for key in ("field", "company", "hook_type", "length_bucket", "voice", "topic_kind"):
        g = {}
        for r in ready:
            k = bucket(r["length_s"]) if key == "length_bucket" and r.get("length_s") else r.get(key)
            if k: g.setdefault(k, []).append(r["score"])
        learned["groups"][key] = {k: {"posts": len(v), "median_score": statistics.median(v)} for k, v in g.items()}
    render = pb.setdefault("render", {})
    def winner(key):
        g = {k: v for k, v in learned["groups"][key].items() if v["posts"] >= MIN_GROUP}
        return max(g, key=lambda k: g[k]["median_score"]) if len(g) >= 2 else None
    if (w := winner("hook_type")): render["hook_type"] = w; learned["notes"].append(f"Best hook so far: {w}.")
    if (w := winner("length_bucket")): learned["notes"].append(f"Best length so far: {w}.")
    for key in ("field", "company", "topic_kind"):
        g = learned["groups"][key]
        if g: learned[f"{key}_ranking"] = sorted(g, key=lambda k: -g[k]["median_score"])
    if blocked:
        learned["notes"].append("Insights are blocked for this key, so views, saves, shares and watch time are missing. "
                                "Scores use likes and comments only until the key has the insights permission.")
    if not ready:
        learned["notes"].append("No interview Reel is 3 days old yet, so the playbook still runs on the starting rules.")
    pb["learned"] = learned; pb["reels"] = sorted(rows, key=lambda r: -r["score"])
    json.dump(pb, open(PB_JSON, "w"), indent=1)
    lines = [f"# Interview Reels playbook (auto-updated {learned['updated']})", "",
             "## Results", "", "| Reel | Field | Hook | Length | Views | Likes | Comments | Saves | Shares | Avg watch | Score |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in pb["reels"]:
        lines.append(f"| {r['name']} | {r.get('field','')} | {r.get('hook_type','')} | {r.get('length_s','')} s | {r.get('views','-')} | {r.get('likes','-')} | "
                     f"{r.get('comments','-')} | {r.get('saved','-')} | {r.get('shares','-')} | {round((r.get('ig_reels_avg_watch_time') or 0)/1000,1)} s | {r['score']} |")
    lines += ["", "## What the next render uses", "", f"- Hook type: {render.get('hook_type')}", f"- Length target: {render.get('target_len')} s",
              f"- Countdown: {render.get('countdown_s')} s", ""] + [f"- {n}" for n in learned["notes"]] + ["", "## Starting rules", ""] + [f"- {x}" for x in pb.get("rules", [])]
    open(PB_MD, "w").write("\n".join(lines) + "\n")
    json.dump(state, open(state_path, "w"), indent=1)
    print("\n".join(lines))
    if os.environ.get("GITHUB_STEP_SUMMARY"): open(os.environ["GITHUB_STEP_SUMMARY"], "a").write("\n".join(lines) + "\n")

if __name__ == "__main__":
    main()
