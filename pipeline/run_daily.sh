#!/usr/bin/env bash
# Morning news recap: called by ../make_daily.sh with the output folder.
# Makes $OUT/video.mp4 + caption.txt only when the US market traded today and the figures were confirmed.
set -uo pipefail
OUT="$(realpath -m "${1:-out}")"; HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/setup.sh"
python3 "$HERE/daily.py" "$OUT"; code=$?
if [ ! -f "$OUT/video.mp4" ]; then
  msg="No recap video today: $(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('result',''))" "$OUT/report.json" 2>/dev/null || echo "exit $code")"
  echo "$msg"; [ -n "${GITHUB_STEP_SUMMARY:-}" ] && echo "$msg" >> "$GITHUB_STEP_SUMMARY"
fi
exit 0   # never fail the job; no video simply means nothing is posted
