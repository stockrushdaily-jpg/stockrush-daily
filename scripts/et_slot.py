#!/usr/bin/env python3
"""Exit 0 if it's now the given hour in New York (handles summer/winter time), else exit 1.
GitHub cron is UTC-only, so each schedule fires at both possible UTC hours and this keeps one.
Usage: et_slot.py HOUR   (skip check with FORCE=1)"""
import datetime as dt, os, sys
from zoneinfo import ZoneInfo
if os.environ.get("FORCE"):
    sys.exit(0)
now = dt.datetime.now(ZoneInfo("America/New_York"))
print(f"New York time now: {now:%a %H:%M}")
sys.exit(0 if now.hour == int(sys.argv[1]) else 1)
