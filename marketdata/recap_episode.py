#!/usr/bin/env python3
"""Builds the daily market recap episode (stockstyle/stock_auto.py 'recap') for the last finished US session.
Index closes: FRED (official), cross-checked against Alpaca daily bars of SPY / QQQ / DIA (same direction, close).
If FRED hasn't published the session yet, the cards show those three funds instead, labeled as funds.
Tech movers: Alpaca SIP daily closes of the companies in stockstyle/companies.json, each re-checked against
Finnhub's quote (close within 0.1%) when a Finnhub key is set; a stock the two disagree on is left out.
Writes nothing (exit 0) when the data can't be confirmed, so nothing gets posted.
Usage: recap_episode.py OUT/episode.json"""
import datetime as dt, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stockdata as D

def pct(a, b): return (b / a - 1) * 100

def main(out):
    if not D.have_keys() and not D.FIX:
        print("No Alpaca key (ALPACA_KEY_ID / ALPACA_SECRET_KEY); no recap today."); return
    now = dt.datetime.fromisoformat(os.environ["MD_NOW"]) if os.environ.get("MD_NOW") else dt.datetime.now(dt.timezone.utc)
    comp = json.load(open(os.path.join(HERE, "..", "stockstyle", "companies.json")))
    tickers = [t for t in comp if not t.startswith("_")]
    funds = {"S&P 500": "SPY", "Nasdaq": "QQQ", "Dow": "DIA"}
    daily = D.daily_closes(tickers + list(funds.values()), now)
    spy = daily.get("SPY") or []
    if len(spy) < 2: print("No fund data from Alpaca; no recap."); return
    sess = spy[-1][0]
    fred = D.index_closes(); indexes = []; fund_mode = False
    for name, f in funds.items():
        rows = fred.get(name) or []; fr = daily.get(f) or []
        if len(fr) < 2 or fr[-1][0] != sess: print(f"{f}: no bar for {sess}"); return
        fp = pct(fr[-2][1], fr[-1][1])
        if len(rows) >= 2 and rows[-1][0] == sess:
            ip = pct(rows[-2][1], rows[-1][1])
            if (abs(ip) > 0.15 or abs(fp) > 0.15) and ((ip >= 0) != (fp >= 0) or abs(ip - fp) > 1.0):
                print(f"{name}: FRED {ip:+.2f}% and {f} {fp:+.2f}% disagree; no recap."); return
            indexes.append({"name": name, "close": rows[-1][1], "pct": round(ip, 2)})
        else:
            fund_mode = True; indexes.append({"name": name, "label": f, "fund": True, "close": fr[-1][1], "pct": round(fp, 2)})
    if fund_mode:   # all three from funds, never a mix
        indexes = [{"name": n, "label": f, "fund": True, "close": daily[f][-1][1], "pct": round(pct(daily[f][-2][1], daily[f][-1][1]), 2)} for n, f in funds.items()]
    movers = []
    for t in tickers:
        r = daily.get(t) or []
        if len(r) < 2 or r[-1][0] != sess: continue
        p = pct(r[-2][1], r[-1][1])
        if abs(p) < 1.0: continue
        q = D.finnhub_quote(t) if os.environ.get("FINNHUB_KEY") or D.FIX else None
        if q is not None and abs(q["close"] / r[-1][1] - 1) > 0.001:
            print(f"  {t}: Alpaca {r[-1][1]} vs Finnhub {q['close']} disagree; left out"); continue
        movers.append({"ticker": t, "pct": round(p, 2), "close": r[-1][1]})
    ups = sorted([m for m in movers if m["pct"] > 0], key=lambda m: -m["pct"])[:2]
    downs = sorted([m for m in movers if m["pct"] < 0], key=lambda m: m["pct"])[:2]
    pick = ups + downs
    if not pick: print("No tech stock moved 1% or more; recap without movers is skipped."); return
    nas = next(i for i in indexes if i["name"] == "Nasdaq")
    opp = [m for m in pick if (m["pct"] >= 0) != (nas["pct"] >= 0) and abs(m["pct"]) >= 3]
    d = dt.date.fromisoformat(sess)
    ep = {"type": "recap", "day": d.strftime("%A"), "date": f"{d.strftime('%b')} {d.day}, {d.year}", "indexes": indexes,
          "movers": pick, "focus": max(pick, key=lambda m: abs(m["pct"]))["ticker"],
          "source": ("Index closes: FRED (SP500, NASDAQCOM, DJIA), checked against SPY/QQQ/DIA" if not fund_mode else "Fund closes: SPY/QQQ/DIA") +
                    "; stock closes: Alpaca SIP daily bars" + (", checked against Finnhub quotes" if os.environ.get("FINNHUB_KEY") else "") + f"; session {sess}."}
    if opp: ep["hook_stock"] = max(opp, key=lambda m: abs(m["pct"]))
    sp = fred.get("S&P 500") or []
    if d.weekday() == 4 and not fund_mode and len(sp) >= 6 and sp[-1][0] == sess:
        ep["week"] = {"name": "S&P 500", "pct": round(pct(sp[-6][1], sp[-1][1]), 2)}
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(ep, open(out, "w"), indent=1); print(json.dumps(ep, indent=1))

if __name__ == "__main__":
    main(sys.argv[1])
