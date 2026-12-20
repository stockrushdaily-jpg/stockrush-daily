"""Automatic stock Reels in the @techinterview.daily look, built from an episode JSON (numbers come from the data job).
  recap    : daily market recap ("Did the Nasdaq close up or down?"), index cards, biggest tech moves, what the top mover builds
  breaking : big after-hours / pre-market move ("Up or down?"), price reveal, what the company builds, why (earnings or not confirmed)
Usage: python3 -I stock_auto.py episode.json OUTDIR      (writes OUTDIR/video.mp4, cover.jpg, caption.txt, meta.json)"""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stock_reels as SR
from stock_reels import R, Pen, ramp, ease, INK, GREEN, RED, GRAY, TEAL, VT, scene, msg, tri, with_footer
COMP = json.load(open(os.path.join(HERE, "companies.json")))
CARD = (255, 255, 255, 235); EDGE = (222, 222, 226)

ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
def words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000: return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + words(n % 100))
    return str(n)
def pct_words(p, dec=1):
    a = round(abs(p), dec); i = int(a); d = int(round((a - i) * 10))
    return words(i) + (f" point {ONES[d]}" if dec and d else "") + " percent"
def sgn(p, dec=1): return ("+" if p >= 0 else "−") + f"{abs(p):.{dec}f}%"
def info(t):
    c = COMP.get(t, {}); return dict(name=c.get("name", t), color=tuple(c.get("color", (30, 30, 30))), builds=c.get("builds", ""), say=c.get("say", ""))
def tag(name): return "#" + "".join(ch for ch in name.lower() if ch.isalnum())

def updown(p, t, t_ans, up_answer):
    rev = t >= t_ans; pulse = 0.5 + 0.5 * math.sin(VT[0] * 6)
    for (x0, up, col, word) in [(130, True, GREEN, "UP"), (590, False, RED, "DOWN")]:
        b = [x0, 20, x0 + 360, 140]; right = (up == up_answer)
        if rev and right: p.rrect(b, 30, fill=col); fg = (255, 255, 255)
        elif rev: p.rrect(b, 30, outline=(205, 205, 210), w=5); fg = (190, 190, 196)
        else: p.rrect(b, 30, fill=(255, 255, 255, 220), outline=col, w=6); fg = col
        tri(p, x0 + 80, 80, 24, up, fg); p.text((x0 + 210, 80), word, "sansb", 52, fg, anchor="mm")
    if not rev: p.text((540, 80), "?", "q", 70 + 8 * pulse, INK, anchor="mm")

def wrap_text(p, txt, fk, size, maxw):
    d = p.d; out, cur = [], ""
    for w in txt.split():
        tt = (cur + " " + w).strip()
        if p.tw(tt, fk, size) <= maxw: cur = tt
        else: out.append(cur); cur = w
    return out + [cur]

def builds_card(p, t, t0, name, builds):
    p.text((540, 30), f"What {name} builds", "q", 52, INK, anchor="mt")
    a = ramp(t, t0 + 0.05, t0 + 0.5)
    p.rrect([70, 120, 1010, 560], 34, fill=CARD, outline=EDGE, w=3)
    lines = wrap_text(p, builds, "q", 64, 820); y0 = 340 - (len(lines) - 1) * 40
    for i, ln in enumerate(lines):
        p.text((540, y0 + i * 80), ln, "q", 64, INK + (int(255 * a),), anchor="mm")

# ---------------- recap ----------------
def recap(ep):
    T_ANS, T_MOV, T_FOC = 2.3, 4.5, 7.6
    idx = {i["name"]: i for i in ep["indexes"]}; nas = idx["Nasdaq"]; up = nas["pct"] >= 0
    movers = sorted(ep["movers"], key=lambda m: -m["pct"])[:4]
    focus = info(ep.get("focus") or max(ep["movers"], key=lambda m: abs(m["pct"]))["ticker"])
    hs = ep.get("hook_stock"); day = ep["day"]
    NQ = "the Nasdaq-100 fund QQQ" if nas.get("fund") else "the Nasdaq"; NQs = "Q Q Q" if nas.get("fund") else "Nasdaq"
    if hs and (hs["pct"] >= 0) != up:
        n = info(hs["ticker"])["name"]; verb = "jumped" if hs["pct"] >= 0 else "fell"
        q = f"{n} {verb} {abs(hs['pct']):.0f}% on {day}. Did {NQ} close up or down?"
        q_say = f"{n} {verb} {pct_words(hs['pct'], 0)}. Did {NQ.replace('QQQ', 'Q Q Q')} close up, or down?"
    else:
        q = f"Did {NQ} close up or down on {day}?"; q_say = f"Did {NQ.replace('QQQ', 'Q Q Q')} close up or down on {day}?"

    def sA(p, t):
        updown(p, t, T_ANS, up)
        if t >= T_ANS:
            a = ramp(t, T_ANS + 0.05, T_ANS + 0.6)
            for k, name in enumerate(["S&P 500", "Nasdaq", "Dow"]):
                i = idx[name]; x0 = 40 + k * 340; col = GREEN if i["pct"] >= 0 else RED
                p.rrect([x0, 190, x0 + 320, 440], 26, fill=(255, 255, 255, int(235 * a)), outline=EDGE + (int(255 * a),), w=3)
                p.text((x0 + 160, 232), i.get("label", name), "sansb", 34, GRAY + (int(255 * a),), anchor="mm")
                p.text((x0 + 160, 318), f"${i['close']:,.2f}" if i.get("fund") else f"{i['close']:,.0f}", "q", 58 if i.get("fund") else 62, INK + (int(255 * a),), anchor="mm")
                p.text((x0 + 160, 396), sgn(i["pct"], 2), "sansb", 44, col + (int(255 * a),), anchor="mm")
            if ep.get("week") and t > T_ANS + 0.7:
                w = ep["week"]; p.text((540, 520), f"{w['name']} this week: {sgn(w['pct'])}", "serif", 44, GREEN if w["pct"] >= 0 else RED, anchor="mm")

    def sB(p, t):
        p.text((540, 24), f"Biggest tech moves, {day}", "q", 48, INK, anchor="mt")
        g = ease(ramp(t, T_MOV + 0.1, T_MOV + 1.0)); x0, sc = 540, 430 / max(8.0, max(abs(m["pct"]) for m in movers))
        p.line([(x0, 110), (x0, 110 + 120 * len(movers))], INK, 4)
        for k, m in enumerate(movers):
            y = 125 + k * 120; v = m["pct"]; w = abs(v) * sc * g; col = GREEN if v >= 0 else RED; nm = info(m["ticker"])["name"]
            if v >= 0:
                if w > 1: p.rrect([x0, y, x0 + w, y + 70], 10, fill=col)
                p.text((x0 - 22, y + 35), nm, "sansb", 38, INK, anchor="rm")
                if g > 0.9: p.text((x0 + w + 14, y + 35), sgn(v), "sansb", 36, col, anchor="lm")
            else:
                if w > 1: p.rrect([x0 - w, y, x0, y + 70], 10, fill=col)
                p.text((x0 + 22, y + 35), nm, "sansb", 38, INK, anchor="lm")
                if g > 0.9: p.text((x0 - w - 14, y + 35), sgn(v), "sansb", 36, col, anchor="rm")

    def sC(p, t): builds_card(p, t, T_FOC, focus["name"], focus["builds"])

    def dynamic(p, t):
        aA = 1 - ramp(t, T_MOV + 0.02, T_MOV + 0.3); aB = ramp(t, T_MOV + 0.02, T_MOV + 0.3) * (1 - ramp(t, T_FOC + 0.02, T_FOC + 0.3)); aC = ramp(t, T_FOC + 0.02, T_FOC + 0.3)
        scene(p, sA, aA, t); scene(p, sB, aB, t); scene(p, sC, aC, t)
        if t < T_ANS: pass
        elif t <= T_MOV + 0.01: msg(p, f"{nas.get('label', 'Nasdaq')} {sgn(nas['pct'], 2)} at the close", GREEN if up else RED)
        elif t <= T_FOC + 0.01: msg(p, "Tech stocks don't all move together")
        else: msg(p, "Engineer's view of the top mover")

    sp = idx["S&P 500"]
    mv_say = ", ".join(f"{info(m['ticker'])['name']} {'up' if m['pct'] >= 0 else 'down'} {pct_words(m['pct'], 0).replace(' percent', '')}" for m in movers[:3])
    R.background = with_footer(f"Not financial advice · Closing prices, {ep['date']}")
    mv_cap = ", ".join(f"{info(m['ticker'])['name']} {sgn(m['pct'])}" for m in movers)
    L = lambda n: idx[n].get("label", n)
    cap = (f"Stock market recap for {day}, {ep['date']}: {L('Nasdaq')} {sgn(nas['pct'], 2)}, {L('S&P 500')} {sgn(sp['pct'], 2)}, {L('Dow')} {sgn(idx['Dow']['pct'], 2)} {'📈' if up else '📉'}\n\n"
           f"Biggest tech moves: {mv_cap}.\nWhat {focus['name']} builds: {focus['builds'][0].lower() + focus['builds'][1:]}.\n\n"
           f"Did you guess right? Comment below 👇\n\nNot financial advice. Closing prices for {ep['date']}.\n\n"
           f"#stockmarket #nasdaq #techstocks {tag(focus['name'])}")
    return dict(key="recap", name="Market", company=dict(text="MARKET RECAP", font="wide", size=64, track=6, color=INK), arrow=(20, 60, 140),
                q=q, static=lambda p: None, dynamic=dynamic, answer_t=T_ANS, a_pre=1.9,
                hook_say=f"{day}'s market recap.", q_say=q_say, end_say="Did you get it? Comment below.",
                cues=[(T_ANS, f"{'Up' if up else 'Down'}. {NQs} {pct_words(nas['pct'])}, " + ("S P Y" if sp.get("fund") else "S and P") + f" {pct_words(sp['pct'])}.", 0.5),
                      (T_MOV, f"Biggest tech moves: {mv_say}.", 0.1),
                      (T_FOC, focus["say"], 0.1)],
                source=ep.get("source", ""), url=ep.get("url", ""), caption=cap)

# ---------------- breaking ----------------
def breaking(ep):
    T_ANS, T_WHAT, T_WHY = 2.3, 4.5, 7.6
    c = info(ep["ticker"]); up = ep["pct"] >= 0; col = GREEN if up else RED; sess = ep.get("session", "after hours")
    if ep.get("earnings"):
        q = f"{c['name']} just reported earnings. Is the stock up or down {sess}?"; q_say = f"{c['name']} just reported earnings. Is the stock up, or down?"
    else:
        q = f"{c['name']} is making a big move {sess}. Is it up or down?"; q_say = f"{c['name']} is making a big move {sess}. Up, or down?"

    def sA(p, t):
        updown(p, t, T_ANS, up)
        if t >= T_ANS:
            p.text((540, 205), sgn(ep["pct"]), "q", 120, col, anchor="mm")
            pr = ramp(t, T_ANS + 0.1, T_ANS + 1.0); lo, hi = sorted([ep["prev_close"], ep["price"]])
            ys = lambda v: 330 + (hi - v) / max(1e-6, hi - lo) * 190
            A, B = (230, ys(ep["prev_close"])), (800, ys(ep["price"]))
            p.line([A, (A[0] + (B[0] - A[0]) * pr, A[1] + (B[1] - A[1]) * pr)], col, 7); p.dot(*A, 11, INK)
            p.text((A[0], A[1] - 22 if A[1] < B[1] else A[1] + 22), f"Close ${ep['prev_close']:,.2f}", "sansb", 30, INK, anchor="mb" if A[1] < B[1] else "mt")
            if pr >= 1:
                p.dot(*B, 11, col); p.text((B[0], B[1] - 22 if B[1] <= A[1] else B[1] + 22), f"{ep['time']}: ${ep['price']:,.2f}", "sansb", 30, col, anchor="mb" if B[1] <= A[1] else "mt")

    def sB(p, t): builds_card(p, t, T_WHAT, c["name"], c["builds"])

    def sC(p, t):
        p.text((540, 30), "Why is it moving?", "q", 52, INK, anchor="mt")
        p.rrect([70, 120, 1010, 560], 34, fill=CARD, outline=EDGE, w=3)
        if ep.get("earnings"):
            p.check_box([110, 170, 970, 510], ramp(t, T_WHY + 0.1, T_WHY + 0.5))
            p.text((540, 290), "It reported earnings", "q", 64, INK, anchor="mm"); p.text((540, 380), "after the close today", "q", 64, INK, anchor="mm")
            p.text((540, 460), "Earnings calendar confirms the date", "sans", 30, GRAY, anchor="mm")
        else:
            p.text((540, 300), "No confirmed reason yet", "q", 64, INK, anchor="mm"); p.text((540, 400), "Big moves can fade by the open", "sans", 34, GRAY, anchor="mm")

    def dynamic(p, t):
        aA = 1 - ramp(t, T_WHAT + 0.02, T_WHAT + 0.3); aB = ramp(t, T_WHAT + 0.02, T_WHAT + 0.3) * (1 - ramp(t, T_WHY + 0.02, T_WHY + 0.3)); aC = ramp(t, T_WHY + 0.02, T_WHY + 0.3)
        scene(p, sA, aA, t); scene(p, sB, aB, t); scene(p, sC, aC, t)
        if t < T_ANS: pass
        elif t <= T_WHAT + 0.01: msg(p, f"{'Up' if up else 'Down'} {abs(ep['pct']):.1f}% {sess}", col)
        elif t <= T_WHY + 0.01: msg(p, "Know the company, not just the ticker")
        else: msg(p, "Earnings day" if ep.get("earnings") else "Reason not confirmed yet")

    R.background = with_footer(f"Not financial advice · Price at {ep['time']}, {ep['date']}")
    why = f"{c['name']} reported quarterly earnings after the close." if ep.get("earnings") else "No confirmed reason yet."
    cap = (f"{c['name']} stock {sess}: {'up' if up else 'down'} {abs(ep['pct']):.1f}% to ${ep['price']:,.2f} ({ep['time']}, {ep['date']}) 🚨\n\n"
           f"What {c['name']} builds: {c['builds'][0].lower() + c['builds'][1:]}.\nWhy it's moving: {why}\n\n"
           f"Up or down, what did you guess? Comment below 👇\n\nNot financial advice. Prices move fast {sess}; this was the price at {ep['time']}.\n\n"
           f"{tag(c['name'])} #stockmarket #{sess.replace(' ', '').replace('-', '')} #techstocks")
    return dict(key="breaking", name=c["name"], company=dict(text=c["name"].upper(), font="wide", size=104 if len(c["name"]) <= 8 else 76, track=20, color=c["color"]), arrow=c["color"],
                q=q, static=lambda p: None, dynamic=dynamic, answer_t=T_ANS, a_pre=1.9,
                hook_say=("Breaking, after hours." if sess == "after hours" else "Breaking, before the open."), q_say=q_say, end_say="Did you get it? Comment below.",
                cues=[(T_ANS, f"{'Up' if up else 'Down'}. {pct_words(ep['pct'])}.", 0.5),
                      (T_WHAT, c["say"], 0.1),
                      (T_WHY, ("It just reported earnings." if ep.get("earnings") else "No confirmed reason yet. Big moves can fade by the open."), 0.1)],
                source=ep.get("source", ""), url=ep.get("url", ""), caption=cap)

def build(ep, out):
    spec = (recap if ep["type"] == "recap" else breaking)(ep)
    R.render(spec, out)
    for f in ("answer-frame.jpg",):
        try: os.remove(os.path.join(out, f))
        except OSError: pass
    json.dump({"kind": "stock-" + ep["type"], "hook_style": "challenge"}, open(os.path.join(out, "meta.json"), "w"))

if __name__ == "__main__":
    build(json.load(open(sys.argv[1])), sys.argv[2])
