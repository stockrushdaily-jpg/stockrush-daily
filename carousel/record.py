#!/usr/bin/env python3
"""Mark a carousel folder posted: record.py NAME state.json MEDIA_ID"""
import json, os, sys
n, p, m = sys.argv[1], sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "")
s = json.load(open(p)) if os.path.exists(p) else {}
s.setdefault("carousels", []).append(n); s.setdefault("carousel_media", {})[n] = m
json.dump(s, open(p, "w"), indent=1); print("Carousel recorded:", n)
