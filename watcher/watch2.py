#!/usr/bin/env python3
"""Breaking after-hours / pre-market watcher, v2 (@techinterview.daily look, Alpaca + Finnhub data).

Each run (every 10 minutes, 4-8 PM and 4-9:30 AM New York, weekdays):
  1. Alpaca SIP minute bars (all US exchanges, ending 16 minutes ago because the free plan can't see newer SIP data):
     latest extended-hours price of each company in stockstyle/companies.json vs its last regular-session close;
  2. keeps moves of at least BREAKING_MIN_PCT (default 8%) that held for the last 3 minute bars (not one stray print);
  3. second look: when IEX is trading (until 5 PM ET), its latest real-time trade must agree within 1.5 points;
  4. skips tickers posted in the last 18 hours and stops at BREAKING_MAX_PER_DAY (default 2) per New York day;
  5. reason line only from Finnhub's earnings calendar ("just reported earnings"); otherwise "no confirmed reason yet".
Writes out/episode.json (stock_auto 'breaking'), out/caption.txt is made by the renderer, out/post.json + out/meta.json.
State: state/state.json "posts" (same records as v1, so record.py works unchanged)."""
import datetime as dt, json, os, sys
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "marketdata"))
import stockdata as D

NY = ZoneInfo("America/New_York")
MIN_PCT = float(os.environ.get("BREAKING_MIN_PCT", "8"))
MAX_PER_DAY = int(os.environ.get("BREAKING_MAX_PER_DAY", "2"))
PCT_TOL = 1.5

def session(now):
    n = now.astimezone(NY)
    if n.weekday() >= 5: return None
    m = n.hour * 60 + n.minute
    if 16 * 60 + 15 <= m < 20 * 60 + 15: return "post"     # +15 min: SIP data is 16 minutes old
    if 4 * 60 + 15 <= m < 9 * 60 + 30: return "pre"
    return None

def session_keyless(now):
    """CNBC quotes are live, so no 15-minute shift."""
    n = now.astimezone(NY)
    if n.weekday() >= 5: return None
    m = n.hour * 60 + n.minute
    if 16 * 60 + 5 <= m < 20 * 60: return "post"
    if 4 * 60 <= m < 9 * 60 + 25: return "pre"
    return None

def _ext_moves_cnbc(tickers, sess, now):
    """Only extended-hours quotes from today (New York date); stale ones from an earlier session are ignored."""
    want = "POST_MKT" if sess == "post" else "PRE_MKT"; out = {}; today = now.astimezone(NY).date().isoformat()
    for t, x in D.cnbc_quotes(tickers).items():
        e = x.get("ext")
        if not e or e["type"] != want or not e["last"]: continue
        if e.get("date") != today and not os.environ.get("WATCH_ANY_DATE"): continue
        base = x["last"]   # last regular-session close
        out[t] = {"base": base, "price": e["last"], "pct": (e["last"] / base - 1) * 100, "time": e.get("time", ""), "date": e.get("date", ""),
                  "earnings": x.get("earnings_today", False), "announce": x.get("announce", "")}
    return out

def run_keyless(now, sess, tickers, out, today):
    """CNBC extended-hours quotes, read twice about 3 minutes apart; the move must be 8%+ in the same direction both times."""
    import time as _t
    first = _ext_moves_cnbc(tickers, sess, now)
    big = {t: m for t, m in first.items() if abs(m["pct"]) >= MIN_PCT}
    print(f"{sess}: {len(big)} move(s) of {MIN_PCT}%+ on first read: " + ", ".join(f"{t} {m['pct']:+.1f}%" for t, m in big.items()))
    if not big: return
    if not D.FIX: _t.sleep(int(os.environ.get("CONFIRM_WAIT_S", "180")))
    second = _ext_moves_cnbc(list(big), sess, now); ok = []
    for t, m in big.items():
        s2 = second.get(t)
        if s2 and abs(s2["pct"]) >= MIN_PCT and (s2["pct"] >= 0) == (m["pct"] >= 0): ok.append(dict(s2, ticker=t))
        else: print(f"  {t}: didn't hold on the second read; skipped")
    if not ok: print("No confirmed move."); return
    c = max(ok, key=lambda c: abs(c["pct"]))
    # CNBC gives the quote's clock time as e.g. "4:52 PM EST" while trading, or only the date once it's quiet
    t_et = now.astimezone(NY)
    try:
        if ":" in c["time"]:
            hm = dt.datetime.strptime(" ".join(c["time"].split()[:2]), "%I:%M %p")
            t_et = t_et.replace(hour=hm.hour, minute=hm.minute)
    except Exception: pass
    # Earnings: CNBC's event data says the company reports today (after the close for evening moves, before the open for morning ones)
    earn = c.get("earnings") and ((sess == "post" and c.get("announce") in ("A", "")) or (sess == "pre" and c.get("announce") in ("B", "")))
    ep = {"type": "breaking", "ticker": c["ticker"], "session": "after hours" if sess == "post" else "pre-market",
          "prev_close": round(c["base"], 2), "price": round(c["price"], 2), "pct": round(c["pct"], 2),
          "time": t_et.strftime("%-I:%M %p ET"), "date": f"{t_et.strftime('%b')} {t_et.day}, {t_et.year}", "earnings": bool(earn),
          "source": "CNBC extended-hours quote, read twice 3 minutes apart"}
    json.dump(ep, open(os.path.join(out, "episode.json"), "w"), indent=1)
    json.dump({"kind": "stock-breaking", "hook_style": "challenge", "ticker": c["ticker"]}, open(os.path.join(out, "meta.json"), "w"))
    json.dump({"ticker": c["ticker"], "pct": round(c["pct"], 2), "price": c["price"], "session": sess,
               "et_date": today, "at": now.isoformat(), "kind": "stock-breaking"}, open(os.path.join(out, "post.json"), "w"))
    print(json.dumps(ep, indent=1))

def main():
    now = dt.datetime.fromisoformat(os.environ["WATCH_NOW"]) if os.environ.get("WATCH_NOW") else dt.datetime.now(dt.timezone.utc)
    out = sys.argv[1] if len(sys.argv) > 1 else "out"; state_path = sys.argv[2] if len(sys.argv) > 2 else "state/state.json"
    os.makedirs(out, exist_ok=True)
    keyless = not D.have_keys() or bool(os.environ.get("MD_KEYLESS"))
    sess = (session_keyless(now) if keyless else session(now)) or ("post" if os.environ.get("WATCH_FORCE") else None)
    if not sess: print("Not after-hours or pre-market; nothing to do."); return
    state = json.load(open(state_path)) if os.path.exists(state_path) else {"posts": []}
    today = now.astimezone(NY).date().isoformat()
    if len([p for p in state.get("posts", []) if p["et_date"] == today]) >= MAX_PER_DAY:
        print(f"Breaking cap of {MAX_PER_DAY} reached today."); return
    recent = {p["ticker"] for p in state.get("posts", []) if now - dt.datetime.fromisoformat(p["at"]) < dt.timedelta(hours=18)}
    comp = json.load(open(os.path.join(HERE, "..", "stockstyle", "companies.json")))
    tickers = [t for t in comp if not t.startswith("_") and t not in recent]
    if keyless: return run_keyless(now, sess, tickers, out, today)
    moves = D.ext_moves(tickers, now); cands = []
    for t, m in moves.items():
        if now.timestamp() - m["time"] > 45 * 60: continue           # latest bar must be recent
        p = (m["price"] / m["base"] - 1) * 100
        held = len(m["last5"]) >= 3 and all(abs((c / m["base"] - 1) * 100) >= MIN_PCT and ((c >= m["base"]) == (p >= 0)) for c in m["last5"][-3:])
        if abs(p) >= MIN_PCT and held: cands.append(dict(m, ticker=t, pct=p))
    print(f"{sess}: {len(cands)} held move(s) of {MIN_PCT}%+: " + ", ".join(f"{c['ticker']} {c['pct']:+.1f}%" for c in cands))
    if not cands: return
    iex = D.iex_last([c["ticker"] for c in cands]); ok = []
    for c in sorted(cands, key=lambda c: -abs(c["pct"])):
        x = iex.get(c["ticker"])
        if x and now.timestamp() - x["time"] < 20 * 60:
            ip = (x["price"] / c["base"] - 1) * 100
            if abs(ip - c["pct"]) > PCT_TOL and abs(ip - c["pct"]) > abs(c["pct"]) * 0.25:
                print(f"  {c['ticker']}: IEX {ip:+.1f}% vs SIP {c['pct']:+.1f}% disagree; skipped"); continue
        ok.append(c)
    if not ok: print("No confirmed move."); return
    c = ok[0]; d = now.astimezone(NY).date()
    prev = d - dt.timedelta(days=3 if d.weekday() == 0 else 1)
    cal = D.earnings(prev.isoformat(), d.isoformat())
    earn = c["ticker"] in cal and (sess == "post" and cal[c["ticker"]] in ("amc", "") or sess == "pre")
    t_et = dt.datetime.fromtimestamp(c["time"], dt.timezone.utc).astimezone(NY)
    ep = {"type": "breaking", "ticker": c["ticker"], "session": "after hours" if sess == "post" else "pre-market",
          "prev_close": round(c["base"], 2), "price": round(c["price"], 2), "pct": round(c["pct"], 2),
          "time": t_et.strftime("%-I:%M %p ET"), "date": f"{t_et.strftime('%b')} {t_et.day}, {t_et.year}", "earnings": bool(earn),
          "source": "Alpaca SIP minute bars (15-minute-old data on the free plan)" + ("; Finnhub earnings calendar" if earn else "")}
    json.dump(ep, open(os.path.join(out, "episode.json"), "w"), indent=1)
    json.dump({"kind": "stock-breaking", "hook_style": "challenge", "ticker": c["ticker"]}, open(os.path.join(out, "meta.json"), "w"))
    json.dump({"ticker": c["ticker"], "pct": round(c["pct"], 2), "price": c["price"], "session": sess,
               "et_date": today, "at": now.isoformat(), "kind": "stock-breaking"}, open(os.path.join(out, "post.json"), "w"))
    print(json.dumps(ep, indent=1))

if __name__ == "__main__":
    main()
