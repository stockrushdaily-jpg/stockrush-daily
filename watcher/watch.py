#!/usr/bin/env python3
"""Breaking after-hours / pre-market watcher for @stockrush.daily.

Every run (every 10 minutes during US after-hours and pre-market) it:
  1. reads the latest extended-hours price of each watchlist stock from source A (Yahoo Finance chart data),
  2. keeps only moves of at least BREAKING_MIN_PCT (default 8%) versus the last regular close,
  3. re-checks each candidate at source B (Nasdaq.com quote data): price within 1% and move within
     1.5 points, or it is dropped (never posts a figure two sources don't agree on),
  4. skips tickers already posted this session and stops at BREAKING_MAX_PER_DAY (default 3),
  5. for the single biggest confirmed move, writes out/episode.json + out/caption.txt for the video
     pipeline and out/post.json describing it. Exit code 0 always; out/post.json exists only if
     there is something to post.

State (what was posted when) lives in state/state.json, which the workflow keeps on the
`watcher-state` branch. Set WATCH_FIXTURES=dir to run on saved JSON instead of the network (tests).
"""
import csv
import datetime as dt
import json
import os
import sys
import urllib.request
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
NY = ZoneInfo("America/New_York")
MIN_PCT = float(os.environ.get("BREAKING_MIN_PCT", "8"))
MAX_PER_DAY = int(os.environ.get("BREAKING_MAX_PER_DAY", "3"))
PRICE_TOL = 0.01      # sources must agree on price within 1%
PCT_TOL = 1.5         # and on the move within 1.5 percentage points
MAX_AGE_MIN = 30      # latest trade must be this fresh
VOICE = os.environ.get("VOICE", "am_puck")  # Voice C
UA = {"User-Agent": "Mozilla/5.0 (compatible; stockrush-watcher/1.0)", "Accept": "application/json"}
FIX = os.environ.get("WATCH_FIXTURES")
sys.path.insert(0, os.path.join(HERE, "..", "pipeline"))
try:
    from recap.hooks import pick as pick_hook  # shared hook A/B weights (state["hooks"]["breaking"])
except Exception:
    pick_hook = None
HOOK_STYLES = ["number", "question", "owned"]


def get_json(url, fixture):
    if FIX:
        p = os.path.join(FIX, fixture)
        return json.load(open(p)) if os.path.exists(p) else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
            return json.loads(r.read().decode())
    except Exception as e:  # one bad source/ticker never stops the run
        print(f"  fetch failed: {fixture}: {e}", file=sys.stderr)
        return None


def session(now):
    """'post' (4-8 PM ET, weekdays), 'pre' (4-9:30 AM ET), or None."""
    n = now.astimezone(NY)
    if n.weekday() >= 5:
        return None
    m = n.hour * 60 + n.minute
    if 16 * 60 <= m < 20 * 60:
        return "post"
    if 4 * 60 <= m < 9 * 60 + 30:
        return "pre"
    return None


def source_a(t):
    """Yahoo Finance chart: last regular close + latest extended-hours trade."""
    j = get_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1m&range=1d&includePrePost=true",
                 f"yahoo_{t}.json")
    try:
        r = j["chart"]["result"][0]
        meta = r["meta"]
        base = float(meta["regularMarketPrice"])
        ts, closes = r["timestamp"], r["indicators"]["quote"][0]["close"]
        last = [(a, c) for a, c in zip(ts, closes) if c is not None][-1]
        return {"base": base, "price": float(last[1]), "time": int(last[0]),
                "name": meta.get("shortName") or meta.get("longName")}
    except Exception:
        return None


def money(s):
    return float(str(s).replace("$", "").replace(",", "").strip())


def source_b(t):
    """Nasdaq.com quote: during extended hours primaryData is the after-hours / pre-market price."""
    j = get_json(f"https://api.nasdaq.com/api/quote/{t}/info?assetclass=stocks", f"nasdaq_{t}.json")
    try:
        p = j["data"]["primaryData"]
        price = money(p["lastSalePrice"])
        pct = float(str(p["percentageChange"]).replace("%", "").replace("+", "").strip())
        return {"price": price, "pct": pct}
    except Exception:
        return None


def earnings_today(now, sess):
    """Tickers that reported today (after the close) or this morning, from Nasdaq's earnings calendar."""
    day = now.astimezone(NY).date()
    j = get_json(f"https://api.nasdaq.com/api/calendar/earnings?date={day.isoformat()}", f"earnings_{day}.json")
    out = {}
    try:
        for row in j["data"]["rows"] or []:
            out[row["symbol"].upper()] = row.get("time", "")
    except Exception:
        pass
    if sess == "pre":  # pre-market moves often follow last night's reports too
        prev = day - dt.timedelta(days=3 if day.weekday() == 0 else 1)
        j = get_json(f"https://api.nasdaq.com/api/calendar/earnings?date={prev.isoformat()}", f"earnings_{prev}.json")
        try:
            for row in j["data"]["rows"] or []:
                if "after" in row.get("time", ""):
                    out[row["symbol"].upper()] = row["time"]
        except Exception:
            pass
    return out


ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def words(n):
    n = int(n)
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + words(n % 100))
    return words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + words(n % 1000))


def say_pct(p):
    p = round(abs(p), 1)
    whole, tenth = int(p), int(round((p - int(p)) * 10))
    return words(whole) + (f" point {ONES[tenth]}" if tenth else "") + " percent"


def say_price(x):
    return words(round(x)) + " dollars"


def build(c, sess, why, now, state_path=None):
    up = c["pct"] > 0
    pct_s = f"{'+' if up else '-'}{abs(c['pct']):.1f}%"
    price_s = f"${c['price']:,.2f}"
    when = "AFTER HOURS" if sess == "post" else "PRE-MARKET"
    when_say = "after hours" if sess == "post" else "in pre-market trading"
    verb = "soaring" if up else "plunging"
    name, t = c["name"], c["ticker"]
    reason_cap = "Just reported earnings" if why else "Big move, details developing"
    style = pick_hook("breaking", HOOK_STYLES, f"{t}{now.date()}", state_path) if pick_hook else "number"
    made = "made" if up else "lost"
    hook_line = {
        "number": [f"Breaking! {name} is {verb} {say_pct(c['pct'])} {when_say}.",
                   f"BREAKING: {name} {pct_s} {when.lower()}", 1.12],
        "question": [f"Did you see what {name} just did {when_say}?",
                     f"Did you see {t} {when.lower()}?", 1.1],
        "owned": [f"If you own {name}, you just {made} {say_pct(c['pct'])} {when_say}.",
                  f"Own {t}? You just {made} {abs(c['pct']):.1f}%", 1.1],
    }[style]
    reason_say = "right after its earnings report." if why else "and the details are still coming in."
    ep = {
        "voice": VOICE,
        "header": "BREAKING",
        "header_right": f"{now.astimezone(NY).strftime('%a %b %d').upper()} · {when}",
        "ticker": [[t, price_s, pct_s]],
        "scenes": [
            {"type": "hook", "top": f"BREAKING · {when}", "big": f"{t} {pct_s}", "accent": "green" if up else "red",
             "pill": f"{t}  {'▲' if up else '▼'} {pct_s}  ·  {price_s}", "pill_up": up, "bg": "green" if up else "red",
             "emoji": ["🚨", "🚀" if up else "📉", "⚡"],
             "lines": [hook_line]},
            {"type": "mover", "tag": f"{when} {'SURGE' if up else 'PLUNGE'}", "ticker": t, "name": name,
             "price": price_s, "pct": pct_s, "up": up, "why": reason_cap,
             "emoji": ["🚀", "🤑", "📈"] if up else ["📉", "😬", "🩸"], "accent": "green" if up else "red",
             "lines": [[f"It's trading around {say_price(c['price'])},", f"Trading near {price_s}", 1.15],
                       [reason_say, reason_cap, 1.2]]},
            {"type": "cta", "q": ["WOULD YOU", "CHASE" if up else "BUY", f"{t} NOW?"],
             "follow": "FOLLOW FOR BREAKING MOVES", "emoji": ["🤔", "💬", "👇"],
             "lines": [[f"Would you {'chase it' if up else 'buy the dip'}? Tell me below.",
                        f"{'Chase it' if up else 'Buy the dip'}? Comment below", 1.12],
                       ["Follow for breaking market moves.", "Follow for breaking moves", 1.2]]},
        ],
    }
    cap = (f"🚨 BREAKING: {name} ({t}) {verb} {abs(c['pct']):.1f}% {when.lower()} {'🚀' if up else '📉'}\n\n"
           f"Last trade: {price_s} vs ${c['base']:,.2f} at the last close.\n"
           f"{reason_cap}.\n\n"
           f"Prices from extended-hours trading, which can swing fast and reverse by the open.\n\n"
           f"Would you {'buy the dip' if not up else 'chase it'}? 👇\n\n"
           f"Not financial advice. For education and entertainment only.\n\n"
           f"#stockmarket #stockstowatch #{t.lower()} #afterhours #stocknews")
    return ep, cap, {"kind": "breaking", "hook_style": style, "ticker": t}


def main():
    now = dt.datetime.now(dt.timezone.utc)
    if os.environ.get("WATCH_NOW"):
        now = dt.datetime.fromisoformat(os.environ["WATCH_NOW"])
    sess = session(now)
    out = sys.argv[1] if len(sys.argv) > 1 else "out"
    state_path = sys.argv[2] if len(sys.argv) > 2 else "state/state.json"
    os.makedirs(out, exist_ok=True)
    if not sess and not os.environ.get("WATCH_FORCE"):
        print("Market is not in after-hours or pre-market; nothing to do.")
        return
    sess = sess or "post"
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"posts": []}
    today = now.astimezone(NY).date().isoformat()
    # one "session" = an after-hours evening plus the next pre-market
    posted_today = [p for p in state["posts"] if p["et_date"] == today]
    if len(posted_today) >= MAX_PER_DAY:
        print(f"Already posted {len(posted_today)} breaking videos today; cap is {MAX_PER_DAY}.")
        return
    recent = {p["ticker"] for p in state["posts"]
              if now - dt.datetime.fromisoformat(p["at"]) < dt.timedelta(hours=18)}

    watch = list(csv.DictReader(open(os.path.join(HERE, "watchlist.csv"))))
    cands = []
    for row in watch:
        t = row["ticker"].strip().upper()
        if t in recent:
            continue
        a = source_a(t)
        if not a or a["base"] <= 0:
            continue
        age = (now.timestamp() - a["time"]) / 60
        if age > MAX_AGE_MIN:
            continue
        pct = (a["price"] / a["base"] - 1) * 100
        if abs(pct) >= MIN_PCT:
            cands.append({"ticker": t, "name": row["name"].strip() or a["name"] or t, "base": a["base"],
                          "price": a["price"], "pct": pct})
    print(f"{sess}: {len(cands)} move(s) of {MIN_PCT}%+ at source A: " +
          ", ".join(f"{c['ticker']} {c['pct']:+.1f}%" for c in cands))

    confirmed = []
    for c in sorted(cands, key=lambda c: -abs(c["pct"])):
        b = source_b(c["ticker"])
        if not b:
            print(f"  {c['ticker']}: no second-source data, skipped")
            continue
        if abs(b["price"] / c["price"] - 1) > PRICE_TOL or abs(b["pct"] - c["pct"]) > PCT_TOL:
            print(f"  {c['ticker']}: sources disagree (A {c['price']:.2f} {c['pct']:+.1f}% vs "
                  f"B {b['price']:.2f} {b['pct']:+.1f}%), skipped")
            continue
        confirmed.append(c)
    if not confirmed:
        print("No confirmed breaking move.")
        return
    c = confirmed[0]
    why = earnings_today(now, sess).get(c["ticker"])
    ep, cap, meta = build(c, sess, why, now, state_path)
    json.dump(meta, open(os.path.join(out, "meta.json"), "w"), indent=1)
    json.dump(ep, open(os.path.join(out, "episode.json"), "w"), ensure_ascii=False, indent=1)
    open(os.path.join(out, "caption.txt"), "w", encoding="utf-8").write(cap)
    json.dump({"ticker": c["ticker"], "pct": round(c["pct"], 2), "price": c["price"], "session": sess,
               "et_date": today, "at": now.isoformat(), "kind": "breaking", "hook_style": meta["hook_style"]},
              open(os.path.join(out, "post.json"), "w"))
    print(f"BREAKING: {c['ticker']} {c['pct']:+.1f}% at ${c['price']:.2f} (confirmed at both sources)")


if __name__ == "__main__":
    main()
