"""Free, keyless market data with a second-source check.

Primary:  Yahoo Finance chart API (query1.finance.yahoo.com/v8/finance/chart), daily closes.
Second:   Stooq daily CSV (stooq.com), falling back to Nasdaq.com's public quote API (api.nasdaq.com).
A figure is used only when the second source has the same trading day and agrees:
close within 0.1% and day change within 0.05 percentage points.

For offline tests set RECAP_FIXTURE=/path/fixture.json with {"primary": {key: {date: close}}, "second": {...}}.
Keys look like "idx:SPX" or "stk:MU".
"""
import csv, io, json, os, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Accept": "application/json,text/csv,*/*"}
INDEXES = {  # key: (display, yahoo, stooq, nasdaq)
    "SPX": ("S&P 500", "^GSPC", "^spx", "SPX"),
    "COMP": ("NASDAQ", "^IXIC", "^ndq", "COMP"),
    "DJI": ("DOW", "^DJI", "^dji", "INDU"),
}
CLOSE_TOL = 0.001   # 0.1 %
PCT_TOL = 0.05      # percentage points
_FIX = json.load(open(os.environ["RECAP_FIXTURE"])) if os.environ.get("RECAP_FIXTURE") else None

def _get(url, tries=3, timeout=20):
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # network or HTTP error: retry with backoff
            err = e; time.sleep(1.5 * (i + 1))
    raise RuntimeError(f"fetch failed: {url.split('?')[0]}: {err}")

# ---------- primary ----------
def yahoo_history(symbol):
    j = None; err = None
    for host in ("query1", "query2"):  # GitHub's runners often get 429 from one host and not the other
        try:
            url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1mo&interval=1d"
            j = json.loads(_get(url, tries=2))["chart"]["result"][0]; break
        except Exception as e:
            err = e
    if j is None: raise RuntimeError(f"yahoo: {err}")
    off = j["meta"].get("gmtoffset", -18000)
    closes = j["indicators"]["quote"][0]["close"]
    out = {}
    for ts, c in zip(j["timestamp"], closes):
        if c is not None:
            out[datetime.fromtimestamp(ts + off, timezone.utc).strftime("%Y-%m-%d")] = float(c)
    return out

# ---------- second sources ----------
def stooq_history(symbol, start, end):
    url = f"https://stooq.com/q/d/l/?s={urllib.parse.quote(symbol)}&i=d&d1={start.replace('-', '')}&d2={end.replace('-', '')}"
    txt = _get(url, tries=2)
    rows = list(csv.DictReader(io.StringIO(txt)))
    out = {r["Date"]: float(r["Close"]) for r in rows if r.get("Date") and r.get("Close") not in (None, "", "N/D")}
    if not out: raise RuntimeError("stooq: no rows")
    return out

def nasdaq_history(symbol, assetclass, start, end):
    url = (f"https://api.nasdaq.com/api/quote/{urllib.parse.quote(symbol)}/historical?assetclass={assetclass}"
           f"&fromdate={start}&todate={end}&limit=30")
    j = json.loads(_get(url, tries=2))
    rows = (((j or {}).get("data") or {}).get("tradesTable") or {}).get("rows") or []
    out = {}
    for r in rows:
        d = datetime.strptime(r["date"], "%m/%d/%Y").strftime("%Y-%m-%d")
        out[d] = float(str(r["close"]).replace("$", "").replace(",", ""))
    if not out: raise RuntimeError("nasdaq: no rows")
    return out

# ---------- unified access ----------
_PRIMARY_NASDAQ = set()  # keys whose primary data came from Nasdaq (Yahoo refused), so the check uses Stooq only

def primary(key):
    if _FIX is not None: return _FIX["primary"][key]
    kind, t = key.split(":")
    try:
        return yahoo_history(INDEXES[t][1] if kind == "idx" else t)
    except Exception:
        end = datetime.now(timezone.utc).date(); start = end - timedelta(days=40)
        h = nasdaq_history(INDEXES[t][3] if kind == "idx" else t.replace("-", "."), "index" if kind == "idx" else "stocks",
                           start.isoformat(), end.isoformat())
        _PRIMARY_NASDAQ.add(key)
        return h

def second(key, start, end):
    """Returns (history, source_name). Tries Stooq, then Nasdaq."""
    if _FIX is not None:
        if key not in _FIX["second"]: raise RuntimeError("no second-source data")
        return _FIX["second"][key], "fixture-second"
    kind, t = key.split(":")
    errors = []
    try:
        sym = INDEXES[t][2] if kind == "idx" else t.lower().replace(".", "-") + ".us"
        return stooq_history(sym, start, end), "Stooq"
    except Exception as e: errors.append(str(e))
    if key not in _PRIMARY_NASDAQ:
        try:
            sym = INDEXES[t][3] if kind == "idx" else t.replace("-", ".")
            return nasdaq_history(sym, "index" if kind == "idx" else "stocks", start, end), "Nasdaq.com"
        except Exception as e: errors.append(str(e))
    raise RuntimeError("; ".join(errors))

def day_change(hist, day):
    days = sorted(d for d in hist if d <= day)
    if not days or days[-1] != day or len(days) < 2: return None
    c, p = hist[day], hist[days[-2]]
    return {"date": day, "prev_date": days[-2], "close": c, "prev": p, "chg": c - p, "pct": (c / p - 1) * 100}

def verify(key, day):
    """Primary figure for `day`, confirmed by a second source. Returns dict or raises with the reason."""
    h1 = primary(key); a = day_change(h1, day)
    if a is None: raise RuntimeError(f"{key}: primary has no {day} bar")
    start = (datetime.strptime(day, "%Y-%m-%d") - timedelta(days=12)).strftime("%Y-%m-%d")
    h2, src = second(key, start, day); b = day_change(h2, day)
    if b is None: raise RuntimeError(f"{key}: {src} has no {day} bar yet")
    if abs(a["close"] - b["close"]) / a["close"] > CLOSE_TOL or abs(a["pct"] - b["pct"]) > PCT_TOL:
        raise RuntimeError(f"{key}: sources disagree ({a['close']:.2f} {a['pct']:+.2f}% vs {src} {b['close']:.2f} {b['pct']:+.2f}%)")
    a.update({"key": key, "second_source": src, "history": h1, "second_history": h2})
    return a

def latest_trading_day():
    h = primary("idx:SPX"); return max(h)

def scan(tickers, day, workers=8):
    """Primary-only day changes for the universe, used to rank candidates before verifying."""
    def one(t):
        try:
            r = day_change(primary("stk:" + t), day); return (t, r)
        except Exception:
            return (t, None)
    with ThreadPoolExecutor(workers) as ex:
        return {t: r for t, r in ex.map(one, tickers) if r}
