#!/usr/bin/env bash
# Makes today's video into the folder given as $1: $1/video.mp4 and $1/caption.txt.
# Runs the recap pipeline (pipeline/run_daily.sh) through bash, so it works even when
# the executable mark on the file is lost in an upload.
set -euo pipefail
OUT="${1:-out}"
mkdir -p "$OUT"
if [ -f ./pipeline/run_daily.sh ]; then
  bash ./pipeline/run_daily.sh "$OUT"
else
  echo "Daily video pipeline not added yet; skipping."
fi
