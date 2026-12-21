#!/usr/bin/env python3
"""Post a carousel through Meta's Content Publishing API (graph.facebook.com, same key as the Reels).
Usage: IG_ACCESS_TOKEN=... post_carousel.py --base-url https://.../carousel-RUN/ --count N --caption-file caption.txt
Images must be public JPEGs at BASE/01.jpg .. NN.jpg. Writes media_id to GITHUB_OUTPUT."""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request
B = "https://graph.facebook.com/v25.0"; IG = os.environ.get("IG_USER_ID", "17841453490907245")
T = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split())
def call(method, path, **p):
    p["access_token"] = T; url = f"{B}/{path}"; data = None
    if method == "GET": url += "?" + urllib.parse.urlencode(p)
    else: data = urllib.parse.urlencode(p).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=data, method=method), timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: sys.exit(f"API error {e.code} on {method} {path}: {e.read().decode(errors='replace')[:400]}")
def wait(cid):
    for _ in range(40):
        s = call("GET", cid, fields="status_code").get("status_code")
        if s == "FINISHED": return
        if s in ("ERROR", "EXPIRED"): sys.exit(f"container {cid} {s}")
        time.sleep(5)
    sys.exit(f"container {cid} not ready")
a = argparse.ArgumentParser(); a.add_argument("--base-url", required=True); a.add_argument("--count", type=int, required=True); a.add_argument("--caption-file", required=True)
o = a.parse_args(); base = o.base_url.rstrip("/") + "/"
kids = []
for i in range(1, o.count + 1):
    c = call("POST", f"{IG}/media", image_url=f"{base}{i:02d}.jpg", is_carousel_item="true")["id"]; kids.append(c)
for c in kids: wait(c)
parent = call("POST", f"{IG}/media", media_type="CAROUSEL", children=",".join(kids), caption=open(o.caption_file).read())["id"]
wait(parent)
mid = call("POST", f"{IG}/media_publish", creation_id=parent)["id"]
link = call("GET", mid, fields="permalink").get("permalink")
print("Published:", link)
if os.environ.get("GITHUB_OUTPUT"):
    open(os.environ["GITHUB_OUTPUT"], "a").write(f"media_id={mid}\n")
