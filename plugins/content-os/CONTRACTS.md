# Contracts

What every skill and script in Content OS agrees on. Change a path or a shape
here first, then in the code.

## Places

| What | Where |
|---|---|
| Workspace | the creator's folder. Resolved by `scripts/common.py: home()`. |
| Keys | `~/.content-os/.env` (never in the workspace) |
| Workspace pointer | `~/.content-os/home.txt` (one line: the workspace path) |
| Profile | `<workspace>/profile.json` (shape: `profile.example.json`) |
| Hook bank | `<workspace>/hook-bank.md` |
| Briefs | `<workspace>/briefs/YYYY-MM-DD.md` |
| Scripts written by `/content-os:script` | `<workspace>/scripts/YYYY-MM-DD-<slug>.md` |
| Radar reports | `<workspace>/radar/YYYY-MM-DD.md`, and the same day as a page to read: `<workspace>/radar/YYYY-MM-DD.html` |
| Fetcher cache | `<workspace>/cache/YYYY-MM-DD/<source>.json` |
| State | `<workspace>/state/radar.json`, `<workspace>/state/intel.json` |

## Cache files

Every fetcher writes one file through `common.write_result`:

```json
{"source": "news", "status": "ok", "error": "", "fetched_at": "2026-01-05T14:00:00Z", "items": []}
```

`status` is `ok`, `stale`, `error`, or `off` (the source is switched off in the
profile or its key is missing). A fetcher never raises to its caller: it writes
`error` with the reason and exits 0, so one dead source cannot stop a brief.

## Sources

| Source | Script | Needs | Switch in profile |
|---|---|---|---|
| radar | `scripts/radar.py` | `YOUTUBE_API_KEY` | `modules.outlier_radar` and, for the brief, `intel.sources.radar` |
| outliers, shorts | `scripts/intel/fetch_outliers.py` (reads the radar report) | nothing | same |
| youtube | `scripts/intel/fetch_youtube.py` | `YOUTUBE_API_KEY` | `intel.sources.youtube` |
| news | `scripts/intel/fetch_news.py` | nothing (RSS) | `intel.sources.news` |
| hn | `scripts/intel/fetch_hn.py` | nothing | `intel.sources.hn` |
| github | `scripts/intel/fetch_github.py` | optional `GITHUB_TOKEN` | `intel.sources.github` |
| memory | `scripts/intel/memory.py build` / `update` | nothing | always |
| short_form | written by the morning-intel skill from one vidIQ connector search (Instagram and TikTok) | the vidIQ connector | `formats.shorts` |

`scripts/run_intel.py` runs the enabled radar, collects snapshots if winner check is enabled, runs the fetchers side by side, then
`memory.py build`. It works the same on Windows, macOS and Linux.
`run_intel.py --where` prints the workspace and whether it has a profile.

Defaults when a switch is missing from the profile: news, youtube and radar
are on; hn and github are off. Hacker News falls back to `niche.terms` when
`intel.hn_keywords` is empty.

## Memory

`memory.py build` writes `cache/YYYY-MM-DD/memory.json` (running stories with
their trend, the day's movers, and what the creator already made).
`memory.py update <file>` takes the day's `cache/YYYY-MM-DD/stories.json`,
written by the morning-intel skill, and saves it to `state/intel.json` for
tomorrow. Stories not seen for 14 days are archived.

## Rules for scripts

- Python 3.10+, standard library only. No `pip install`.
- Every niche word, query, threshold and feed comes from `profile.json`.
  Nothing about any one creator is written into code.
- Keys are read with `common.env()`. A script never prints a key.
- Skills call scripts as `python "${CLAUDE_PLUGIN_ROOT}/scripts/<name>.py"`.

## Modules

Content OS is eight modules. Setup shows them as a checklist, all ticked, and
the creator unticks what they don't want. The choice is saved in
`profile.json` under `modules`:

| Key | Skill | What it needs |
|---|---|---|
| `morning_intel` | morning-intel | nothing (more with a YouTube key) |
| `outlier_radar` | outlier-radar | `YOUTUBE_API_KEY` |
| `script` | script (and the hook bank) | nothing |
| `trial_reels` | trial-reels | an Instagram professional account and token |
| `tool_post` | tool-post | nothing (it is a template the creator edits) |
| `winner_check` | winner-check | a YouTube key and channel id, or an Instagram token, or both |
| `dashboard` | dashboard | winner_check |
| `crosspost` | crosspost | nothing (it is a template the creator edits) |

A missing key counts as `true`. Every skill reads its own flag first. When it
is `false` the skill says the module is switched off, offers to switch it on
(set the flag, then walk through that module's account step from setup), and
does nothing else until the creator says yes.

## Posts and numbers

| What | Where | Written by |
|---|---|---|
| Posting record | `<workspace>/posts/ledger.jsonl` | trial-reels, crosspost; the creator can add lines |
| Snapshots of the numbers | `<workspace>/state/stats.jsonl` | `scripts/collect.py` |
| Dashboard page | `<workspace>/dashboard.html` | `scripts/dashboard.py` |
| Templates the creator edits | `<workspace>/templates/tool-post.md`, `<workspace>/templates/crosspost.md` | copied in by setup, then theirs |

**Ledger line** (one JSON object per line, one line per posted file):

```json
{"posted_at": "2026-01-05T15:02:11Z", "platform": "instagram", "id": "1789...", "permalink": "https://...",
 "file": "out/espresso-dial-in-v2.mp4", "caption": "...", "group": "espresso-dial-in",
 "kind": "trial", "hook_pattern": "You can now", "published": true}
```

`group` ties versions of one video together (several trial versions, or the
same video on two platforms). `kind` is `trial`, `feed`, `short` or `long`.
`hook_pattern` is the hook-bank pattern the script named, when known.

**Snapshot line** (one per post per collection run):

```json
{"at": "2026-01-06T14:00:03Z", "platform": "instagram", "id": "1789...", "posted_at": "2026-01-05T15:02:11Z",
 "permalink": "https://...", "title": "first line of the caption or the video title", "kind": "trial",
 "views": 1823, "likes": 41, "comments": 3, "shares": 2, "saves": 9, "reach": 1500,
 "avg_watch_s": 11.2, "skip_rate": 0.47, "on_feed": false, "duration_s": 42}
```

Fields a platform does not give are left out, never guessed. `kind` for
Instagram is `trial` while `on_feed` is false and `feed` once it is true or the
ledger says it was posted to the feed. For YouTube it is `short` or `long`.

`scripts/collect.py` runs every collector it has the keys for
(`collectors/youtube_stats.py`: `YOUTUBE_API_KEY` + `creator.youtube_channel_id`;
`collectors/instagram_stats.py`: the Instagram token) and appends snapshots.
`run_intel.py` calls it when the creator runs a brief; winner-check calls it before reading.

`scripts/winner.py` reads the snapshots and the ledger. A post is read twice:
the snapshot nearest 24 hours after posting (between 12 and 48 hours) and the
one nearest 7 days (between 6 and 9). A reading becomes available only after the
post reaches the corresponding age. Earlier snapshots remain eligible for the
nearest-snapshot comparison. Posts are only ever compared with posts
of the same platform and the same `kind`. Videos are grouped by ledger `group`
when there is one, else by identical caption or title.

## Instagram

Keys in `~/.content-os/.env`: `IG_ACCESS_TOKEN`, `IG_USER_ID`, and for renewing
the token `META_APP_ID`, `META_APP_SECRET`. One module talks to Meta:

```python
import instagram
instagram.account()                 # -> (token, user_id), or None when not set up
instagram.call("GET", "/<id>/media", fields="id,caption")   # -> dict; raises instagram.ApiError
```

`ApiError` carries Meta's message and codes and never the token. Nothing else
in the plugin builds a Meta URL. `scripts/ig_post.py` posts through it;
`collectors/instagram_stats.py` reads through it.

## The radar page

When both radar switches are enabled, the content plan links to the dated HTML page when available.
The brief uses the last 24 hours of report entries, which can span two calendar days. The page shows
one calendar day. Only fresh, unflagged results can raise a story’s score. The HTML is for browsing.


`scripts/radar_page.py` turns a day's radar report into `<workspace>/radar/YYYY-MM-DD.html`: one row per video
with its thumbnail, channel, views, and how far above that channel's usual it is. `radar.py` rebuilds it at the
end of every run; it can also be run alone with a date or a report path. The markdown report stays the source of
truth and is what `intel/fetch_outliers.py` reads. `radar.page_language` in the profile is `"en"` to open the
page on English titles only, anything else to open on every language; the page has a switch either way.
