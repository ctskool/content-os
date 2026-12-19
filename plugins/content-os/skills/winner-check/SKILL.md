---
name: winner-check
description: A day after the creator posts, and again at 7 days, read how each of their own videos did on Instagram and YouTube - which version did best (the one to crosspost), whether it beat their usual numbers for that kind of post, and whether the 24-hour call held up at a week - then log it in the hook bank so later scripts learn which openings work. Use when someone types /content-os:winner-check, says "which one won", "how did yesterday's video do", "was it a real winner", "check my results", "how did it do after a week", "what should I crosspost", or asks why a video did well. Reads numbers only; posts nothing.
---

# Winner check

Two jobs. A day after posting: say which version to crosspost and how the video did against the creator's own
usual. At a day and again at 7 days: write down what happened in the hook bank, so `/content-os:script` and the
morning brief's Shorts ideas lean on openings that have actually worked for this creator. It only reads.
Crossposting is `/content-os:crosspost`, and only after the creator says which.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where every file lives (the ledger, the snapshots, the
hook bank) is in `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`. On a Mac, use `python3` if `python` is not found.

## 0. Is the module on?

Read `<workspace>/profile.json` (`python "${CLAUDE_PLUGIN_ROOT}/scripts/run_intel.py" --where` prints where the
workspace is). If there is no profile, tell them to run `/content-os:setup` and stop.
If `modules.winner_check` is `false`, say the winner-check module is switched off, offer to switch it on (set the
flag to `true`, then walk through its account step from `/content-os:setup`: a YouTube key and channel id, an
Instagram token, or both), and do nothing else until they say yes. A missing flag counts as on.

## 1. Collect, then read

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/collect.py"
python "${CLAUDE_PLUGIN_ROOT}/scripts/winner.py"
```

`collect.py` snapshots the numbers of every post from the last 30 days on each platform it has keys for (YouTube:
`YOUTUBE_API_KEY` and `creator.youtube_channel_id`, about 3 quota units; Instagram: the token from setup) and prints
one line per platform: `ok` with a count, `off` with the reason, or `error` with the reason. It skips a platform
collected in the last 3 hours. If both are `off`, say what is missing in one line, point to `/content-os:setup`, and
stop.

`winner.py` shows videos posted in the last 3 days plus any whose 7-day read is due now. `--days 14` looks further
back, `--json` gives the same as data, and `--backtest` counts, over every video, how often a win at 24 hours was
still a win at 7 days. Its docstring explains the method. In short:

- A **video** is every post of one piece of work on one platform: the posts sharing a ledger `group`, or else the
  same caption or title. Several trial versions of one edit are one video.
- Each post is read twice: the snapshot nearest **24 hours** after posting and the one nearest **7 days**.
- Posts are only compared with posts of the **same platform and the same kind, at the same age**:
  - Instagram **trial versions** at 24 hours, against the creator's other videos' trial versions.
  - The Instagram **feed version** at 7 days, against other feed versions at 7 days. A reel posted straight to the
    feed also gets a 24-hour read, against other straight-to-feed reels.
  - YouTube **Shorts** against Shorts, **long videos** against long videos, at 24 hours and at 7 days.
- **Usual** is the middle of the creator's other videos of that kind from the 30 days before (90 days if 30 hold
  fewer than 8). **Beat usual** is the top quarter of those. **Above usual** is 1.5x the usual or more without
  reaching the top quarter. With fewer than 8 earlier videos there is **no usual**, and the tool says so.

A new creator has no history: the numbers start the day `collect.py` first runs, and a video posted more than two
days before that never gets a 24-hour reading. Say so plainly when the tool prints "Not enough history yet", give
them the count ("3 of 8"), and tell them each video they post from now on adds one.

## 2. Tell them, plainly

For each video with a reading: the views, how it did against their usual for that kind of post, the result in the
tool's words, and for Instagram the share who left in the first 3 seconds beside their usual (lower is better).
At 7 days, how it did then. Then name the best version for crossposting, if the video has several. Keep four
things straight when you say it:

- **The best version is for crossposting, not a verdict on looks.** Versions of one edit differ several times over
  by luck. Never tell them a look, colour or style "wins" from one video.
- **Never set a feed number beside a trial number as if they were the same thing.** A version on the feed is shown
  to followers too and gets far more views. Say which kind of post every multiple belongs to.
- **A version on the feed is not judged at 24 hours.** When a trial version reached the feed, give its views, say
  it is judged at 7 days, and name the date the tool prints.
- **Say how many videos a comparison rests on.** The tool prints it ("10 videos from the 30 days before"). When it
  is close to the minimum of 8, say the result is loose.

Then ask which best version they want crossposted. On their yes, hand that post's link to
`/content-os:crosspost`.

## 3. Log it in the hook bank

The hook bank is `<workspace>/hook-bank.md`. If it is missing, copy
`${CLAUDE_PLUGIN_ROOT}/skills/script/hook-bank-template.md` there first. For each video with a day or week reading, update the existing
entry or add it once. Write “no snapshot” for a missed day-one window even if week-one data exists.

1. **Find the pattern.** Use the ledger's `hook_pattern` when the tool prints one ("Hook: ..."). Otherwise read the
   opening line from the script in `<workspace>/scripts/`, or ask the creator what they said first, and match it to
   a row in the Patterns table. If none fits, add a row in the same style, with the shape written from their words
   and "not posted yet".
2. **Add one row** to the Results log:
   - Posted: the date. Video: the title. Pattern: the pattern name. Kind: Instagram trial, Instagram feed, Short or
     long video.
   - Views at 1 day: the 24-hour figure the tool judged (for Instagram trial sets, the typical trial version).
   - Views at 7 days: for Instagram, "on feed, due <date>" when a version reached the feed, "stayed a trial" when
     none did and the week is up; for YouTube, "due <date>". Fill it in when the 7-day read comes.
   - Result: the tool's words with the multiple ("Beat usual, 2.4x"), or "No usual yet (3 of 8)".
3. **Update the pattern's count** in the Patterns table's last column: "2 of 5" means 2 of the 5 videos judged with
   that pattern beat usual. Only judged videos count. A video with no usual yet is logged but not counted.
4. **Come back at 7 days.** When the tool shows a 7-day reading for a video whose row says "due", fill in the
   figure. If the result changed (a win at 7 days after an ordinary first day, or a 24-hour win that did not hold),
   change the Result cell and the pattern's count, and tell the creator.

For a video that beat usual, look for what is actually different about it before writing anything down: fewer
people leaving in the first 3 seconds than usual, more saves and shares, the payoff on screen in the first second,
a topic riding something that week. Say it as an observation with the numbers. It goes under "Leads, not rules
yet" only when several videos point the same way, and the line says how many.

A sponsored video is logged like any other, marked as sponsored, and left out of a pattern's count when the sponsor
wrote the hook.

## Repeat checks

When a scheduled check has been explicitly configured, report only new or changed readings. Match the existing
row by platform and post or group, date and title. Update it in place, and count each judged video once.
If the opening cannot be identified, flag it for review instead of guessing. Keep early snapshots provisional
until the video is at least 24 hours or 7 days old, respectively. Recheck at the next run. Report the age
of the snapshot when it differs from the target. Never publish, crosspost or change a trial's visibility
during an analytics run. Installing the plugin does not create a recurring job.

## 4. Show the page, if they want it

`/content-os:dashboard` builds the same numbers as one page. Offer it in one line after the report.

## Where the loop closes

- `/content-os:script` reads the hook bank before it writes a hook.
- The morning brief checks the Results log for topics already covered before it ranks ideas in either format.
- Other creators' results never go in these counts. They are the creator's own videos only.
