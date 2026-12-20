import json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"}
u = "https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=MU&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json&events=1"
q = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=20).read())["FormattedQuoteResult"]["FormattedQuote"][0]
for k, v in q.items():
    print("Q", k, "=", json.dumps(v)[:160])
g = urllib.request.urlopen(urllib.request.Request("https://www.google.com/finance/quote/MU:NASDAQ", headers=UA), timeout=20).read().decode("utf-8", "replace")
for m in list(re.finditer(r"806\.37", g))[:4]:
    print("G", repr(g[max(0, m.start() - 160): m.end() + 40]))
