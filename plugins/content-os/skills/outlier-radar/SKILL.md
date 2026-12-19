---
name: outlier-radar
description: Scan YouTube for recent videos and Shorts from small channels in the creator's niche that are beating that channel's own usual numbers. Runs as the first step of the morning brief, or on demand. Use when someone types /content-os:outlier-radar, says "run the radar", "any new outliers", "what's popping off in my niche", or asks which small channels are breaking out.
---

# Outlier radar

A video from a small channel that does several times that channel's usual numbers is a sign the topic or the
opening is pulling, not the channel's size. The radar finds those in the creator's niche.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where files live is in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`.

## Run it

Check `<workspace>/profile.json` first. If `modules.outlier_radar` is false, stop and offer to enable it
through `/content-os:setup`. The separate `intel.sources.radar` switch controls only the morning brief.
If they just want to **see** the radar, open today's existing HTML page. If only the Markdown exists, rebuild
the page as described below. Run a new scan for fresh results or when there is no report.


```
python "${CLAUDE_PLUGIN_ROOT}/scripts/radar.py"
```

If it says there is no profile or no key, run `/content-os:setup`. A scan appends to
`<workspace>/radar/YYYY-MM-DD.md`. It only reports what it has not reported before, so a second run the same
day usually shows less.

Every run also rebuilds **the page**, `<workspace>/radar/YYYY-MM-DD.html`, from the whole day's report: one row
per video with its thumbnail, channel, views, and a bar for how far above usual it is, with switches for long
videos or Shorts, language, and sort order. The run prints its path on the `page:` line. **Open it for the
creator** (`start "" "<path>"` on Windows, `open "<path>"` on a Mac, `xdg-open` on Linux) and tell them where it
is. The page is what they look at; the markdown file is what the morning brief reads. To rebuild a day's page
without a new scan: `python "${CLAUDE_PLUGIN_ROOT}/scripts/radar_page.py" <YYYY-MM-DD>`.

Then tell the creator what it found, in plain words: the three to five most interesting results, each with who
made it, what it is about, the views, and how far above that channel's usual it is. Say what the results have
in common when two or more share a topic or an opening. A result marked "possible paid views" (huge views, a
tiny channel, almost no likes) is probably an ad; say so and don't build an idea on it.

## What the numbers mean

- **Long videos.** Channels between 200 and 100,000 subscribers, videos from the last 7 days. The headline
  number is views divided by the median lifetime views of that channel's recent videos, so `2.3x` means "already
  2.3 times what this channel's typical video ends up with". Reported at 1.5x or more.
- **`vel`** is views per hour against the channel's usual. It runs hot for young videos, so it is only used to
  catch a video under 48 hours old early. Don't quote it as the result.
- **Shorts.** The same idea against the channel's own recent Shorts, reported at 3x or more with at least 5,000
  views, biggest first. Shorts get views cheaply, so the bar is higher. A huge multiple on a channel with a few
  hundred subscribers says little.
- **Watchlist.** A channel that produces a real outlier is remembered and re-checked every run without a search,
  so its next one is caught within a day. Channels that drift off the niche drop out by themselves.

## Cost

Each search phrase costs 100 of the 10,000 units Google gives free each day; a run is the number of phrases
times 100, plus a few hundred. If the day's units run out, the run stops and reports what it has.

## Tuning

All of it is in the workspace's `profile.json`:
- `radar.queries` and `radar.shorts_queries`: what it searches for. The biggest lever. Phrases a viewer would
  type, not keywords.
- `niche.terms` and `niche.exclude_terms`: a title must contain one of the terms and none of the excluded ones.
  If good videos are being dropped as off-topic, a term is missing.
- `radar.subs_max`, `radar.ratio`, `radar.shorts_ratio`, `radar.shorts_min_views`: how small "small" is and how
  far above usual counts.
- `radar.page_language`: `"en"` opens the page on English titles only; `"all"` on everything. The radar itself
  searches every language either way.

Change these with the creator, say what each change will do, and run the radar again to show the difference.
