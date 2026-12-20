#!/usr/bin/env python3
"""Posting slots with self-tuning times.

  slot.py due SLOT STATE        exit 0 if SLOT should post now (inside its 30-minute window today, New York time,
                                and not already posted today); prints the chosen time. FORCE=1 skips the check.
  slot.py done SLOT STATE MEDIA [META]
                                record that SLOT posted now (media id from post_reel.py) for tuning; copies
                                kind and hook_style from the video's meta.json (for the hook A/B review).
                                SLOT "launch" records a launch-batch post (not a timed slot).

Which time a slot uses today: state["tuning"][SLOT] (written by tune.py) if present, else the default in
schedule/slots.json. When tuned, about 1 day in 4 tries another candidate time so the account keeps learning.
"""
import datetime as dt, hashlib, json, os, sys
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
HERE = os.path.dirname(os.path.abspath(__file__))
SLOTS = json.load(open(os.path.join(HERE, "..", "schedule", "slots.json")))
WINDOW_MIN = int(os.environ.get("SLOT_WINDOW_MIN", "30"))


def load(p):
    return json.load(open(p)) if os.path.exists(p) else {"posts": []}


def now_ny():
    if os.environ.get("SLOT_NOW"):
        return dt.datetime.fromisoformat(os.environ["SLOT_NOW"]).astimezone(NY)
    return dt.datetime.now(NY)


def chosen_time(slot, state, day):
    cfg = SLOTS[slot]
    tun = state.get("tuning", {}).get(slot)
    if not tun:
        return cfg["default"]
    others = [c for c in cfg["candidates"] if c != tun["best"]]
    h = int(hashlib.sha256(f"{slot}{day}".encode()).hexdigest(), 16)
    if others and h % 4 == 0:  # explore roughly one day in four
        return others[(h // 4) % len(others)]
    return tun["best"]


def main():
    cmd, slot, state_path = sys.argv[1], sys.argv[2], sys.argv[3]
    state = load(state_path)
    n = now_ny()
    day = n.date().isoformat()
    if cmd == "due":
        if os.environ.get("FORCE"):
            print("forced"); return
        cfg = SLOTS[slot]
        if n.weekday() not in cfg["days"]:
            print(f"{slot}: not a posting day"); sys.exit(1)
        if any(r["slot"] == slot and r["et_date"] == day for r in state.get("slot_posts", [])):
            print(f"{slot}: already posted today"); sys.exit(1)
        t = chosen_time(slot, state, day)
        hh, mm = map(int, t.split(":"))
        start = n.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if start <= n < start + dt.timedelta(minutes=WINDOW_MIN):
            print(t); return
        print(f"{slot}: today's time is {t} New York, now {n:%H:%M}"); sys.exit(1)
    if cmd == "done":
        media = sys.argv[4] if len(sys.argv) > 4 else ""
        t = chosen_time(slot, state, day) if slot in SLOTS else n.strftime("%H:%M")
        entry = {"slot": slot, "et_date": day, "time": t, "media_id": media, "at": dt.datetime.now(dt.timezone.utc).isoformat()}
        meta_path = sys.argv[5] if len(sys.argv) > 5 else ""
        if meta_path and os.path.isfile(meta_path):
            m = json.load(open(meta_path))
            entry.update({k: m[k] for k in ("kind", "hook_style") if k in m})
        state.setdefault("slot_posts", []).append(entry)
        state["slot_posts"] = state["slot_posts"][-400:]
        json.dump(state, open(state_path, "w"), indent=1)
        print(f"Recorded {slot} at {t} ({media}) {entry.get('kind', '')} {entry.get('hook_style', '')}")


if __name__ == "__main__":
    main()
