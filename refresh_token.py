#!/usr/bin/env python3
"""Refresh the long-lived Instagram token (valid 60 days) and print the new one to stdout.

Meta: GET https://graph.instagram.com/refresh_access_token?grant_type=ig_refresh_token
The token must be at least 24 hours old. Used by the monthly refresh workflow, which
writes the result straight back into the repository secret without printing it to the log.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
if not token:
    sys.exit("IG_ACCESS_TOKEN is not set.")
base = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/")
q = urllib.parse.urlencode({"grant_type": "ig_refresh_token", "access_token": token})
with urllib.request.urlopen(f"{base}/refresh_access_token?{q}", timeout=60) as r:
    data = json.loads(r.read().decode())
new = data.get("access_token")
if not new:
    sys.exit("Refresh failed: no token returned.")
sys.stdout.write(new)
sys.stderr.write(f"Token refreshed; valid for about {int(data.get('expires_in', 0)) // 86400} days.\n")
