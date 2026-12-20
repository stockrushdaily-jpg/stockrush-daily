"""Market data that works from GitHub's runners (Yahoo, Nasdaq.com and Stooq refuse or time out there).

Sources (both free; keys are repository secrets):
  Alpaca Market Data (ALPACA_KEY_ID + ALPACA_SECRET_KEY, free "Basic" plan with a free paper-trading account):
      daily bars and 1-minute bars from the consolidated SIP feed (all US exchanges, after-hours trades included
      in minute bars). The free plan only serves SIP data that is at least 15 minutes old, so every query ends
      16 minutes ago. Real-time IEX trades are used as a second look when IEX is open (until 5 PM ET).
  Finnhub (FINNHUB_KEY, free key): regular-session quote (second source for closes) and the earnings calendar.
  FRED (St. Louis Fed, no key): official daily closes of the S&P 500, Nasdaq Composite and Dow.

Set MD_FIXTURES=dir to answer from saved JSON/CSV files instead of the network (tests)."""
import csv, datetime as dt, io, json, os, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
FIX = os.environ.get("MD_FIXTURES")
ALPACA = "https://data.alpaca.markets"
UA = "stock-reels/2.0"

def have_keys():
    return bool(os.environ.get("ALPACA_KEY_ID") and os.environ.get("ALPACA_SECRET_KEY"))

def _get(url, headers=None, fixture=None, raw=False, tries=3):
    if FIX:
        p = os.path.join(FIX, fixture or "")
        if not fixture or not os.path.exists(p): return None
        txt = open(p).read(); return txt if raw else json.loads(txt)
    h = {"User-Agent": UA, "Accept": "application/json,text/csv"}; h.update(headers or {})
    err = None
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=25) as r:
                txt = r.read().decode("utf-8", "replace")
                return txt if raw else json.loads(txt)
        except Exception as e:
            err = e; time.sleep(1.5 * (i + 1))
    print(f"  fetch failed: {url.split('?')[0]}: {err}")
    return None

def _alp(path, params, fixture):
    h = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", ""), "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "")}
    out, token = {}, None
    for _ in range(20):
        q = dict(params, **({"page_token": token} if token else {}))
        j = _get(f"{ALPACA}{path}?{urllib.parse.urlencode(q)}", h, fixture)
        if not j: break
        for sym, rows in (j.get("bars") or {}).items(): out.setdefault(sym, []).extend(rows)
        token = j.get("next_page_token")
        if not token or FIX: break
    return out

def _iso(t): return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# ---------- daily closes (recap) ----------
def daily_closes(tickers, now):
    """{ticker: [(date, close), ...]} for the last few sessions, SIP feed, ending 16 minutes ago."""
    end = now - dt.timedelta(minutes=16); start = now - dt.timedelta(days=10)
    bars = _alp("/v2/stocks/bars", {"symbols": ",".join(tickers), "timeframe": "1Day", "start": _iso(start), "end": _iso(end),
                                    "feed": "sip", "adjustment": "split", "limit": 10000}, "alpaca_daily.json")
    return {s: [(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(NY).date().isoformat(), float(b["c"])) for b in rows]
            for s, rows in bars.items()}

def finnhub_quote(t):
    k = os.environ.get("FINNHUB_KEY")
    if not k and not FIX: return None
    j = _get(f"https://finnhub.io/api/v1/quote?symbol={urllib.parse.quote(t)}&token={k}", fixture=f"finnhub_{t}.json")
    if not j or not j.get("c"): return None
    return {"close": float(j["c"]), "prev": float(j["pc"]), "pct": float(j["dp"]), "t": int(j.get("t") or 0)}

def index_closes():
    """FRED: {name: [(date, close), ...]} for S&P 500, Nasdaq Composite, Dow (no key)."""
    ids = {"S&P 500": "SP500", "Nasdaq": "NASDAQCOM", "Dow": "DJIA"}; out = {}
    cosd = (dt.date.today() - dt.timedelta(days=14)).isoformat()
    for name, sid in ids.items():
        txt = _get(f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={cosd}", fixture=f"fred_{sid}.csv", raw=True)
        rows = []
        for r in csv.reader(io.StringIO(txt or "")):
            if len(r) == 2 and r[0][:2] == "20" and r[1] not in ("", "."):
                rows.append((r[0], float(r[1])))
        out[name] = rows
    return out

# ---------- extended hours (breaking) ----------
def ext_moves(tickers, now):
    """Latest extended-hours price vs the last regular close, from SIP minute bars ending 16 minutes ago.
    Returns {ticker: {"base", "price", "time" (epoch), "bars_beyond" (minute bars past the threshold, set later)}}."""
    end = now - dt.timedelta(minutes=16); start = end - dt.timedelta(hours=20)
    bars = _alp("/v2/stocks/bars", {"symbols": ",".join(tickers), "timeframe": "1Min", "start": _iso(start), "end": _iso(end),
                                    "feed": "sip", "adjustment": "split", "limit": 10000}, "alpaca_min.json")
    out = {}
    for s, rows in bars.items():
        pts = [(dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")), float(b["c"])) for b in rows]
        if not pts: continue
        reg = [(t, c) for t, c in pts if 9 * 60 + 30 <= t.astimezone(NY).hour * 60 + t.astimezone(NY).minute < 16 * 60]
        if not reg: continue
        base = reg[-1][1]; after = [(t, c) for t, c in pts if t > reg[-1][0]]
        if not after: continue
        out[s] = {"base": base, "price": after[-1][1], "time": after[-1][0].timestamp(), "last5": [c for _, c in after[-5:]]}
    return out

def iex_last(tickers):
    h = {"APCA-API-KEY-ID": os.environ.get("ALPACA_KEY_ID", ""), "APCA-API-SECRET-KEY": os.environ.get("ALPACA_SECRET_KEY", "")}
    j = _get(f"{ALPACA}/v2/stocks/trades/latest?{urllib.parse.urlencode({'symbols': ','.join(tickers), 'feed': 'iex'})}", h, "alpaca_iex.json")
    out = {}
    for s, tr in ((j or {}).get("trades") or {}).items():
        try: out[s] = {"price": float(tr["p"]), "time": dt.datetime.fromisoformat(tr["t"][:26].rstrip("Z") + "+00:00").timestamp()}
        except Exception: pass
    return out

def earnings(day_from, day_to):
    """{ticker: 'amc'|'bmo'|''} from Finnhub's earnings calendar."""
    k = os.environ.get("FINNHUB_KEY")
    if not k and not FIX: return {}
    j = _get(f"https://finnhub.io/api/v1/calendar/earnings?from={day_from}&to={day_to}&token={k}", fixture="finnhub_earnings.json")
    return {r["symbol"].upper(): (r.get("hour") or "") for r in ((j or {}).get("earningsCalendar") or []) if r.get("symbol")}

# ---------- keyless: CNBC quote service (works from GitHub's runners; checked Dec 20, 2026) ----------
CNBC = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol"
CNBC_INDEX = {"S&P 500": ".SPX", "Nasdaq": ".IXIC", "Dow": ".DJI"}
def _num(s):
    try: return float(str(s).replace(",", "").replace("%", "").replace("+", "").strip())
    except Exception: return None

def cnbc_quotes(symbols):
    """{symbol: {"last", "prev", "pct", "date" (YYYY-MM-DD of the last regular trade), "ext": {"last","pct","type","time"} or None, "raw"}}."""
    out = {}
    for i in range(0, len(symbols), 40):
        chunk = symbols[i:i + 40]
        url = f"{CNBC}?" + urllib.parse.urlencode({"symbols": "|".join(chunk), "requestMethod": "itv", "noform": 1, "partnerId": 2,
                                                  "fund": 1, "exthrs": 1, "output": "json", "events": 1})
        j = _get(url, fixture=f"cnbc_{i // 40}.json")
        qs = (((j or {}).get("FormattedQuoteResult") or {}).get("FormattedQuote")) or []
        if isinstance(qs, dict): qs = [qs]
        for q in qs:
            s = q.get("symbol"); last, prev = _num(q.get("last")), _num(q.get("previous_day_closing"))
            if not s or not last or not prev: continue
            e = q.get("ExtendedMktQuote") or {}
            ext = None
            if _num(e.get("last")) and e.get("type") in ("POST_MKT", "PRE_MKT"):
                ext = {"last": _num(e["last"]), "pct": _num(e.get("change_pct")), "type": e["type"],
                       "date": str(e.get("last_time", ""))[:10], "time": str(e.get("last_timedate", ""))}
            ev = q.get("EventData") or {}
            out[s] = {"last": last, "prev": prev, "pct": _num(q.get("change_pct")), "date": str(q.get("last_time", ""))[:10], "ext": ext,
                      "earnings_today": str(ev.get("next_earnings_date_today", "")).upper() == "Y", "announce": ev.get("announce_time", ""), "raw": q}
    return out

def google_price(t, exch):
    """Second look for a regular close: Google Finance quote page (keyless). None if it can't be read."""
    txt = _get(f"https://www.google.com/finance/quote/{t}:{exch}", fixture=f"google_{t}.html", raw=True) or ""
    import re
    m = re.search(r'class="YMlKec fxKbKc">\$?([0-9][0-9,]*\.?[0-9]*)<', txt) or re.search(r'data-last-price="([0-9.]+)"', txt)
    return _num(m.group(1)) if m else None
