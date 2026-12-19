---
name: script
description: Write the words a creator records from - a 30 to 60 second short script (hook, what it is, how it works, call to action) or a long-form recording outline (a word-for-word hook of about 60 seconds, then bullets). Reads the hook bank first and names the opening pattern used, so results can be traced back to it. Use when someone types /content-os:script, says "write the script for", "script a short on", "write me a hook", "outline the video", or picks an idea from the morning brief to record.
---

# Script

The creator records straight from this file. A short they read almost word for word. A long video they read the
hook, then talk from bullets. So the test is simple: can they hit record without opening the source themselves,
and will every number they say out loud hold up.

**Paths.** The workspace and its files are defined in `${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`. Read
`<workspace>/profile.json` first for the niche, the audience and the call to action. If there is no profile,
tell them to run `/content-os:setup` and stop.

If `modules.script` is false, stop and offer to enable it through `/content-os:setup`.
For either format, read `hook-bank.md` if it exists. When the creator picks a ranked idea, carry its
sources and angle into the draft. Check them again before recording. For a long video, label the opening
pattern alongside the spoken hook so the results can be traced back to it.

## Read the source today

Counts, prices and "came out yesterday" go stale in a day. Read the article, the product page or the repo
yourself on the day you write, and say at the top of the file what you read and when. Round a number down to a
milestone it has already passed ("over 4,000" at 4,097). If a line only holds on one posting day, say so under
the script. Spell names the way their owners do, and note how to say a hard one.

Never put a number in a script that you did not read at its source today.

## Short (30 to 60 seconds)

People speak about 150 to 170 words a minute, so a short is 85 to 170 words. The shape:

- **Hook: the why.** Why someone scrolling should care, in one or two sentences, with the strongest true number
  in it and the thing's name.
- **What it is.** One sentence.
- **How it works.** What you do and what it does back. One example a viewer can picture lands better than a
  list of features.
- **Call to action.** One line, from `cta.shorts` in the profile.

A "why care" or credibility line fits between how it works and the call to action when it earns its seconds. A
list short is the same idea: hook, then one line per numbered item, then the call to action.

**Hooks.** Read `<workspace>/hook-bank.md` before writing one. Pick the pattern that is honestly true of this
topic, preferring one with wins behind it in the creator's own log, and write the pattern's name beside the
hook so a later result can be traced to it. Give two other hooks, in other patterns, that fit the same body.
If none of the bank's patterns fits, write the hook anyway and add the new shape to the bank's Patterns table
with "not posted yet".

**Their voice.** Write the way they talk: plain, spoken, short sentences, no word they would not say. If the
workspace has earlier scripts in `scripts/`, read one or two first and match them.

**Their rewrites win.** When they change a line or dictate their own version, that is the script. Keep their
words as said, label it their version, and only flag a fact that is off or a length that runs long, with clean
cuts they can make.

**Under the script:**
- word count and seconds, and if it runs long, the cuts in the order to make them
- the two other hooks, each with its pattern
- a recording note: what to show on screen, in the order the lines are said
- the fact check: each spoken number, where it came from, and any wording to avoid
- who to credit in the caption, if the idea or the tool is someone else's

Save as `<workspace>/scripts/<YYYY-MM-DD>-<slug>.md`. A batch of related shorts goes in one file.

## Long-form (recording outline)

- **Top of the file:** who it is for, target length, how it is shot, the source, and a table of sections with
  times.
- **The hook, word for word,** in a quote block, about 60 seconds (roughly 170 words). It names the problem the
  viewer already has, proves it is real, says what this video gives them, shows the payoff early ("from this to
  this"), and ends on the line that leads into section one. Beside it, what is on screen for each part.
- **Everything after the hook is bullets,** not lines. Each section header has a timestamp. Each bullet opens
  with a bold handle they can find at a glance, carries its numbers with their source, and says what is on
  screen and whether that asset exists yet.
- **A sponsor read**, if there is one, is word for word in its own quote block, with its word count and seconds.
- **Wording guardrails:** the places where it is easy to say more than the source does.
- **Close:** one line, from `cta.long_form`.

Save as `<workspace>/scripts/<YYYY-MM-DD>-<slug>-outline.md`.

## After it is posted

When the creator comes back with how a video did, log it in the hook bank's Results log: date, the video, the
pattern its hook used, the views at about a day and about a week, and whether that beat their usual. Then
update that pattern's count in the Patterns table. This is how the bank learns. One video proves little; say so
until a pattern has three or more results behind it.
