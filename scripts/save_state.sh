#!/usr/bin/env bash
# Load state.json from the watcher-state branch, run the given command on state/state.json, push it back.
# Example: bash scripts/save_state.sh python3 watcher/record.py out/post.json state/state.json
set -euo pipefail
bash scripts/load_state.sh
"$@"
cp state/state.json /tmp/state.json
git config user.name "stockrush-bot"; git config user.email "actions@users.noreply.github.com"
git switch -q --orphan "state-$(date +%s%N)"
cp /tmp/state.json state.json && git add state.json && git commit -qm "State update $(date -u +%FT%TZ)"
git push -q -f origin HEAD:watcher-state
