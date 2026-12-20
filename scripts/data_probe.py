#!/usr/bin/env python3
"""Checks which keyless market-data sources answer from GitHub's runners. Prints findings; posts nothing."""
import json, re, urllib.request, sys
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "*/*", "Accept-Language": "en-US,en;q=0.9"}
def get(url, h=None):
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, **(h or {}))), timeout=20)
        return r.status, r.read().decode("utf-8", "replace")
    except Exception as e:
        return getattr(e, "code", "ERR"), str(e)[:200]
def show(name, url, parse=None, h=None):
    st, body = get(url, h)
    out = ""
    if st == 200 and parse:
        try: out = parse(body)
        except Exception as e: out = f"parse failed: {e}; head={body[:200]!r}"
    elif st != 200: out = body[:160]
    print(f"[{name}] {st} {out}", flush=True)
show("fred SP500", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2026-12-10", lambda b: b.strip().splitlines()[-3:])
show("fred NASDAQCOM", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM&cosd=2026-12-10", lambda b: b.strip().splitlines()[-3:])
show("fred DJIA", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DJIA&cosd=2026-12-10", lambda b: b.strip().splitlines()[-3:])
def cnbc(b):
    j = json.loads(b); qs = j["FormattedQuoteResult"]["FormattedQuote"]
    return [(q.get("symbol"), q.get("last"), q.get("change_pct"), q.get("previous_day_closing"), q.get("last_time"),
             (q.get("ExtendedMktQuote") or {}).get("last"), (q.get("ExtendedMktQuote") or {}).get("change_pct"), (q.get("ExtendedMktQuote") or {}).get("type")) for q in qs]
show("cnbc quote", "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=MU%7CNVDA%7CCRWD%7C.SPX%7C.IXIC%7C.DJI&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1", cnbc)
def yahoo(b):
    r = json.loads(b)["chart"]["result"][0]; m = r["meta"]; return (m.get("regularMarketPrice"), m.get("chartPreviousClose"), len(r.get("timestamp") or []))
for host in ("query1", "query2"):
    show(f"yahoo {host}", f"https://{host}.finance.yahoo.com/v8/finance/chart/MU?range=5d&interval=1d", yahoo)
show("stooq", "https://stooq.com/q/d/l/?s=mu.us&i=d", lambda b: b.strip().splitlines()[-2:])
show("nasdaq quote", "https://api.nasdaq.com/api/quote/MU/info?assetclass=stocks", lambda b: json.loads(b)["data"]["primaryData"])
show("nasdaq earnings", "https://api.nasdaq.com/api/calendar/earnings?date=2026-12-17", lambda b: [r["symbol"] for r in (json.loads(b)["data"]["rows"] or [])][:30])
show("cboe delayed", "https://cdn.cboe.com/api/global/delayed_quotes/quotes/MU.json", lambda b: {k: json.loads(b)["data"].get(k) for k in ("current_price", "prev_day_close", "price_change_percent", "last_trade_time")})
def gfin(b):
    m = re.search(r'data-last-price="([0-9.]+)"', b); p = re.search(r'data-last-normal-market-timestamp="(\d+)"', b)
    return (m.group(1) if m else None, p.group(1) if p else None, len(b))
show("google finance", "https://www.google.com/finance/quote/MU:NASDAQ", gfin)
show("cnbc earnings page", "https://www.cnbc.com/earnings-calendar/", lambda b: len(b))
