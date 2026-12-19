"""Hook A/B testing: pick a hook style per video, weighted by what has worked.

Weights live in the shared state file (state["hooks"][kind]["weights"]) written by ab_review.py every Monday.
With no data yet every style gets an equal chance. The pick is seeded by date + kind so a rerun of the same
day makes the same video.
"""
import json, os, random

def load_weights(kind, styles, state_path=None):
    state_path = state_path or os.environ.get("RECAP_STATE", "state/state.json")
    w = {}
    try:
        w = json.load(open(state_path)).get("hooks", {}).get(kind, {}).get("weights", {})
    except Exception:
        pass
    out = {s: float(w.get(s, 1.0)) for s in styles}
    return out if sum(out.values()) > 0 else {s: 1.0 for s in styles}

def pick(kind, styles, seed, state_path=None):
    forced = os.environ.get("HOOK_STYLE")
    if forced in styles: return forced
    w = load_weights(kind, styles, state_path)
    return random.Random(f"{seed}:{kind}").choices(list(w), weights=list(w.values()))[0]
