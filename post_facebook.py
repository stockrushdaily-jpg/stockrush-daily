#!/usr/bin/env python3
"""Post the same Reel to a Facebook Page (Meta's Reels Publishing API for Pages).

Needs secrets FB_PAGE_ID and FB_PAGE_TOKEN (a Page access token with pages_manage_posts,
pages_read_engagement and pages_show_list). Without them it does nothing.
Usage: post_facebook.py --video-url URL --caption-file FILE
"""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request

V = os.environ.get("FB_API_VERSION", "v25.0")


def req(url, data=None, headers=None):
    r = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data is not None else b"",
                               headers=headers or {}, method="POST")
    try:
        with urllib.request.urlopen(r, timeout=120) as f:
            return json.loads(f.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"Facebook API error {e.code} on {url.split('?')[0]}: {e.read().decode(errors='replace')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-url", required=True); ap.add_argument("--caption-file", required=True)
    a = ap.parse_args()
    page = os.environ.get("FB_PAGE_ID", "").strip()
    tok = "".join(os.environ.get("FB_PAGE_TOKEN", "").split()).strip("\"'")
    if not page or not tok:
        print("FB_PAGE_ID / FB_PAGE_TOKEN not set: skipping Facebook."); return
    cap = open(a.caption_file, encoding="utf-8").read().strip()
    base = f"https://graph.facebook.com/{V}/{page}/video_reels"
    s = req(base, {"upload_phase": "start", "access_token": tok})
    vid = s["video_id"]
    req(f"https://rupload.facebook.com/video-upload/{V}/{vid}", None,
        {"Authorization": f"OAuth {tok}", "file_url": a.video_url})
    for _ in range(3):
        f = req(base, {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                       "description": cap, "access_token": tok})
        if f.get("success"): break
        time.sleep(10)
    print(f"Posted to Facebook Page: video {vid}")
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out: open(out, "a").write(f"Posted to Facebook Page: video {vid}\n")


if __name__ == "__main__":
    main()
