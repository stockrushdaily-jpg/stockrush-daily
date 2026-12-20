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


def get(url, params):
    try:
        with urllib.request.urlopen(url + "?" + urllib.parse.urlencode(params), timeout=60) as f:
            return json.loads(f.read().decode() or "{}"), None
    except urllib.error.HTTPError as e:
        return None, e.read().decode(errors="replace")


def find_page():
    """No FB_PAGE_ID/FB_PAGE_TOKEN: try the Instagram key (a Facebook-login key) to find the Page linked to the
    Instagram account and use that Page's own token. Prints what's missing if it can't."""
    key = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split()).strip("\"'")
    ig = os.environ.get("IG_USER_ID", "17841453490907245")
    note = lambda m: (print(m), open(os.environ["GITHUB_STEP_SUMMARY"], "a").write(m + "\n") if os.environ.get("GITHUB_STEP_SUMMARY") else None)
    if not key:
        note("Facebook skipped: no FB_PAGE_ID / FB_PAGE_TOKEN secrets and no Instagram key."); return None, None
    d, err = get(f"https://graph.facebook.com/{V}/me/accounts", {"fields": "id,name,access_token,instagram_business_account", "limit": 50, "access_token": key})
    if d is None:
        note("Facebook skipped: the Instagram key can't list your Facebook Pages (it needs the pages_show_list permission). "
             "Add FB_PAGE_ID and FB_PAGE_TOKEN secrets, or a key with pages_show_list, pages_read_engagement and pages_manage_posts. "
             f"Meta said: {err[:300]}"); return None, None
    pages = d.get("data", [])
    hit = [p for p in pages if (p.get("instagram_business_account") or {}).get("id") == ig] or (pages if len(pages) == 1 else [])
    if not hit:
        note(f"Facebook skipped: found {len(pages)} Page(s) for this key, none linked to the Instagram account. Set FB_PAGE_ID and FB_PAGE_TOKEN."); return None, None
    p = hit[0]
    if not p.get("access_token"):
        note(f"Facebook skipped: found the Page \"{p.get('name')}\" but got no Page token (the key needs pages_manage_posts)."); return None, None
    print(f"Using the Facebook Page linked to Instagram: {p.get('name')} ({p['id']})")
    return p["id"], p["access_token"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video-url", required=True); ap.add_argument("--caption-file", required=True)
    a = ap.parse_args()
    page = os.environ.get("FB_PAGE_ID", "").strip()
    tok = "".join(os.environ.get("FB_PAGE_TOKEN", "").split()).strip("\"'")
    if not page or not tok:
        page, tok = find_page()
        if not page: return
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
