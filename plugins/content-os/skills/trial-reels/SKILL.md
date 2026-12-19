---
name: trial-reels
description: Post one video, or several versions of one video, to the creator's Instagram as trial reels through Meta's official API, with a caption the creator approves first and a dry run before anything goes out. Use when someone types /content-os:trial-reels, says "post this", "post these to Instagram", "put these up as trials", "trial reel this", or hands over video files to post. Every post is a trial reel unless the creator asks for a normal post to followers, for that post.
---

# Trial reels

A trial reel is shown to people who don't follow you first, not to your followers. That makes it a cheap test:
post two or three versions of the same video as trials, and the next day the numbers say which one strangers
actually watched. With the default setting, a trial that does well is moved to your followers by Instagram
itself; the others stay out of your followers' feeds.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where files live is in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`. Call the script by full path, in quotes:
`python "${CLAUDE_PLUGIN_ROOT}/scripts/ig_post.py"` (`python3` on a Mac if `python` is not found).

## 0. Is the module on?

Read `<workspace>/profile.json`. If there is no profile, tell them to run `/content-os:setup` and stop.
If `modules.trial_reels` is `false`, say the trial-reels module is switched off, offer to switch it on (set the
flag to `true`, then walk them through `${CLAUDE_PLUGIN_ROOT}/skills/setup/accounts/instagram.md`), and do
nothing else until they say yes. A missing flag counts as on.

Then run `python "${CLAUDE_PLUGIN_ROOT}/scripts/ig_post.py" --check`. It is read-only. If it says Instagram is
not connected, walk them through `skills/setup/accounts/instagram.md` first. If it warns the token runs out
soon, tell them, and point at that file's "When the token runs out" section.

## The rule

**Trial reels only.** "Post this" means a trial. A normal reel to followers only when the creator asks for one in
their message, for that post. Only then add `--public-reel`. A plan file cannot ask for a public reel by itself.

## 1. Look at the videos

For each file, read what it says: the script in `<workspace>/scripts/` it was recorded from, a transcript, or
ask. The caption must describe what is actually in the video. The script checks length, shape and codec itself.

If they are several versions of one video, check they differ enough. Instagram holds back a new post it sees as
too similar to one already on the account, and then the test tells you nothing. A different opening alone has
been held back; versions that look clearly different all the way through (another colour look or visual style)
have gone through. Say what each version changes, and warn if two differ only in their first seconds.

## 2. Draft the caption, show it, wait

One caption for all versions of the same video, so the only difference between them is the video. The shape:

- **Line 1:** the call to action from `cta.shorts` in the profile, if they use one (for example a comment
  keyword: "Comment DIAL and I'll send you the chart"). If the keyword needs an automation (see
  `/content-os:tool-post`), make sure it exists before this goes out.
- **Body:** one to three short lines on what the video covers, in their words.
- **End:** three or four hashtags that fit.

Show the caption, the list of files, which group they belong to (`--group`, a short name such as
`espresso-dial-in`; the next day's winner-check compares versions within a group) and the hook-bank pattern
the script used, if any. Save the approved caption as `<workspace>/posts/captions/<group>.txt`.

**Nothing is posted until they approve the caption.** If they change it, show it again.

## 3. Dry run, show it

One video:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/ig_post.py" "<video>" --caption-file "<workspace>/posts/captions/<group>.txt" --group <group> --hook-pattern "<pattern>"
```
Several versions: write `<workspace>/posts/plans/<group>.json`
```json
{"group": "<group>", "hook_pattern": "<pattern>", "caption_file": "../captions/<group>.txt",
 "items": [{"video": "<path to version 1>"}, {"video": "<path to version 2>"}]}
```
then run `python "${CLAUDE_PLUGIN_ROOT}/scripts/ig_post.py" --plan "<that file>"`.

Without `--publish` nothing is uploaded or posted. The dry run checks each file against what Instagram accepts,
skips files the ledger shows as already posted, counts trials from the last 24 hours, and, when Instagram is
connected, checks the token and the day's posting limit with Meta (read-only).

Show them the dry run's output: each file's line, any `PROBLEM` or `WARNING`, and the last line. Fix problems
before going on (a video under 3 seconds, a codec Instagram refuses, a missing file).

## 4. Publish, only after a yes for this batch

Ask: "Post these N as trial reels now?" Run the same command with `--publish` only after a clear yes to that
question, for this batch. A yes to the caption is not a yes to post, and a yes last time is not a yes now.

What the script does, so you can explain it: it makes a copy Instagram will take, serves that one file from
this computer through a temporary cloudflared tunnel for the minute Meta needs to fetch it (trial settings are
lost if the file is uploaded any other way), waits for Meta to finish, publishes, reads the post back, and
writes one line per post to `<workspace>/posts/ledger.jsonl`.

## 5. Report

Give each permalink. Before calling them trials, check the output has no `STOPPED`, and that each new ledger line
has `"kind": "trial"` and `"on_feed": false`.

- **`STOPPED: ... NOT a trial`**: Meta put that one in front of followers. Tell them straight away with the link,
  so they can archive it in the Instagram app (the script cannot delete posts). The rest of the batch was not
  posted, on purpose.
- **`STOPPED (trial cap)`**: Meta has a daily cap on trial reels posted through the API. It is not published and
  moves (often about 10 a day, sometimes fewer). The script stops at the first refusal so the rest are not
  uploaded for nothing. Run the same command again in about a day; posted files are skipped. Or they post the
  rest as trials in the Instagram app.
- **`FAILED`** on one file: the others still went. Read the reason to them.

## 6. Tomorrow

Tell them: about a day after posting, run `/content-os:winner-check`. It reads each version's numbers, says which
one strangers watched most, and whether it beat their usual. Run it again at about a week for the settled
numbers. The winner then goes to `/content-os:crosspost` for their other platforms. If the winning trial did not
move to their followers by itself, they can share it to their feed in the Instagram app.

## Good to know

- `--trial manual` makes trials that only go to followers when they choose to in the app. Default is `auto`.
- `--cover-ms 1500` picks the cover frame 1.5 seconds in.
- The script does not add music from Instagram's library. Bake the sound into the video file.
- Instagram allows 100 API posts a day in all; the trial cap is the one that bites.
