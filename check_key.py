#!/usr/bin/env python3
"""Print facts about the Instagram key (never the key itself): type, valid, expiry, permissions."""
import json, os, sys, time, urllib.parse, urllib.request

t = "".join(os.environ.get("IG_ACCESS_TOKEN", "").split()).strip("\"'")
if not t:
    sys.exit("IG_ACCESS_TOKEN is not set.")
q = urllib.parse.urlencode({"input_token": t, "access_token": t})
try:
    with urllib.request.urlopen(f"https://graph.facebook.com/debug_token?{q}", timeout=30) as r:
        d = json.loads(r.read().decode()).get("data", {})
except urllib.error.HTTPError as e:
    sys.exit(f"debug_token error {e.code}: {e.read().decode(errors='replace')}")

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
