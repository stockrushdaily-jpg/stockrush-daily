# Built-in levers for views (all three video types)

| Lever | How it's built in |
|---|---|
| Hook in the first second | The big number or question is on screen in frame 1, and the voice starts at 0.05 s. |
| 15-30 second edits | Daily recap about 21 s, lessons 18-24 s. A new cut every 2-5 s, with a punch-in zoom and a flash on each cut. |
| Loops for rewatches | The last 0.35 s dissolves into the opening frame, so an autoplay replay looks continuous. |
| Subtitles always on | Burned in word by word, numbers in gold. They don't depend on Instagram's caption toggle. |
| Search keywords on screen | Header reads "STOCK MARKET TODAY" (recap) or "INVESTING FOR BEGINNERS" plus the topic (lessons). |
| Keyword-rich captions | The first line leads with what people search for: "Stock market today (Fri, Dec 18): ..." or "P/E ratio explained ...". |
| 3-5 hashtags | Exactly 5: 3 broad ones, 1 for the day's top stock or the lesson topic, and 1 more. |
| Specific comment prompt | Spoken, on screen and in the caption: "Would you buy Anthropic now? Yes or no below." |
| Share and save prompt | In every caption ("Send this to a friend who trades, and save it for your watchlist"). Sends and saves are the strongest signals for reaching non-followers. |
| Hook A/B testing | 3 hook styles per video type, picked by weighted chance and saved in meta.json as `hook_style`. ab_review.py runs after the Monday tune: once each style has 3+ posts at least 3 days old, the best one gets 60% of future picks. The other 40% keeps testing. |

Hook styles:
- Daily and breaking: `number` ("Anthropic just rocketed 12.8% today"), `question` ("Did you see what Anthropic did today?"), `owned` ("If you owned Anthropic today, you just made 12.8%").
- Lessons: `claim` (the topic's own hook), `question` ("Do you actually understand the P/E ratio?"), `mistake` ("Most beginners get this wrong").

## For the posting step (account-setup thread)
- Copy `kind` and `hook_style` from the video folder's meta.json into each post's state entry (`slot_posts`).
  ab_review.py reads them there.
- Run after tune.py on Mondays: `bash scripts/save_state.sh python3 pipeline/ab_review.py state/state.json`
- Load state before rendering (scripts/load_state.sh) so the generators read the current weights from state/state.json,
  or point `RECAP_STATE` at it. `HOOK_STYLE=number` forces a style.
- Breaking videos: to get the loop, keywords and hook tests, build with `python3 pipeline/make_video.py episode.json OUT`
  and use the same three styles with kind "breaking".

## What the official Instagram API can't do (do these by hand in the app if you want them)
- **Trending or licensed music from Instagram's library.** The API posts only the audio inside the file (here, the voice plus original music made in code).
  To add a trending sound, open the posted Reel's draft flow in the app. In practice that means posting that video by hand instead.
- **Trial Reels** (shown to non-followers first): app only.
- **Pinning a comment**, replying with a video, and adding stickers, polls or quiz stickers: app only.
- **Instagram's own auto-caption and text tools:** app only. The burned-in subtitles cover this.
- **Choosing a cover in the app's editor:** the API can only take a frame time (`thumb_offset`) or a cover image URL.
  Frame 1 is designed as the cover, so leaving `thumb_offset` at 0 works.

## Not used, on purpose
No bought views or followers, bots, engagement pods, follow/unfollow or comment automation. Instagram detects these and
suppresses new accounts.
