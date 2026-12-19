---
name: morning-intel
description: The creator's morning brief. Fetches what happened in their niche in the last day (news feeds, trending YouTube, small-channel outliers, Shorts, and optionally Hacker News, GitHub and Instagram/TikTok), remembers running stories day over day, and writes one brief that opens with today's 3 moves and ends in a scored content plan of long-form and short-form ideas. Use when someone types /content-os:morning-intel, says "morning brief", "what happened in my niche", "what should I make today", "run my intel", or asks for today's content ideas.
---

# Morning intel

Small scripts fetch the raw material and keep a memory of running stories. You read it all and write one
brief: what changed, what it means, and what to make today. The scripts never need an AI; the judgment is yours.

```
radar --> fetchers (side by side) --> memory build --> optional connector scan --> brief --> memory update
          news hn youtube github       "what changed                                             records today's
          outliers shorts               since yesterday"                                          stories for tomorrow
```

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where every file lives is in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`. On a Mac, use `python3` if `python` is not found.

## Step 0: Read the profile

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/run_intel.py" --where
```

It prints the workspace folder and whether it has a profile. If the profile is missing, tell the creator to run
`/content-os:setup` and stop. Otherwise read `<workspace>/profile.json` and keep it in mind the whole way
through: `niche.one_line` and `niche.audience` decide what matters, `niche.exclude_terms` is noise to drop, and
`formats` decides which half of the plan to write. If `formats.long_form` is false, skip every long-form idea;
if `formats.shorts` is false, skip the short-form scan, the Short-Form Outliers section and the Shorts ideas.

If `modules.morning_intel` is false, stop and offer to enable it through `/content-os:setup`.
A missing flag means enabled. When the radar module or `intel.sources.radar` is off, skip the radar page
and its recommendations. The rest of the brief still works.

## Step 1: Fetch

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/run_intel.py"
```

It runs the enabled outlier radar first (up to 3 minutes), takes a snapshot of connected accounts if
winner check is on, then runs the fetchers together and builds memory. Collecting numbers does not run
the winner analysis or update the hook bank. It prints
one line per source and never fails: a dead source writes `status: error` with the reason. Each source leaves
`<workspace>/cache/YYYY-MM-DD/<source>.json` shaped `{source, status, error, fetched_at, items}`. Status is
`ok`, `stale` (partly worked), `error`, or `off` (switched off in the profile, or its key is missing).

| Source | What it holds | Needs |
|---|---|---|
| news | posts from the creator's own feeds (`intel.news_feeds`), last 3 days | nothing |
| youtube | last 7 days for `intel.youtube_queries` plus 2 queries carried over from yesterday's stories: views, channel subs, `ratio` (views / subs), `vph` (views per hour), `rising` (young and fast for its channel), `outlier` (top by ratio) | `YOUTUBE_API_KEY` |
| outliers | long-form videos from small channels doing several times their own usual views, from today's radar run | the radar |
| shorts | YouTube Shorts doing several times that channel's usual Shorts, same radar run | the radar |
| hn | Hacker News stories matching `intel.hn_keywords` (off unless switched on) | nothing |
| github | repos made in the last 30 days for `intel.github_keywords`, fastest by stars per day (off unless switched on) | optional `GITHUB_TOKEN` |
| memory | running stories, movers, what the creator already made | nothing |

`outliers` with status `ok` and 0 items means the radar ran and found nothing new. That is a result, not a
failure. `stale` means the radar did not run in the last 12 hours; say so and point to `/content-os:outlier-radar`.

## Step 2: Read the caches and the memory

Read every cache file for today. `memory.json` holds one item:

- `stories[]`: each running story with `trend` (new, growing, holding, fading, quiet: today's mentions against
  the last 3 days), `surfaces` (which sources mention it today; more sources means more confirmation),
  `days_running`, `covered_by` (things the creator already made on it), `last_note`, and `signal_score` (0-12).
- `movers.videos` / `movers.repos`: the biggest gains in views or stars since the last run.
- `covered_recent`: what the creator has already made. **Never pitch one of these again.** A real follow-up
  angle is fine if you say it is one.

## Step 3: Short-form scan (optional, connector)

Only when `formats.shorts` is true and the vidIQ connector's `vidiq_instagram_tiktok_outlier_search` tool is
available. If it is not, skip this step and write `short_form: unavailable (no vidIQ connector)` in the status
table. This costs vidIQ credits (5 per call when this was written), so the skill makes **one call per brief,
never more**, and never retries a failed call.

1. One call with:
   - `query`: `short_form_search.query` from the profile
   - `audienceQuery`: `short_form_search.audience_query`
   - `datePostedAfter`: 7 days ago (RFC 3339), `resultsPerPlatform: 10`, `outlierScoreMin: 3`
   - `excludeCreatorHandles`: the creator's own `creator.instagram` and `creator.tiktok`, if set
2. Write `<workspace>/cache/YYYY-MM-DD/short_form.json` as `{source: "short_form", status, error, fetched_at,
   items}`. Each item: `platform`, `handle`, `followers`, `url`, `views`, `multiple` (times that creator's
   median), `median`, `posted`, `concept` (one line), `hook_text` (the on-screen words in the first 3 seconds,
   word for word), `style`, `fluke` (true when the creator's median is under 1,000: a big multiple on a tiny base).
3. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/intel/memory.py" build` again so the scan counts as a confirming source.

If the call fails, write `status: "error"` with the reason and carry on.

## Step 4: Write the brief

Write `<workspace>/briefs/YYYY-MM-DD.md`. A same-day re-run overwrites it. The top three sections are the
whole brief for someone with one minute; everything under the divider is the evidence. Leave out a section whose
source is off, and say so in the status table instead. Write for this creator's audience, in plain words.

```
# Morning Brief - YYYY-MM-DD (Weekday)

## TL;DR
3-5 bullets, biggest story first.

## Today's 3 Moves
1. **Make:** the top long-form idea from the plan, one line, with the date it goes stale.
2. **Short:** the top Shorts idea, one line, with its hook.
3. **Check:** one thing to verify or fix (a source that broke, a claim to confirm, a deadline).
If long-form is off, Make is the second Shorts idea; if Shorts are off, Short is the second long-form idea.
If a slot has nothing real, say so ("Check: nothing today").

## What Changed Since Yesterday
From memory.json, short bullets with numbers side by side:
- New: stories first seen today.
- Growing / Holding / Fading: running stories, with days running and the latest note.
- Top movers: the 3 biggest view or star gains not already listed.
- Already made: stories the creator has covered, so they don't come back as ideas.

---
_Everything below is the evidence._

## Top Story
The one story that matters most to this audience, 1-2 paragraphs, with links and the number worth quoting.

## News
From news.json, grouped by feed. A link on every claim.

## Hacker News
Up to 5 stories with points and comments, one line each on why this audience would care.

## YouTube Radar
Table, at most 10 rows: title (linked) | channel (subs) | views | ratio | vph. Mark outliers (ratio 0.3 or more,
or `outlier` true) and `rising` videos. Then one line on formats several channels are converging on.

### Small-Channel Outliers
Table: title (linked) | channel (subs) | views / age | multiplier | found via. Call out topics that show up
here and in the YouTube table too. Leave out anything marked possible paid views.

### Short-Form Outliers
See below.

## GitHub Radar
The repos this audience would care about, one line each on why, with stars per day.

## Content Plan
[Open the visual outlier radar](../radar/YYYY-MM-DD.html)
### Long-form ideas, ranked by opportunity score
3-5 ideas. Each: working title, score, the first two sentences the creator would say, which findings it rides,
and timing (ride it now, with the date it goes stale, or evergreen).
### Shorts ideas
3-5 ideas. Each: the hook in a named pattern, what it shows, and who broke out with the topic.

## Source Status
| source | status | note |
One row per source, including short_form and memory. Be honest about anything that failed or was off.

_Generated at HH:MM_
```

### Short-Form Outliers

From `shorts.json` (YouTube Shorts) and `short_form.json` (Instagram and TikTok) when present. One source is
enough to write it; say which is missing and why.

- **Clusters first:** a topic that 2 or more creators broke out with this week, on any platform, or that also
  shows up in the long-form tables or the memory stories. One line each: topic, who, the multiples.
- **Hooks:** the 3 to 5 strongest openings, quoted word for word, each with the hook-bank pattern it matches
  or "new shape" when none fits.
- Table, at most 12 rows, flukes and paid views left out: platform | creator (followers or subs) | opening line
  or title (linked) | views | multiple. Then one line counting what was skipped.

### From the radar to the plan

- Use the report date in the link above. Include it only when the radar ran successfully and the
  corresponding HTML file exists. If the page is missing but today's report exists, rebuild it once with
  `python "${CLAUDE_PLUGIN_ROOT}/scripts/radar_page.py" YYYY-MM-DD`. Never spend another search to recover a page.
- Use `outliers.json` for long-form evidence. Under each idea supported by the radar, include the original
  video link, channel, multiple versus that channel's usual views, and a sentence on what this creator
  could do differently. For example, two grinder comparisons might suggest testing one grinder at three settings.
  An idea based on news alone should cite the news. Never invent an outlier to fill a slot.
- The cache looks back 24 hours. The page covers a calendar day. Date any evidence from yesterday.
  Skip paid flags, stale data and failed sources when scoring. If the scan was empty, say so.
- Read `hook-bank.md` if present before ranking ideas for either format. Skip topics already covered unless
  there is a specific new angle. Treat a successful opening as a suggestion for the script. Never add a
  competitor's performance to the creator's counts.

### Opportunity score (on every long-form idea)

`score = signal (0-12) + fit (0-3) + urgency (0-3)`, out of 18.

- **Signal** is the story's `signal_score` from memory.json: 2 per confirming source, then growing +2, new +1,
  fading -2, quiet -3, and -2 if the creator already made it. For an idea with no matching story, work it out
  the same way and say it is an estimate.
- **Fit with what this creator is known for**, judged from the profile's `niche.one_line` and
  `niche.audience`: 3 = squarely what their audience follows them for, 2 = next door to it, 1 = a stretch they
  can make with what they already have, 0 = a cold start.
- **Urgency:** 3 = goes stale within a week, 2 = within 2 weeks, 1 = slow burn, 0 = evergreen.
- Write it as `**Score 14/18** (signal 9 · fit 3 · urgency 2)` and rank by it. Break ties toward topics that
  showed up as small-channel outliers: they prove demand is ahead of supply.

### Shorts ideas and the hook bank

Before writing the Shorts ideas, read `<workspace>/hook-bank.md` if it exists. Its Results log lists the
creator's own posted videos, the opening pattern each used, and whether it beat their usual numbers.

- Don't pitch a short that is already in the log.
- When a pattern has wins behind it and honestly fits the idea, write the hook in that pattern and name it.
  Patterns with no results yet are fine; just don't claim they work.
- A topic that 2 or more creators broke out with this week, and this creator has not made, is the strongest
  kind of Shorts idea. Put those first and say who broke out and by how much. Borrow the topic, and the shape of
  an opening when it fits; never copy another creator's line.
- Other creators' results never change the hook bank's counts. Those are the creator's own videos only.

If the file is missing, carry on without it and suggest `/content-os:script` to start one.

## Step 5: Update the memory

Write `<workspace>/cache/YYYY-MM-DD/stories.json` and run
`python "${CLAUDE_PLUGIN_ROOT}/scripts/intel/memory.py" update "<that file>"`:

```json
{"stories": [
   {"id": "short-stable-id", "label": "Readable name",
    "keywords": ["most specific term first", "another term"],
    "note": "one line: where the story stands today"}],
 "yt_queries": ["search phrase for tomorrow", "another"],
 "covered": [{"title": "What the creator already made", "keywords": ["term"]}]}
```

- **stories:** every story in today's TL;DR, What Changed or Content Plan. Reuse ids from memory.json; make a
  new id only for a genuinely new story. Pick keywords that match video titles and headlines; the first one is
  used to date the story from past briefs. A generic word matches everything, so avoid it.
- **yt_queries:** 2 phrases for tomorrow's YouTube search, from the strongest new or growing stories that the
  profile's own queries miss.
- **covered:** anything the creator tells you they have already made, and any posted video in the hook bank's
  Results log that is not in `covered_recent` yet. Leave it out when there is nothing new.

Stories not seen for 14 days are archived and come back if they return.

## Step 6: Deliver

In chat: the TL;DR and Today's 3 Moves, then a link to the brief. Include a direct link to the same
verified visual radar page when available, so the creator can open it without another scan. Don't paste the whole brief. If a source
failed or is off, say in one line what turning it on would add (for example, a missing YouTube key means no
YouTube Radar and no outliers) and that `/content-os:setup` fixes it.

## Cost

- YouTube: each query costs 100 units of the 10,000 a free key gets per day, so the fetcher uses roughly
  300-800 units and the radar more. Running the brief once a day is fine; don't re-run it all day.
- vidIQ: one short-form call per brief, a few credits each. Nothing else in this skill spends credits.
- News, Hacker News and GitHub are free. A `GITHUB_TOKEN` only adds headroom.
