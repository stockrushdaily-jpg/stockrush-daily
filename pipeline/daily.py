#!/usr/bin/env python3
"""Daily US close recap: fetch -> check at a second source -> script + caption -> Voice C video.

    python3 daily.py OUT_DIR [--date YYYY-MM-DD] [--no-video]

Writes OUT_DIR/video.mp4, caption.txt, episode.json, report.json.
Makes no video (exit 0) when the market was closed, and none (exit 2) when the figures can't be confirmed,
so the posting step posts nothing rather than something unchecked.
"""
import argparse, json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import market_data as md
from build_episode import build

def log(*a): print(*a, flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--date"); ap.add_argument("--no-video", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    report = {"made_at_utc": datetime.now(ZoneInfo("UTC")).isoformat(timespec="seconds"), "checks": [], "dropped": []}
    def finish(code, msg):
        report["result"] = msg; json.dump(report, open(os.path.join(a.out, "report.json"), "w"), indent=1); log(msg); sys.exit(code)

    a.date = a.date or os.environ.get("RECAP_DATE")
    day = a.date or md.latest_trading_day()
    today_ny = datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
    if not a.date and day != today_ny:
        finish(0, f"No US session today ({today_ny}); latest close is {day}. No video.")
    report["trading_day"] = day; log("Trading day", day)

    idx = {}
    for k in md.INDEXES:
        try:
            v = md.verify("idx:" + k, day)
        except Exception as e:
            finish(2, f"Index {k} could not be confirmed: {e}. No video.")
        if abs(v["pct"]) > 15: finish(2, f"Index {k} move {v['pct']:+.2f}% looks wrong. No video.")
        idx[k] = v; report["checks"].append({"item": k, "close": round(v["close"], 2), "pct": round(v["pct"], 2), "confirmed_by": v["second_source"]})
        log(f"  {k} {v['close']:,.2f} {v['pct']:+.2f}% confirmed by {v['second_source']}")

    names = json.load(open(os.path.join(HERE, "universe.json")))
    scanned = md.scan(list(names), day); log(f"Scanned {len(scanned)} of {len(names)} stocks")
    ranked_up = sorted((r for r in scanned.values() if r["pct"] > 0), key=lambda r: -r["pct"])
    ranked_dn = sorted((r for r in scanned.values() if r["pct"] < 0), key=lambda r: r["pct"])
    tick_of = {id(r): t for t, r in scanned.items()}
    movers = []
    for pool, want in ((ranked_up, 2), (ranked_dn, 2)):
        got = 0
        for r in pool[:8]:
            if got >= want: break
            t = tick_of[id(r)]
            if abs(r["pct"]) > 80: report["dropped"].append({"ticker": t, "why": "move too large to trust"}); continue
            try:
                v = md.verify("stk:" + t, day); v["ticker"] = t; movers.append(v); got += 1
                report["checks"].append({"item": t, "close": round(v["close"], 2), "pct": round(v["pct"], 2), "confirmed_by": v["second_source"]})
                log(f"  {t} {v['close']:,.2f} {v['pct']:+.2f}% confirmed by {v['second_source']}")
            except Exception as e:
                report["dropped"].append({"ticker": t, "why": str(e)}); log(f"  dropped {t}: {e}")
    movers.sort(key=lambda m: -abs(m["pct"]))

    ep, caption, meta = build(day, idx, movers, names)
    json.dump(meta, open(os.path.join(a.out, "meta.json"), "w"), indent=1)
    report["hook_style"] = meta["hook_style"]
    json.dump(ep, open(os.path.join(a.out, "episode.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(a.out, "caption.txt"), "w").write(caption)
    if a.no_video: finish(0, "Script and caption written (no video requested).")
    from make_video import make_video
    path, dur = make_video(ep, a.out); report["video_seconds"] = round(dur, 1)
    finish(0, f"Video ready: {path} ({dur:.1f}s)")

if __name__ == "__main__":
    main()
