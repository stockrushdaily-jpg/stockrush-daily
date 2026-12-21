#!/usr/bin/env python3
"""Print the next carousel folder (carousel/queue/NN-name with slides/) not yet posted, or nothing. Usage: next.py state.json"""
import json, os, sys
st = json.load(open(sys.argv[1])) if os.path.exists(sys.argv[1]) else {}
done = set(st.get("carousels", [])); q = "carousel/queue"
for n in sorted(os.listdir(q)):
    if n not in done and os.path.isdir(os.path.join(q, n, "slides")): print(os.path.join(q, n)); break
