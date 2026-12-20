#!/usr/bin/env bash
# Like save_state.sh, but on its own branch (review-state), so the review never touches the posting state.
set -euo pipefail
mkdir -p state
git fetch -q origin review-state 2>/dev/null && git show origin/review-state:review.json > state/review.json || echo '{}' > state/review.json
"$@"
cp state/review.json /tmp/review.json
git config user.name "stockrush-bot"; git config user.email "actions@users.noreply.github.com"
git switch -q --orphan "review-$(date +%s%N)"
cp /tmp/review.json review.json && git add review.json && git commit -qm "Review snapshot $(date -u +%FT%TZ)"
git push -q -f origin HEAD:review-state
