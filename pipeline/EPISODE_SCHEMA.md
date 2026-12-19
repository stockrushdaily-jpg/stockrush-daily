# Episode JSON: what the renderer draws

`python3 make_video.py episode.json OUT_DIR` (or `make_video(dict, out_dir)` from Python) turns any episode
into OUT_DIR/video.mp4: 1080x1920, 30 fps, H.264/AAC, loudness -14 LUFS. The daily recap (daily.py),
the evening lessons (teach.py) and any other script (for example a breaking after-hours alert) all use it.

```json
{
  "voice": "am_puck",                      // Kokoro voice; am_puck = Voice C (default)
  "header": "MARKET RECAP",                // top-left label
  "header_right": "FRI DEC 18 · US CLOSE", // top-right label
  "disclaimer": "Not financial advice",    // always on screen (default shown)
  "ticker": [["S&P 500", "7,301.33", "+1.46%"], "or plain text items"],
  "scenes": [ { "type": "...", "lines": [["spoken words", "on-screen caption", speed]], ... } ]
}
```

Every scene has `lines`: one or more phrases. Each phrase is spoken separately (so captions stay in sync)
and its caption is shown word by word. Write numbers in words in the spoken part ("one point five percent")
and in digits in the caption ("+1.5%"). Speed 1.05-1.2 sounds natural. Optional on any scene: `bg`
(gold, green, red, blue).

| type | fields | use |
|---|---|---|
| hook | top, big, accent (gold/green/red), pill, pill_up, emoji[3] | first 1-2 seconds, the big number |
| timer | text[2], emoji | "Here's what moved today" |
| streak | text, days[], up | "3 green days in a row" |
| indices | title, rows [[name, value, "+1.46%"]] | rows appear as each phrase starts |
| mover | tag, ticker, name, price, pct, up, accent, why, emoji[3] | one stock |
| card | tag, big (text or list of lines), sub, accent, emoji[3] | a definition or takeaway |
| table | title, rows [[label, value]], emoji | worked example; rows appear phrase by phrase, last row highlighted |
| cta | q[3], follow, emoji[3] | closing question + follow prompt |

Breaking-news example (after-hours watcher): hook (big move) -> mover -> cta, 10-15 seconds.
