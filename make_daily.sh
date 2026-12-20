#!/usr/bin/env bash
# Makes the daily market recap Reel into the folder given as $1 (video.mp4, caption.txt, cover.jpg, meta.json),
# in the @techinterview.daily look, from Alpaca / Finnhub / FRED data (marketdata/recap_episode.py).
# If the data can't be confirmed it makes nothing, and the workflow posts nothing.
set -euo pipefail
OUT="${1:-out}"; mkdir -p "$OUT"
python3 marketdata/recap_episode.py "$OUT/episode.json" || true
if [ ! -s "$OUT/episode.json" ]; then echo "No confirmed recap data today; skipping."; exit 0; fi
source stockstyle/setup.sh
python3 stockstyle/stock_auto.py "$OUT/episode.json" "$OUT"
