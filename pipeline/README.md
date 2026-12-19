# Video pipeline (Stock Rush)

Two daily videos, both 1080x1920 with Voice C, captions and an on-screen "Not financial advice":

| Script | When | What it makes |
|---|---|---|
| `run_daily.sh OUT` (called by `../make_daily.sh`) | Weekdays after the US close | Morning news recap from the day's verified figures |
| `run_teach.sh OUT [--topic ID]` | Evenings with no breaking coverage | One beginner lesson, ~25 s, rotating through `topics.json` (31 topics) |
| `python3 teach.py ../teaching/queue --queue 7` | Any time | Pre-renders the next 7 lessons into the posting queue as `NNN-topic/` folders |

Each writes `OUT/video.mp4` and `OUT/caption.txt` (plus episode.json, and report.json for the recap).

## How the recap checks its numbers
1. Latest close for the S&P 500, Nasdaq and Dow from Yahoo Finance's chart data.
2. Each index is re-checked at Stooq (or Nasdaq.com if Stooq has nothing): same day, close within 0.1%,
   change within 0.05 points. If any index can't be confirmed, **no video is made** and nothing posts.
3. 130 big US stocks (`universe.json`) are scanned; the top gainers and losers are re-checked the same way.
   A stock that doesn't match is dropped and the next one is tried.
4. Streaks and the weekly change are only mentioned when both sources agree.
5. If the market was closed today (weekend/holiday), no video is made.
`report.json` lists every figure, which source confirmed it, and what was dropped and why.

The recap says only what the numbers show (moves, closes, streaks). It does not give reasons for moves,
because a reason can't be checked automatically.

## Growth features
Looping edits, search keywords, fitted hashtags, comment and share prompts, and hook A/B testing with a Monday review: see GROWTH.md.
Each video folder also gets meta.json (`kind`, `hook_style`) for the posting step to record.

## Run by hand
    bash run_daily.sh out                 # today's recap (after the close)
    RECAP_DATE=2026-12-18 bash run_daily.sh out
    bash run_teach.sh out --topic pe-ratio
    python3 teach.py --list               # all lesson topics
    python3 make_video.py episode.json out   # any custom script, see EPISODE_SCHEMA.md

First run installs fonts (fonts-inter, fonts-noto-color-emoji), ffmpeg and Python packages
(kokoro-onnx, soundfile, pillow, numpy) and downloads the free Kokoro voice model (~350 MB) from GitHub.

## Licences
Kokoro-82M voice model: Apache 2.0. Noto Color Emoji and Inter: SIL Open Font License.
Music and charts are generated in code. No logos or stock photos.
