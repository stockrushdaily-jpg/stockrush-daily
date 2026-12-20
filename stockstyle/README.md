# Stock Reels in the @techinterview.daily look

Same look and voice as the interview Reels (`reels.py` is a copy of interview-samples/src/reels.py):
off-white paper, black serif question, hand-drawn arrow, "3-second challenge", countdown, Kokoro voice af_heart.
Series line under the picture: "Tech stocks, explained by engineers".

- `stock_auto.py episode.json OUT` makes `video.mp4`, `cover.jpg`, `caption.txt`, `meta.json`.
  - `recap`: "Did the Nasdaq close up or down?", index cards, biggest tech moves, what the top mover builds.
  - `breaking`: big after-hours / pre-market move, price reveal, what the company builds, why (earnings or not confirmed).
- `companies.json`: the companies watched, one plain "what it builds" line each (also the breaking watchlist).
- `stock_reels.py`: shared pieces, plus hand-made deep dives (micron, nvidia) used for lessons.
- Data: `marketdata/` (Alpaca + Finnhub keys, FRED without a key). See the main README.
