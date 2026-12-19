"""Write the daily recap script (episode JSON) and Instagram caption from verified market data."""
import random, re
from recap.hooks import pick as pick_hook
from datetime import datetime, timedelta
from speech import dec_words, int_words, pct_short, round_points

UP_VERBS = ["soared", "jumped", "rocketed", "popped"]; DOWN_VERBS = ["sank", "tumbled", "dropped", "slid"]
HOOK_UP = ["SOARED", "EXPLODED", "RIPPED"]; HOOK_DOWN = ["CRASHED", "TANKED", "PLUNGED"]

def streak(hist, day):
    """Signed count of consecutive same-direction closes ending at `day` (+3 = three up days)."""
    days = sorted(d for d in hist if d <= day); n = 0; sign = 0
    for i in range(len(days) - 1, 0, -1):
        s = 1 if hist[days[i]] > hist[days[i - 1]] else -1
        if sign == 0: sign = s
        if s != sign: break
        n += 1
    return sign * n, days[len(days) - abs(sign * n):] if n else []

def week_change(hist, day):
    d = datetime.strptime(day, "%Y-%m-%d"); monday = (d - timedelta(days=d.weekday())).strftime("%Y-%m-%d")
    before = [x for x in sorted(hist) if x < monday]
    return (hist[day] / hist[before[-1]] - 1) * 100 if before else None

def next_session_word(day):
    wd = datetime.strptime(day, "%Y-%m-%d").weekday()
    return "Monday" if wd == 4 else "tomorrow"

def fmt_price(x): return f"${x:,.2f}"

def build(day, idx, movers, names):
    """idx: {"SPX"|"COMP"|"DJI": verified}, movers: list of verified dicts (with 'ticker'), ranked by importance."""
    rnd = random.Random(day); dt = datetime.strptime(day, "%Y-%m-%d")
    date_label = dt.strftime("%a %b %-d").upper(); nxt = next_session_word(day)
    spx, comp, dji = idx["SPX"], idx["COMP"], idx["DJI"]
    def nm(m): return names.get(m["ticker"], m["ticker"])
    scenes = []
    # ---- hook: the single biggest verified number, in one of 3 A/B-tested styles ----
    star = max(movers, key=lambda m: abs(m["pct"])) if movers else None
    if not (star and abs(star["pct"]) >= 5): star = None
    style = pick_hook("daily", ["number", "question", "owned"], day)
    if star:
        up = star["pct"] > 0; verb = rnd.choice(UP_VERBS if up else DOWN_VERBS); n_ = nm(star); p_ = pct_short(star["pct"])
        hook = {"number": (f"{n_.upper()} JUST {rnd.choice(HOOK_UP if up else HOOK_DOWN)}", f"{n_} just {verb} {dec_words(star['pct'])} percent today.", f"{n_} just {verb} {p_} today"),
                "question": (f"DID YOU SEE {n_.upper()} TODAY?", f"Did you see what {n_} did today?", f"Did you see {n_} today?"),
                "owned": (f"IF YOU OWNED {n_.upper()} TODAY", f"If you owned {n_} today, you just {'made' if up else 'lost'} {dec_words(star['pct'])} percent.",
                          f"Own {n_}? You just {'made' if up else 'lost'} {p_.lstrip('+-')}")}[style]
        scenes.append({"type": "hook", "top": hook[0], "big": p_, "accent": "gold" if up else "red",
                       "pill": f"{star['ticker']}  ·  {fmt_price(star['close'])}", "pill_up": up,
                       "emoji": ["🤯", "🚀", "💰"] if up else ["😱", "📉", "🧊"], "lines": [[hook[1], hook[2], 1.1]]})
    else:
        up = spx["pct"] > 0; p_ = f"{abs(spx['pct']):.1f}%"
        hook = {"number": ("THE S&P 500 JUST", ("RALLIED " if up else "DROPPED ") + p_, f"The S and P five hundred just {'rallied' if up else 'dropped'} {dec_words(spx['pct'])} percent.",
                           f"S&P 500 just {'rallied' if up else 'dropped'} {p_}"),
                "question": ("DID YOU SEE THE MARKET TODAY?", f"S&P {pct_short(spx['pct'])}", "Did you see the stock market today?", "Did you see the market today?"),
                "owned": ("IF YOU OWN AN S&P 500 FUND", f"{'+' if up else '-'}{p_}", f"If you own an S and P five hundred fund, you just {'made' if up else 'lost'} about {dec_words(spx['pct'])} percent today.",
                          f"Own the S&P 500? {'+' if up else '-'}{p_} today")}[style]
        scenes.append({"type": "hook", "top": hook[0], "big": hook[1], "accent": "gold" if up else "red",
                       "emoji": ["🐂", "🚀", "💰"] if up else ["🐻", "📉", "🧊"], "lines": [[hook[2], hook[3], 1.1]]})
    scenes.append({"type": "timer", "text": ["HERE'S WHAT", "MOVED TODAY"], "emoji": "👇",
                   "lines": [["Here's what moved the market today.", "Here's what moved today", 1.2]]})
    # ---- streak, only when both sources agree on it ----
    s1, sdays = streak(spx["history"], day); s2, _ = streak(spx["second_history"], day)
    if abs(s1) >= 2 and s1 == s2:
        up = s1 > 0; n = abs(s1); color = "green" if up else "red"
        scenes.append({"type": "streak", "up": up, "text": f"{n} {color.upper()} DAYS IN A ROW", "bg": color,
                       "days": [datetime.strptime(x, "%Y-%m-%d").strftime("%a").upper() for x in sdays],
                       "lines": [[f"That's {int_words(n)} {color} days in a row.", f"{n} {color} days in a row", 1.15]]})
    # ---- the big 3 ----
    def updown(x): return "up" if x > 0 else "down"
    pts = round_points(dji["chg"])
    scenes.append({"type": "indices", "bg": "green" if spx["pct"] > 0 else "red",
                   "rows": [["S&P 500", f"{spx['close']:,.2f}", f"{spx['pct']:+.2f}%"], ["NASDAQ", f"{comp['close']:,.2f}", f"{comp['pct']:+.2f}%"],
                            ["DOW", f"{dji['close']:,.2f}", f"{dji['pct']:+.2f}%"]],
                   "lines": [[f"The S and P, {updown(spx['pct'])} {dec_words(spx['pct'])} percent.", f"S&P {pct_short(spx['pct'])}", 1.2],
                             [f"Nasdaq, {updown(comp['pct'])} {dec_words(comp['pct'])}.", f"Nasdaq {pct_short(comp['pct'])}", 1.2],
                             [f"And the Dow? {updown(dji['chg']).capitalize()} {int_words(pts)} points!", f"Dow {'+' if dji['chg'] > 0 else '-'}{pts:,} points", 1.15]]})
    # ---- movers: the star, the best other gainer, the worst loser ----
    cards = []
    if star: cards.append((star, "STOCK OF THE DAY", "gold" if star["pct"] > 0 else "red"))
    gainers = [m for m in movers if m["pct"] > 0 and m is not star]; losers = [m for m in movers if m["pct"] < 0 and m is not star]
    if gainers: cards.append((max(gainers, key=lambda m: m["pct"]), "TOP GAINER", "green"))
    if losers: cards.append((min(losers, key=lambda m: m["pct"]), "BIGGEST LOSER", "red"))
    for m, tag, acc in cards[:3]:
        up = m["pct"] > 0; verb = rnd.choice(UP_VERBS if up else DOWN_VERBS)
        lead = "But " if (not up and any(c[0]["pct"] > 0 for c in cards)) else ""
        if m is star and style == "question":
            spoken = f"It {verb} {dec_words(m['pct'])} percent, to about {int_words(round(m['close']))} dollars."; cap = f"{pct_short(m['pct'])} to {fmt_price(m['close'])}"
        elif m is star:
            spoken = f"It closed at about {int_words(round(m['close']))} dollars a share."; cap = f"Closed at {fmt_price(m['close'])}"
        else:
            spoken = f"{lead}{nm(m)} {verb} {dec_words(m['pct'])} percent."; cap = f"{lead}{nm(m)} {verb} {pct_short(m['pct'])}"
        scenes.append({"type": "mover", "tag": tag, "ticker": m["ticker"], "name": nm(m), "price": fmt_price(m["close"]),
                       "pct": pct_short(m["pct"]), "up": up, "accent": acc,
                       "why": ("Biggest gain" if up else "Biggest drop") + " of the big stocks we track",
                       "emoji": ["🚀", "📈", "💰"] if up else ["📉", "😬", "🧊"],
                       "lines": [[spoken, cap, 1.15]]})
    # ---- comment question + follow ----
    if star:
        q = ["WOULD YOU BUY", nm(star).upper(), "AFTER THIS?"]; ask = f"So, would you buy {nm(star)} after this?"; cap = f"Would you buy {nm(star)} now?"
    else:
        q = ["BULLISH OR", "BEARISH", f"FOR {nxt.upper()}?"]; ask = f"So, bullish or bearish for {nxt}?"; cap = f"Bullish or bearish for {nxt}?"
    scenes.append({"type": "cta", "q": q, "emoji": ["🤔", "💬", "👇"], "follow": f"FOLLOW FOR {nxt.upper()}",
                   "lines": [[ask, cap, 1.12], [f"Tell me below, and follow for {nxt}.", f"Comment + follow for {nxt}", 1.2]]})
    ticker = [["S&P 500", f"{spx['close']:,.2f}", f"{spx['pct']:+.2f}%"], ["NASDAQ", f"{comp['close']:,.2f}", f"{comp['pct']:+.2f}%"],
              ["DOW", f"{dji['close']:,.2f}", f"{dji['pct']:+.2f}%"]] + [[m["ticker"], fmt_price(m["close"]), pct_short(m["pct"])] for m in movers[:8]]
    ep = {"date_label": date_label, "header": "STOCK MARKET TODAY", "header_right": date_label + " · US CLOSE", "voice": "am_puck",
          "ticker": ticker, "scenes": scenes, "loop": True}
    # ---- caption: search keywords first, then the facts, a specific question, a share/save prompt, 5 hashtags ----
    head = f"Stock market today ({dt.strftime('%a, %b %-d')}): "
    if star: head += f"{nm(star)} {pct_short(star['pct'])}, "
    head += f"S&P 500 {spx['pct']:+.2f}%, Nasdaq {comp['pct']:+.2f}%, Dow {dji['pct']:+.2f}% {'📈' if spx['pct'] > 0 else '📉'}"
    lines = [head, ""]
    if abs(s1) >= 2 and s1 == s2: lines.append(f"{'🟢' if s1 > 0 else '🔴'} {abs(s1)} {'green' if s1 > 0 else 'red'} days in a row for the S&P 500")
    for m, tag, acc in cards[:3]:
        lines.append(f"{'🏆' if m['pct'] > 0 else '📉'} {nm(m)} ({m['ticker']}) {pct_short(m['pct'])} to {fmt_price(m['close'])}")
    if dt.weekday() == 4:
        w1, w2 = week_change(spx["history"], day), week_change(spx["second_history"], day)
        if w1 is not None and w2 is not None and abs(w1 - w2) <= 0.05: lines.append(f"🗓️ S&P 500 this week: {w1:+.2f}%")
    tags = ["#stockmarket", "#stockstowatch", "#stocks"]
    tags.append("#" + re.sub(r"[^a-z0-9]", "", nm(star).lower()) if star else "#sp500"); tags.append("#stocknews")
    lines += ["", (f"Would you buy {nm(star)} now? Yes or no below 👇" if star else f"Bullish or bearish for {nxt}? Comment below 👇"),
              "Send this to a friend who trades, and save it for your watchlist 📲", "", "Not financial advice.", "", " ".join(tags)]
    meta = {"kind": "daily", "hook_style": style, "date": day, "star": star["ticker"] if star else None}
    return ep, "\n".join(lines) + "\n", meta
