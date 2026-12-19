#!/usr/bin/env python3
"""Make a "ranked" Reel draft: a list of stocks ranked by their 2026 gain so far, checked at two sources.

Usage: make_ranking.py LIST OUT_DIR      (LIST = ai or mag7)
Writes OUT_DIR/episode.json, caption.txt, data.json. Nothing is posted.
Every number shown must agree between Yahoo and Nasdaq (within 1.5 points); a stock that
can't be checked is left out and the list says so in data.json.
"""
import datetime as dt, json, os, sys, urllib.parse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pipeline"))
import market_data as md  # _get with retries and a browser user agent

LISTS = {
    "ai": {"title": "AI STOCKS", "say": "A.I. stocks", "cap": "AI stocks",
           "tickers": {"NVDA": "Nvidia", "AVGO": "Broadcom", "AMD": "AMD", "PLTR": "Palantir", "MSFT": "Microsoft",
                       "GOOGL": "Alphabet", "META": "Meta", "TSM": "TSMC"}},
    "mag7": {"title": "MAGNIFICENT 7", "say": "the Magnificent Seven", "cap": "Magnificent 7",
             "tickers": {"AAPL": "Apple", "MSFT": "Microsoft", "NVDA": "Nvidia", "AMZN": "Amazon", "GOOGL": "Alphabet",
                         "META": "Meta", "TSLA": "Tesla"}},
}
YEAR_START = "2025-12-31"   # gain is measured from the last close of 2025


def yahoo(sym):
    p1 = int(dt.datetime(2025, 12, 24, tzinfo=dt.timezone.utc).timestamp())
    p2 = int(dt.datetime.now(dt.timezone.utc).timestamp())
    err = None
    for host in ("query1", "query2"):
        try:
            j = json.loads(md._get(f"https://{host}.finance.yahoo.com/v8/finance/chart/{sym}?period1={p1}&period2={p2}&interval=1d", tries=2))
            break
        except Exception as e:
            err = e
    else:
        raise RuntimeError(f"yahoo: {err}")
    r = j["chart"]["result"][0]; q = r["indicators"]["quote"][0]["close"]; off = r["meta"].get("gmtoffset", -18000)
    return {dt.datetime.fromtimestamp(ts + off, dt.timezone.utc).strftime("%Y-%m-%d"): c
            for ts, c in zip(r["timestamp"], q) if c is not None}


def stooq(sym, end):
    return md.stooq_history(sym.lower() + ".us", "2025-12-24", end)


def nasdaq(sym, end):
    url = (f"https://api.nasdaq.com/api/quote/{sym}/historical?assetclass=stocks"
           f"&fromdate=2025-12-24&todate={end}&limit=400")
    rows = (((json.loads(md._get(url, tries=2)) or {}).get("data") or {}).get("tradesTable") or {}).get("rows") or []
    return {dt.datetime.strptime(x["date"], "%m/%d/%Y").strftime("%Y-%m-%d"): float(str(x["close"]).replace("$", "").replace(",", ""))
            for x in rows}


def base_and_last(h):
    days = sorted(h); before = [d for d in days if d <= YEAR_START]
    if not before: raise RuntimeError("no 2025 close")
    return h[before[-1]], days[-1], h[days[-1]]


def say_pct(p):
    return f"{'up' if p >= 0 else 'down'} {abs(p):.0f} percent"


def main():
    which, out = sys.argv[1], sys.argv[2]
    L = LISTS[which]; os.makedirs(out, exist_ok=True)
    rows, skipped = [], []
    end = dt.date.today().isoformat()
    for t, name in L["tickers"].items():
        got, errs = [], []
        for src, fn in (("Yahoo", lambda: yahoo(t)), ("Nasdaq", lambda: nasdaq(t, end)), ("Stooq", lambda: stooq(t, end))):
            try:
                b, d, l = base_and_last(fn()); got.append((src, d, l, (l / b - 1) * 100))
            except Exception as e:
                errs.append(f"{src}: {str(e)[:80]}")
            if len(got) == 2: break
        if len(got) < 2:
            skipped.append({"ticker": t, "why": "; ".join(errs)}); continue
        (s1, d1, l1, p1), (s2, d2, l2, p2) = got
        if d1 != d2 or abs(p1 - p2) > 1.5:
            skipped.append({"ticker": t, "why": f"{s1} {d1} {p1:.1f}% vs {s2} {d2} {p2:.1f}%"}); continue
        rows.append({"ticker": t, "name": name, "pct": round(p1, 1), "price": round(l1, 2), "asof": d1, "checked": f"{s1}+{s2}"})
    if len(rows) < 5:
        sys.exit(f"Only {len(rows)} stocks could be checked; not making the Reel. {skipped}")
    rows.sort(key=lambda r: r["pct"], reverse=True)
    asof = dt.date.fromisoformat(rows[0]["asof"])
    top5 = rows[:5]; n1 = top5[0]; rest = list(reversed(top5[1:]))   # show #5 -> #2, then reveal #1
    pc = lambda p: f"{p:+.0f}%" if abs(p) >= 10 else f"{p:+.1f}%"
    asof_s = asof.strftime("%b %-d")
    ep = {
        "voice": "am_puck", "header": "RANKED", "header_right": f"2026 SO FAR · {asof_s.upper()}", "loop": True,
        "ticker": [[r["ticker"], f"${r['price']:,.2f}", pc(r["pct"])] for r in rows],
        "scenes": [
            {"type": "hook", "top": f"{L['title']} · RANKED", "big": "WHO WON 2026?", "accent": "gold",
             "pill": f"Top 5 of {len(rows)} · by 2026 gain", "pill_up": True, "bg": "gold", "emoji": ["🏆", "🤖", "📈"],
             "lines": [[f"I ranked {L['say']} by how much they gained in 2026. Number one surprised me.",
                        f"{L['cap']} ranked by 2026 gain", 1.12]]},
            {"type": "indices", "title": "#5 TO #2", "bg": "blue",
             "rows": [[f"#{5 - i} {r['ticker']}", f"${r['price']:,.2f}", pc(r["pct"])] for i, r in enumerate(rest)],
             "lines": [[f"Number {5 - i}, {r['name']}, {say_pct(r['pct'])}.", f"#{5 - i} {r['name']} {pc(r['pct'])}", 1.15]
                       for i, r in enumerate(rest)]},
            {"type": "mover", "tag": "#1 IN 2026", "ticker": n1["ticker"], "name": n1["name"], "price": f"${n1['price']:,.2f}",
             "pct": pc(n1["pct"]), "up": n1["pct"] >= 0, "accent": "gold", "why": f"Since the last close of 2025",
             "emoji": ["🏆", "🚀", "🤑"],
             "lines": [[f"And number one: {n1['name']}, {say_pct(n1['pct'])} this year.", f"#1 {n1['name']} {pc(n1['pct'])}", 1.1]]},
            {"type": "cta", "q": ["WHO'S YOUR", "#1 FOR", "2027?"], "follow": "FOLLOW FOR MORE RANKINGS", "emoji": ["🤔", "💬", "👇"],
             "lines": [["Who are you ranking number one for 2027? Tell me in the comments.", "Your #1 for 2027? Comment 👇", 1.12],
                       ["Follow for more rankings.", "Follow for more rankings", 1.2]]},
        ],
    }
    lines = [f"{L['cap']} ranked by 2026 gains 🏆 #1 might surprise you 👇",
             f"Best performing {L['cap'].lower()} of 2026 so far (close of {asof_s} vs. last close of 2025):", ""]
    lines += [f"{i + 1}. {r['name']} ({r['ticker']}) {pc(r['pct'])}" for i, r in enumerate(rows)]
    lines += ["", "Who's YOUR #1 for 2027? Drop the ticker below 👇", "Send this to the friend who won't stop talking about AI stocks 📲",
              "", "Prices checked at two sources. Past performance doesn't predict future returns. Not financial advice.", "",
              "#stockstowatch #aistocks #stockmarket #investing #stocks" if which == "ai"
              else "#stockstowatch #magnificent7 #stockmarket #investing #stocks"]
    cap = "\n".join(lines) + "\n"
    json.dump(ep, open(os.path.join(out, "episode.json"), "w"), indent=1)
    open(os.path.join(out, "caption.txt"), "w").write(cap)
    json.dump({"list": which, "rows": rows, "skipped": skipped, "base": YEAR_START}, open(os.path.join(out, "data.json"), "w"), indent=1)
    print(cap)


if __name__ == "__main__":
    main()
