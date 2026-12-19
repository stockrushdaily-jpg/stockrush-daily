#!/usr/bin/env bash
# Copy state.json from the watcher-state branch to state/state.json (empty state if none yet).
mkdir -p state
git fetch -q origin watcher-state 2>/dev/null && git show origin/watcher-state:state.json > state/state.json || echo '{"posts": []}' > state/state.json
