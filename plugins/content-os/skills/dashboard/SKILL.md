---
name: dashboard
description: Build and open the creator's results page - one self-contained file showing the last 7 days, every video with its 24-hour and 7-day readings against their usual, their hook patterns with how often each won, and how often the 24-hour call held at a week. Use when someone types /content-os:dashboard, says "show my dashboard", "open my results", "show me how my videos are doing", "build the dashboard", or asks to see the winner-check numbers as a page.
---

# Dashboard

One page of how the creator's own videos are doing. It is built from the same numbers winner-check reads and opens
straight from disk: no server, no account, no internet needed to look at it.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where files live is in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`. On a Mac, use `python3` if `python` is not found.

## 0. Is the module on?

Read `<workspace>/profile.json` (`python "${CLAUDE_PLUGIN_ROOT}/scripts/run_intel.py" --where` prints where the
workspace is). If there is no profile, tell them to run `/content-os:setup` and stop.
If `modules.dashboard` is `false`, say the dashboard module is switched off, offer to switch it on (set the flag to
`true`), and do nothing else until they say yes. A missing flag counts as on. The dashboard needs the winner-check
module's numbers: if `modules.winner_check` is `false`, say so and offer to switch that on too (it needs a YouTube
key and channel id, an Instagram token, or both, from `/content-os:setup`).

## 1. Fresh numbers, then the page

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/collect.py"
python "${CLAUDE_PLUGIN_ROOT}/scripts/dashboard.py" --open
```

`collect.py` adds a snapshot when the last one is over 3 hours old (it prints one line per platform). If both
platforms say `off`, build the page anyway (it explains what is missing) and tell them in one line that
`/content-os:setup` connects an account.

`dashboard.py` writes `<workspace>/dashboard.html` and prints its path, the number of videos and the file size.
`--open` opens it in their default browser. If that does not work where they are, give them the full path to open
themselves.

## 2. Say what is on it

In two or three lines, from the page's headline: how many videos beat their usual this week, the one out in front,
and anything waiting (a 7-day read due, a video not a day old yet). If the page says "Not enough history yet: N of
8", say that plainly: each video is compared with at least 8 of their earlier videos of the same kind, and until
there are 8 the page shows the numbers without a verdict.

What the page holds, if they ask:
- **The headline and the last 7 days:** every video as a tile, lifted above or sunk below the dashed "your usual"
  line. 7 days, 30 days or everything; Instagram, YouTube or both.
- **Every video:** a table with each video's reading at 24 hours and at 7 days, which kind of post each number was
  compared with, and the result. Select a title to see every version.
- **The first 7 days:** each video's views from posting to day 7, and how often a win at 24 hours was still a win
  at 7 days.
- **Hook patterns:** the counts from the Patterns table in their hook bank ("2 of 5"). Winner-check keeps those up
  to date.

The page is rebuilt from scratch each time, so it never needs fixing by hand. Never post or share it anywhere for
them; it holds their own numbers.
