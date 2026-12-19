---
name: crosspost
description: Take the winning version of a video (named by winner-check, or by the creator) and prepare it for their other platforms - YouTube Shorts, TikTok, X, LinkedIn or whatever their crosspost template lists - with the file, the text for each platform and a checklist, then log what they posted. Use when someone types /content-os:crosspost, says "this one won", "post the winner everywhere", "cross post this", "put this on TikTok and Shorts", or names a trial reel that beat its versions.
---

# Crosspost

Trial reels find the version strangers watch. This takes that one to the creator's other platforms, written the
way each platform reads, and keeps the record so winner-check can compare them later. In this release the
creator uploads each one themselves; the skill hands over the file, the text and a checklist, and logs what they
confirm they posted.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where files live, and the ledger line's shape, are in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`.

## 0. Is the module on?

Read `<workspace>/profile.json`. If there is no profile, tell them to run `/content-os:setup` and stop.
If `modules.crosspost` is `false`, say the crosspost module is switched off, offer to switch it on (set the flag
to `true`, and copy the template as below), and do nothing else until they say yes. A missing flag counts as on.

## 1. Read the template

Read `<workspace>/templates/crosspost.md`. If it is not there, copy
`${CLAUDE_PLUGIN_ROOT}/skills/crosspost/crosspost-template.md` to that path and tell them in one sentence that it
holds which platforms they post to and how each one's text reads, and that they can edit it any time.

Its sections, by heading:
- **How to make this yours**: for the creator; skip it.
- **Every platform**: rules for all of them.
- **YouTube Shorts**, **TikTok**, **X**, **LinkedIn**, and any platform they added: each with **On**,
  **Ledger name**, how its text reads, and **How it gets posted**.
- **Automating this later**: nothing to do; it explains what a script would do.

Only platforms with `On: yes` get text. Their copy wins over anything in this file.

## 2. Find the winner

- If winner-check named a winner in this conversation or its latest report, use it. Otherwise ask which one won,
  as a link, a file or a group name.
- Find its line in `<workspace>/posts/ledger.jsonl`: `file`, `caption`, `group`, `hook_pattern`. Several lines in
  one group are the versions; the winner is the one named. Say back which version you took ("version 2, the
  blue one, posted Tuesday").
- Check the file is still there. If not, ask where it is. Never post a different render without saying so.
- Read what the video says: its script in `<workspace>/scripts/`, or the caption, or ask. The texts describe what
  is in this video and nothing more.
- Check the video against each platform's limits in the template (for example X's length limit). Say plainly if
  one is over.

## 3. Draft every platform, show it, stop

Show all of it in the chat, ready to copy, one block per platform, in the template's order. Follow each
platform's section and the **Every platform** rules. Where a line is the creator's own words (the X post), offer
one and say it is theirs to rewrite.

Then wait. Nothing is posted by anyone until they say yes to that platform's text. Change and show again as
often as they like.

## 4. The folder

After the yes, write `<workspace>/posts/<YYYY-MM-DD>-<group>/`:
- `video.txt`: the full path of the winning file, on one line.
- one text file per platform that is on, named by its ledger name (`youtube.txt`, `tiktok.txt`, `x.txt`,
  `linkedin.txt`): the approved text, with each part labelled (title, description, post, first reply, first
  comment).
- `checklist.md`: one tick box per platform: "Upload `<file>` to <platform> with the text in `<platform>.txt`",
  plus that platform's reminders (Shorts: set the related video; X and LinkedIn: add the first reply or comment
  right after posting). Last box: "Tell Claude the links."

Give them the video as a clickable link and its full path, so they can drag it into each upload page.

If the winner is still only a trial on Instagram and did not move to their followers by itself, remind them they
can share it to their feed in the Instagram app.

## 5. Log what they posted

When they say a platform is up, ask for its link. Append one line per platform they confirm to
`<workspace>/posts/ledger.jsonl`, in the contract's shape:

```json
{"posted_at": "<now, UTC, 2026-01-05T15:02:11Z form>", "platform": "<ledger name>", "id": "<id from the link, or empty>",
 "permalink": "<the link>", "file": "<same file as the winner's line>", "caption": "<the text posted>",
 "group": "<the winner's group>", "kind": "short", "hook_pattern": "<from the winner's line>", "published": true}
```

The id is the last part of the link where there is one (the Shorts id after `/shorts/`, the number after
`/video/` on TikTok or `/status/` on X); leave it empty when the link has none. Log only what they confirm.
Never log a platform as posted because the checklist says so. Read the ledger back to check each line is valid
JSON.

## 6. Report

Which platforms are posted (with links), which are still on the checklist, and the folder's path. Tell them
winner-check can now compare the same video across platforms once each has had about a day.

## Rules

- No posting code runs in this release. If a platform's "How it gets posted" names a tool Claude can reach (a
  connector, a scheduler they use), offer to post there, show exactly what goes where, and post only after a yes
  for that platform. Then read it back.
- One yes covers one platform's shown text.
- Never log a post that has not happened.
