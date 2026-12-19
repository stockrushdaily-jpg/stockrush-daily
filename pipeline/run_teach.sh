#!/usr/bin/env bash
# Evening teaching video: makes $OUT/video.mp4 + caption.txt for tonight's lesson (rotates through topics.json).
set -euo pipefail
OUT="$(realpath -m "${1:-out}")"; HERE="$(cd "$(dirname "$0")" && pwd)"
source "$HERE/setup.sh"
python3 "$HERE/teach.py" "$OUT" "${@:2}"
