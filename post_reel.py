#!/usr/bin/env python3
"""Post one Reel to Instagram through Meta's official Instagram API (Instagram Login).

Usage:
  IG_ACCESS_TOKEN=... python3 post_reel.py --video-url https://.../video.mp4 --caption-file caption.txt

The access token is read from the IG_ACCESS_TOKEN environment variable only (a GitHub
Actions secret), never from the command line, so it never shows up in logs.
Uses only the Python standard library.

Flow (Meta docs, "Content Publishing"):
  1. GET  /me?fields=user_id,username             -> Instagram professional account id
  2. POST /<IG_ID>/media  media_type=REELS, video_url, caption, share_to_feed=true
  3. GET  /<CONTAINER_ID>?fields=status_code      -> wait for FINISHED
  4. POST /<IG_ID>/media_publish creation_id=<CONTAINER_ID>
  5. GET  /<MEDIA_ID>?fields=permalink
"""
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/")
VERSION = os.environ.get("IG_API_VERSION", "").strip("/")  # e.g. v26.0; empty = default version


def _url(path):
    prefix = f"{BASE}/{VERSION}" if VERSION else BASE
    return f"{prefix}/{path.lstrip('/')}"


class ApiError(SystemExit):
    pass


def call(method, path, token, params=None):
    params = dict(params or {})
    params["access_token"] = token  # Meta accepts it as a parameter as well as the header
    url = _url(path)
    headers = {"Authorization": f"Bearer {token}"}
    data = None
    if method == "GET":
        if params:
            url += "?" + urllib.parse.urlencode(params)
    else:
        data = urllib.parse.urlencode(params).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")
        # Never echo the token; the body from Meta does not contain it.
        raise ApiError(f"Instagram API error {e.code} on {method} {path}: {body}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-url", required=True, help="public https URL of the .mp4")
    ap.add_argument("--caption-file", help="text file with the caption")
    ap.add_argument("--caption", default="", help="caption text (if no file)")
    ap.add_argument("--cover-url", default="", help="public https URL of a JPEG cover image (optional)")
    ap.add_argument("--poll-seconds", type=int, default=int(os.environ.get("IG_POLL_SECONDS", "30")))
    ap.add_argument("--max-wait", type=int, default=900, help="seconds to wait for processing")
    ap.add_argument("--dry-run", action="store_true", help="check the token and account, post nothing")
    a = ap.parse_args()

    raw = os.environ.get("IG_ACCESS_TOKEN", "")
    # Tokens never hold spaces, line breaks or quotes; drop any that came along with a paste.
    token = "".join(raw.split()).strip("\"'")
    if not token:
        sys.exit("IG_ACCESS_TOKEN is not set. Add it as a repository secret.")
    # Shape facts only, never the value, so a bad paste can be spotted in the log.
    print(f"Key check: {len(token)} characters, plain letters and digits only: "
          f"{token.isascii() and token.isalnum()}, cleaned on read: {token != raw}")

    caption = a.caption
    if a.caption_file:
        with open(a.caption_file, encoding="utf-8") as f:
            caption = f.read().strip()
    if len(caption) > 2200:
        sys.exit(f"Caption is {len(caption)} characters; Instagram allows 2,200.")

    global BASE
    try:
        me = call("GET", "me", token, {"fields": "user_id,username"})
        ig_id = me.get("user_id") or me.get("id")
    except ApiError as first:
        # A key from Meta's "API setup with Unified login" (system-user key) works on
        # graph.facebook.com with the Instagram account's id instead of graph.instagram.com.
        if "IG_GRAPH_BASE" in os.environ:
            raise
        print(f"graph.instagram.com refused the key ({first}); trying graph.facebook.com")
        BASE = "https://graph.facebook.com"
        ig_id = os.environ.get("IG_USER_ID", "17841453490907245")
        me = call("GET", ig_id, token, {"fields": "username"})
    print(f"Account: @{me.get('username')} ({ig_id})")
    if a.dry_run:
        limit = call("GET", f"{ig_id}/content_publishing_limit", token, {"fields": "quota_usage,config"})
        print("Publishing limit:", json.dumps(limit))
        print("Dry run: nothing posted.")
        return

    c = call("POST", f"{ig_id}/media", token, {
        "media_type": "REELS",
        "video_url": a.video_url,
        "caption": caption,
        "share_to_feed": "true",
        **({"cover_url": a.cover_url} if a.cover_url else {}),
        # Trial Reels (shown to non-followers first) need a professional account with enough followers;
        # set IG_TRIAL_STRATEGY=SS_PERFORMANCE (auto-share if it does well) or MANUAL to turn on.
        **({"trial_params": json.dumps({"graduation_strategy": os.environ["IG_TRIAL_STRATEGY"]})}
           if os.environ.get("IG_TRIAL_STRATEGY") else {}),
    })
    cid = c["id"]
    print(f"Container {cid} created; waiting for Instagram to process the video")

    waited = 0
    while True:
        s = call("GET", cid, token, {"fields": "status_code,status"})
        code = s.get("status_code")
        print(f"  status: {code}")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram could not process the video: {json.dumps(s)}")
        if waited >= a.max_wait:
            sys.exit(f"Still {code} after {waited}s; giving up without posting.")
        time.sleep(a.poll_seconds)
        waited += a.poll_seconds

    p = call("POST", f"{ig_id}/media_publish", token, {"creation_id": cid})
    mid = p["id"]
    link = call("GET", mid, token, {"fields": "permalink"}).get("permalink", "")
    print(f"Published: {link or mid}")
    go = os.environ.get("GITHUB_OUTPUT")
    if go:
        with open(go, "a") as f:
            f.write(f"media_id={mid}\n")
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"Posted to Instagram: {link or mid}\n")


if __name__ == "__main__":
    main()
