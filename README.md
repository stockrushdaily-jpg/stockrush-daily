# Stock Rush daily Instagram posting

Posts each day's market recap Reel to @stockrush.daily through Meta's official
Instagram API (Instagram Login). No Facebook Page, no bots, no unofficial tools.

## How it runs
- **Where:** GitHub Actions in a free public GitHub repository. Runs in GitHub's cloud,
  so no computer of yours needs to be on.
- **Schedule (New York time; Seoul is 14 hours ahead in winter, 13 in summer).** Set in `schedule/slots.json`:
  - Morning news recap: 8:30 AM, Monday to Friday. Traders check in before the 9:30 open, and the Reel's
    first hour of engagement lands in the 9 AM-noon weekday peak.
  - Evening lesson: 8:00 PM, Sunday to Friday (5 PM on the West Coast), inside the 6-9 PM evening peak.
    Skipped on evenings when a breaking video already went out.
  - Saturday lesson: 11:00 AM. Weekends are weakest for money content, and Saturday late morning is the best weekend slot.
  - Breaking moves: checked every 10 minutes, 4-8 PM and 4-9:30 AM on weekdays.
- **Self-tuning:** every Monday `tune.yml` reads each post's views, reach, shares, saves and watch time from
  Instagram Insights (posts at least 3 days old). Each slot moves to a better candidate time once it has at least
  4 posts there and does at least 15% better than the current time. About one day in four, a slot tries
  another candidate time so the account keeps learning. Results are in the run's summary and in `state.json`.
- **Video link:** Instagram only accepts a video at a public web link, so each run
  publishes the day's .mp4 on the repository's GitHub Pages site (free), then posts it.
  Only the latest video stays on that site.
- **The key:** stored as the repository secret `IG_ACCESS_TOKEN`. GitHub never shows it
  in logs, and it never goes into chat.

## @techinterview.daily stock Reels (Dec 20, 2026)
The page now mixes engineering interview Reels with stock Reels in the same look (stockstyle/).
- **Recap** (`daily-post.yml`, slot "news", 8:30 AM NY Mon-Fri): previous session, from `marketdata/recap_episode.py`.
- **Lesson** (`teaching-post.yml`, slot "lesson" 8 PM NY Sun-Fri, "lesson_sat" 11 AM Sat): next folder in teaching/queue (008 onward).
- **Breaking** (`breaking-watch.yml`): 8%+ after-hours / pre-market move in a stockstyle/companies.json company, max 2 a day.
- **Interview** (`interview-post.yml`): set `INTERVIEW_MODE: "slot"` for one a day at the "interview" slot (12:15 PM NY).
Data secrets: `ALPACA_KEY_ID`, `ALPACA_SECRET_KEY` (free Alpaca account, Basic market data) and `FINNHUB_KEY` (free Finnhub key).
Index closes come from FRED with no key. Without the Alpaca secrets the recap and breaking jobs make nothing.

## Breaking after-hours videos (v1, replaced by watcher/watch2.py)
`.github/workflows/breaking-watch.yml` runs every 10 minutes during US after-hours (4-8 PM New York)
and pre-market (4-9:30 AM New York). `watcher/watch.py`:
- checks the 40 well-known stocks in `watcher/watchlist.csv` for a move of **8% or more** from the last close;
- re-checks each one at a second source (source A: Yahoo Finance chart data; source B: Nasdaq.com quote data).
  The price must agree within 1% and the move within 1.5 points, or it is not posted;
- posts at most **3** breaking videos per New York day, and never the same stock twice in 18 hours;
- adds "Just reported earnings" only when Nasdaq's earnings calendar lists the company for that day,
  otherwise "details developing". It never guesses a reason;
- builds a ~16-second Reel (hook, the move, a question) in Voice C (am_puck) with the shared renderer (`pipeline/make_video.py`),
  then posts it the same way as the daily video. What was posted is kept on the `watcher-state` branch.
Change the thresholds at the top of the workflow file (`BREAKING_MIN_PCT`, `BREAKING_MAX_PER_DAY`).
Both data sources are free public pages with no key; if either changes or blocks GitHub, the watcher
posts nothing rather than guessing. GitHub can start scheduled runs a few minutes late, so a post lands
roughly 10-25 minutes after the move.

Test: Actions > Breaking after-hours watcher > Run workflow with **force** and **dry run** ticked.
It makes the video (download it from the run's artifacts) without posting.

## Teaching videos
Put each finished lesson in `teaching/queue/<number-name>/` as `video.mp4` + `caption.txt`.
The evening job posts the next one that hasn't gone out yet (see `teaching/README.md`).

## Files
- `post_reel.py`: creates the Reel, waits for Instagram to process it, publishes, prints the link.
- `refresh_token.py` + `.github/workflows/refresh-token.yml`: renews the 60-day key twice a month.
- `.github/workflows/daily-post.yml`: the daily schedule.
- `make_daily.sh`: where the daily video maker plugs in (it makes `out/video.mp4` and `out/caption.txt`).
  Until that's added, scheduled runs make nothing and post nothing.
- `watcher/`: the breaking-move watcher, its watchlist and state recorder.
- `pipeline/`: the video maker (recap, lessons and breaking videos all use `make_video.py`; see `pipeline/README.md`).
- `videos/2026-12-18/`: the sample recap, for a first manual test post.

## One-time setup (yours)
1. Switch @stockrush.daily to a Creator account.
2. Create the Meta developer app (Manage messaging and content on Instagram >
   API setup with Instagram Login > Add all required permissions > Generate access tokens >
   Add account > log in as @stockrush.daily). Copy the key it shows.
3. Put these files in a GitHub repository and make it public (Settings > General > Change visibility).
4. Settings > Pages > Source: **GitHub Actions**.
5. Settings > Secrets and variables > Actions > New repository secret:
   name `IG_ACCESS_TOKEN`, value = the key from step 2.
6. Optional, for automatic key renewal: create a fine-grained GitHub token for this repository with
   "Secrets: Read and write", and save it as a second secret named `GH_SECRETS_TOKEN`.
   Without it, regenerate the key in the Meta app every 60 days and update the secret.

## Test it
Actions > Daily Instagram post > Run workflow:
- tick **dry run** first: it checks the key and account and posts nothing;
- then run with `video_folder` = `videos/2026-12-18` to post the sample for real.
