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

def stale(sess, now):
    """The recap covers the previous weekday's session. If the newest data is older (a market holiday), skip,
    so the same day is never recapped twice. MD_ANY_SESSION=1 turns this off for tests."""
    if os.environ.get("MD_ANY_SESSION"): return False
    d = now.astimezone(D.NY).date() - dt.timedelta(days=1)
    while d.weekday() >= 5: d -= dt.timedelta(days=1)
    if sess != d.isoformat():
        print(f"Newest session is {sess}, not {d}; market was closed, no recap."); return True
    return False

def main_keyless(out, now, comp, tickers):
    """No keys: CNBC's quote service for index and stock closes. A stock goes in only if CNBC's own change matches
    last vs previous close, and Google Finance (when readable) agrees on the close within 0.2%."""
    q = D.cnbc_quotes(list(D.CNBC_INDEX.values()) + tickers)
    idx = []
    for name, sym in D.CNBC_INDEX.items():
        x = q.get(sym)
        if not x: print(f"No CNBC quote for {name}; no recap."); return
        if abs(pct(x["prev"], x["last"]) - x["pct"]) > 0.03: print(f"{name}: change doesn't add up; no recap."); return
        idx.append({"name": name, "close": x["last"], "pct": round(pct(x["prev"], x["last"]), 2), "date": x["date"]})
    sess = idx[0]["date"]
    if not sess or any(i["date"] != sess for i in idx): print("Index dates differ; no recap."); return
    if stale(sess, now): return
    nyd = now.astimezone(D.NY)
    if nyd.weekday() < 5 and (nyd.hour, nyd.minute) < (16, 10) and sess == nyd.date().isoformat():
        print("Today's session isn't closed yet; no recap."); return
    movers = []
    for t in tickers:
        x = q.get(t)
        if not x or x["date"] != sess: continue
        p = pct(x["prev"], x["last"])
        if abs(p) < 1.0 or abs(p - x["pct"]) > 0.03: continue
        movers.append({"ticker": t, "pct": round(p, 2), "close": x["last"]})
    movers.sort(key=lambda m: -abs(m["pct"])); checked = []
    exch = {"TSM": "NYSE", "BA": "NYSE", "ORCL": "NYSE", "CRM": "NYSE", "UBER": "NYSE", "SHOP": "NYSE", "SNOW": "NYSE", "PLTR": "NASDAQ",
            "LMT": "NYSE", "RTX": "NYSE", "GE": "NYSE", "ANET": "NYSE", "DELL": "NYSE", "ARM": "NASDAQ", "RKLB": "NASDAQ"}
    for m in movers[:8]:
        g = D.google_price(m["ticker"], exch.get(m["ticker"], "NASDAQ"))
        if g is not None and abs(g / m["close"] - 1) > 0.002:
            print(f"  {m['ticker']}: CNBC {m['close']} vs Google {g}; left out"); continue
        m["google"] = g; checked.append(m)
    ups = [m for m in checked if m["pct"] > 0][:2]; downs = [m for m in checked if m["pct"] < 0][:2]
    pick = sorted(ups, key=lambda m: -m["pct"]) + sorted(downs, key=lambda m: m["pct"])
    if not pick: print("No tech stock moved 1% or more; no recap."); return
    return finish(out, sess, [{k: v for k, v in i.items() if k != "date"} for i in idx], pick,
                  "Index and stock closes: CNBC quotes" + ("; checked against Google Finance" if any(m.get("google") for m in pick) else ""), None)

def finish(out, sess, indexes, pick, source, sp_rows):
    for m in pick: m.pop("google", None)
    nas = next(i for i in indexes if i["name"] == "Nasdaq")
    opp = [m for m in pick if (m["pct"] >= 0) != (nas["pct"] >= 0) and abs(m["pct"]) >= 3]
    d = dt.date.fromisoformat(sess)
    ep = {"type": "recap", "day": d.strftime("%A"), "date": f"{d.strftime('%b')} {d.day}, {d.year}", "indexes": indexes,
          "movers": pick, "focus": max(pick, key=lambda m: abs(m["pct"]))["ticker"], "source": source + f"; session {sess}."}
    if opp: ep["hook_stock"] = max(opp, key=lambda m: abs(m["pct"]))
    if sp_rows and d.weekday() == 4 and len(sp_rows) >= 6 and sp_rows[-1][0] == sess:
        ep["week"] = {"name": "S&P 500", "pct": round(pct(sp_rows[-6][1], sp_rows[-1][1]), 2)}
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    json.dump(ep, open(out, "w"), indent=1); print(json.dumps(ep, indent=1)); return ep

def main(out):
    now = dt.datetime.fromisoformat(os.environ["MD_NOW"]) if os.environ.get("MD_NOW") else dt.datetime.now(dt.timezone.utc)
    comp = json.load(open(os.path.join(HERE, "..", "stockstyle", "companies.json")))
    tickers = [t for t in comp if not t.startswith("_")]
    if not D.have_keys() or os.environ.get("MD_KEYLESS"):
        return main_keyless(out, now, comp, tickers)
    funds = {"S&P 500": "SPY", "Nasdaq": "QQQ", "Dow": "DIA"}
    daily = D.daily_closes(tickers + list(funds.values()), now)
    spy = daily.get("SPY") or []
    if len(spy) < 2: print("No fund data from Alpaca; no recap."); return
    sess = spy[-1][0]
    if stale(sess, now): return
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
