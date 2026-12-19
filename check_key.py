#!/usr/bin/env python3
"""Print facts about the Instagram key (never the key itself): type, valid, expiry, permissions."""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

t = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split()).strip("\"'")
if not t:
    sys.exit("IG_ACCESS_TOKEN is not set.")
q = urllib.parse.urlencode({"input_token": t, "access_token": t})
try:
    with urllib.request.urlopen(f"https://graph.facebook.com/debug_token?{q}", timeout=30) as r:
        d = json.loads(r.read().decode()).get("data", {})
except urllib.error.HTTPError as e:
    body = e.read().decode(errors="replace")
    # A system-user key (Unified login) may not be allowed to inspect itself. Then just prove
    # it still works by reading the account's name; the job fails if the key stopped working.
    ig = os.environ.get("IG_USER_ID", "17841453490907245")
    q2 = urllib.parse.urlencode({"fields": "username", "access_token": t})
    try:
        with urllib.request.urlopen(f"https://graph.facebook.com/{ig}?{q2}", timeout=30) as r:
            name = json.loads(r.read().decode()).get("username")
    except urllib.error.HTTPError as e2:
        sys.exit(f"The Instagram key no longer works ({e2.code}): {e2.read().decode(errors='replace')}")
    msg = f"Instagram key works for @{name}. Expiry can't be read with this key ({body[:120]})"
    print(msg)
    out = os.environ.get("GITHUB_STEP_SUMMARY")
    if out:
        open(out, "a").write(msg + "\n")
    sys.exit(0)

def when(ts):
    return "never" if not ts else time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(ts))

facts = {
    "type": d.get("type"),
    "valid": d.get("is_valid"),
    "expires": when(d.get("expires_at")),
    "data_access_expires": when(d.get("data_access_expires_at")),
    "app_id": d.get("app_id"),
    "scopes": d.get("scopes"),
}
print(json.dumps(facts, indent=1))
out = os.environ.get("GITHUB_STEP_SUMMARY")
if out:
    with open(out, "a") as f:
        f.write("Instagram key: " + json.dumps(facts) + "\n")
