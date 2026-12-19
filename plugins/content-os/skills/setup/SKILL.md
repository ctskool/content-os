---
name: setup
description: First-time setup for Content OS. Shows the creator every module as a checklist they can untick, interviews them, writes their profile (niche, audience, search phrases, news feeds, call to action), walks them through only the accounts their chosen modules need, one at a time, checks that everything works, and runs their first radar scan. Use when someone types /content-os:setup, says "set up content os", "onboard me", "connect my accounts", "add my YouTube key", "connect Instagram", "turn on trial reels", "switch off a module", "change my niche", or when another Content OS skill finds no profile.json.
---

# Setup

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder (Claude Code fills it in).
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md` says where every file lives; read it first. Call scripts by full path, in
quotes: `python "${CLAUDE_PLUGIN_ROOT}/scripts/check.py"`. On a Mac, use `python3` if `python` is not found.

Assume the creator has never made an API key or edited a settings file. One step per message. Say what the step
is for before asking for anything, wait for the answer, and confirm what you wrote before moving on. Tell them at
the start: about 15 minutes for the core, the only thing they must create is one free Google key, and
connecting Instagram (only if they want the posting and results modules on it) is a separate 20 to 30 minutes
they can do later.

If `profile.json` already exists in the workspace, do not start over. Run the checker (Step 6), show what is set
and what is missing, and ask which part they want to change.

## The rule about keys

**Never ask the creator to paste a key into the chat, and never read a key back to them.** Keys go in one file,
`~/.content-os/.env`, which they open and edit themselves. You create the file, open it for them, and afterwards
run the checker, which only ever says "found", "missing" or "works". If they paste a key into the chat anyway,
tell them to delete that key and make a new one, because chat history is not a safe place for it.

## Step 0: Check the computer

Run `python --version` (then `python3 --version`). Content OS needs Python 3.10 or newer and nothing else. If it
is missing or older, stop and walk them through it:
- python.org/downloads, the big button. On Windows, tick **"Add python.exe to PATH"** on the installer's first
  screen. Then close and reopen the Claude app so it can see Python, and check again.

## Step 1: The workspace

Everything Content OS makes for them lives in one folder: briefs, radar reports, scripts, the hook bank.

Use the folder they opened Claude Code in, unless it is their home folder or a code project, in which case
suggest `Documents/content-os` and make it. Then write the folder's full path, on one line, to
`~/.content-os/home.txt` (create `~/.content-os/` if needed). Tell them: "Start every content session in this
folder."

## Step 2: Pick your modules

Content OS is eight modules. Everything is on to begin with; they switch off what they don't want. Nothing is
lost by switching one off: the skill stays installed and they can turn it on later by asking.

First show the whole list in one message, exactly as a ticked checklist, each with its one-line description:

```
Find and plan
[x] Morning intel    One brief a day: what happened in your niche and a scored list of what to make.
[x] Outlier radar    Small channels beating their own usual numbers, long videos and Shorts.

Write
[x] Script           The words you record, short or long, with the hook bank that learns which openings work.

Post
[x] Trial reels      Post several versions of one video to Instagram as trial reels. Needs your Instagram connected.
[x] Tool post        A written companion for the thing your video covers, plus the comment keyword that sends
                     people to it. A template you edit to point at your own community, newsletter or blog.
[x] Crosspost        Takes the version that won and prepares it for your other platforms. A template you edit.

Learn
[x] Winner check     A day and a week after you post: did it beat your usual, and which opening was it.
                     Works with your YouTube key, your Instagram, or both.
[x] Dashboard        One page with every video, its numbers and which openings are winning. Needs winner check.
```

Then ask which to switch **off**. If you have a multiple-choice question tool that allows several answers, use
it: one question per group (Find and plan, Write, Post, Learn), each option a module with its description,
worded "Switch off any of these? Leave all unselected to keep them." Choosing nothing keeps everything. If you
have no such tool, ask them to reply with the names to switch off, or "keep all".

Rules:
- Dashboard cannot stay on without winner check. If they switch off winner check, switch off dashboard too and
  say so.
- If they do not post on Instagram at all, suggest switching off trial reels, and tell them winner check still
  works on YouTube alone.
- Repeat the final list back in one line each ("On: ... Off: ...") before saving.

Save the result in `profile.json` under `modules` (keys in `CONTRACTS.md`). Every later step in this setup
skips what a switched-off module would have needed, and says nothing about it.

When they come back later to change this ("switch off crosspost", "turn on trial reels"), change the one flag,
and for a module being switched on run its account step from Step 5 and its template step from Step 7.

## Step 3: Who you are

Ask in one message:
1. Their name or handle, and where they post (YouTube, Instagram, TikTok). Their own handles, so research can
   leave their own posts out.
2. Their niche in one sentence, and who it is for. Push for specific: "people who just bought their first
   espresso machine", not "coffee lovers".
3. Do they make short videos, long videos, or both?
4. What they want a viewer to do at the end: comment a keyword to get something, click a link, follow.

Write `profile.json` in the workspace from `${CLAUDE_PLUGIN_ROOT}/profile.example.json`, filling `creator`,
`niche.one_line`, `niche.audience`, `formats` and `cta`. Replace every example value; leave nothing about
espresso behind.

## Step 4: What to watch

Skip this whole step if morning intel and outlier radar are both off. This decides what the radar and the brief can find, so do it with them, not for them.

1. **Search phrases.** Propose 4 to 6 phrases a viewer in their niche would type into YouTube
   (`radar.queries`), 3 or 4 broader one-or-two-word ones for Shorts (`radar.shorts_queries`), and 3 or 4 for
   the brief's YouTube table (`intel.youtube_queries`). Show them and let them edit. Each phrase costs 100 of
   the 10,000 free daily units, so keep the total under about 12.
2. **Niche words.** 8 to 20 words that show up in titles in their niche (`niche.terms`), and a few that mark
   something off-topic (`niche.exclude_terms`). A video whose title has none of the niche words is dropped, so
   include the obvious ones.
3. **News.** Ask which sites, blogs or newsletters they already read for their niche. Find each one's RSS or
   Atom feed yourself (try `/feed`, `/rss`, `/feed.xml`, or look for the feed link on the page) and put the ones
   that load in `intel.news_feeds` as `{name, url}`. Three to six is plenty. If they read nothing, propose a few
   well-known sources in the niche and check them.
4. **Tech niches only.** If their niche is software, AI or developer tools, switch on `intel.sources.hn` and
   `intel.sources.github` and fill `intel.hn_keywords` and `intel.github_keywords`. For any other niche leave
   both off.
5. **Short-form search.** Write `short_form_search.query` (one sentence describing the niche's posts) and
   `short_form_search.audience_query` in exactly this shape:
   `Culture/Region: ...; Global: <true|false>; Demographics: ...;`

## Step 5: Accounts

Work out which rows apply from the modules they kept, show them only those rows, and go through them one at a
time, in this order. For each: say what it unlocks, what it costs, and how long it takes, then let them choose
to do it now or later. A module whose account is not connected stays on but tells them what is missing when
they use it.

| Account | Needed by | Cost | Time |
|---|---|---|---|
| Google (YouTube Data API key) | outlier radar, morning intel's YouTube table, winner check on YouTube | free | 5 min |
| Their YouTube channel id | winner check on YouTube | free | 1 min |
| Instagram (a Meta app and token) | trial reels, winner check on Instagram | free | 20 to 30 min |
| GitHub token | morning intel's GitHub source, tech niches only | free | 3 min |
| vidIQ connector | Instagram and TikTok in morning intel's short-form section | paid vidIQ plan, credits per search | 2 min |
| An editor | turning a recording into a finished video | free, open source | separate install |

Tool post and crosspost need no account: they are templates (Step 7).

### The YouTube key (about 5 minutes)

First make the file and open it:
1. Create `~/.content-os/.env` if it does not exist, containing exactly:
   ```
   YOUTUBE_API_KEY=
   GITHUB_TOKEN=
   ```
2. Open it in a plain text editor for them: `notepad "%USERPROFILE%\.content-os\.env"` on Windows,
   `open -e ~/.content-os/.env` on a Mac. Leave it open.

Then give them these steps one or two at a time, and wait for "done" between them:
1. Go to **console.cloud.google.com** and sign in with any Google account. Accept the terms if asked. No card
   is needed.
2. At the top, click the project picker, then **New project**. Name it anything ("content-os") and click
   **Create**. Make sure the new project is the one selected at the top.
3. Open the menu, then **APIs & Services**, then **Library**. Search for **YouTube Data API v3**, click it,
   click **Enable**.
4. Go to **APIs & Services**, then **Credentials**. Click **Create credentials**, then **API key**. A box shows
   the key.
5. Copy the key, switch to the text file, and paste it right after `YOUTUBE_API_KEY=` with no spaces and no
   quotes. Save the file and close it.
6. Back in Google's box, click **Edit API key** (or the key's name), and under **API restrictions** choose
   **Restrict key**, tick **YouTube Data API v3**, and save. This means the key can do nothing else if it leaks.

Then run the checker (Step 6) and read them the `youtube key` line. If it says the API is not switched on, they
missed step 3. If it says the key is not valid, they copied it with a space or a quote.

Google's screens change. If a button is not where these steps say, ask them what they see and guide from that.

### Their YouTube channel id (only if winner check is on and they post on YouTube)

Winner check reads the public numbers on their own channel with the same key. It needs the channel id, which
starts with `UC`. Ask for their channel's address or handle and find the id yourself: with the key in place,
`https://www.googleapis.com/youtube/v3/channels?part=id&forHandle=<handle>` returns it (call it through a
small Python one-liner that reads the key with `common.env`, never by putting the key in a command you show).
Or they can copy it from YouTube Studio: **Settings**, **Channel**, **Advanced settings**. Save it as
`creator.youtube_channel_id`.

### Instagram (only if trial reels is on, or winner check is on and they post on Instagram)

This is the long one, so ask first: "Do it now, or later?" If later, move on; trial reels and the Instagram
half of winner check will say "Instagram is not connected yet" until it is done.

Follow `${CLAUDE_SKILL_DIR}/accounts/instagram.md` step by step. It covers what kind of Instagram account they
need, making the Meta app, the token, where each value goes in `~/.content-os/.env`, and a read-only check that
posts nothing. The rule about keys applies in full: they paste the values into the file themselves.

Trial reels also needs two free programs on their computer, `ffmpeg` and `cloudflared`. The checker says
whether each is installed; if one is missing, walk them through installing it (on Windows offer
`winget install Gyan.FFmpeg` and `winget install Cloudflare.cloudflared`; on a Mac `brew install ffmpeg
cloudflared`), then check again.

### The GitHub token (only if the github source is on)

Without a token GitHub allows a small number of searches an hour, which is usually enough for one brief a day.
Offer the token only if the checker or a brief reports a rate limit:
github.com, then **Settings**, **Developer settings**, **Personal access tokens**, **Fine-grained tokens**,
**Generate new token**, with "Public repositories (read-only)" and no other permissions. They paste it after
`GITHUB_TOKEN=` in the same file.

### vidIQ (optional)

YouTube Shorts are covered by the radar for free. Instagram and TikTok are not open to free tools, so the brief
reads them through the vidIQ connector when it is connected. If they have a vidIQ plan and want this, they add
the vidIQ connector in the Claude app's connector settings and sign in there. You cannot do that step for them.
Each brief makes one search, which costs vidIQ credits. If they skip it, the brief says "Instagram and TikTok:
not connected" and carries on with Shorts.

### An editor (optional)

Content OS stops at the words. To turn a recording into a finished short or long video inside Claude Code, the
open-source editor at github.com/ctskool/claude-edit installs on its own with one command; its README has the
steps. Mention it once and move on.

## Step 6: Check everything

Run:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/check.py"
```
Read the result back as a short list in plain words: what works, what is switched off by choice, what still
needs doing. Fix anything marked `error` with them before going on. A feed that does not load gets replaced or
removed from the profile.

## Step 7: The hook bank and the templates

If `hook-bank.md` is not in the workspace, copy `${CLAUDE_PLUGIN_ROOT}/skills/script/hook-bank-template.md`
there under that name. Tell them in two sentences what it is: a list of ways to open a video, and a log of
which openings worked for them, which fills in as they post.

For each of these modules that is on, copy its template into `<workspace>/templates/` unless a file of that
name is already there (never overwrite one; it is theirs):
- tool post: `${CLAUDE_PLUGIN_ROOT}/skills/tool-post/tool-post-template.md` to `templates/tool-post.md`
- crosspost: `${CLAUDE_PLUGIN_ROOT}/skills/crosspost/crosspost-template.md` to `templates/crosspost.md`

Then make each one theirs, a few questions at a time, and write their answers into the file:
- **Tool post:** where does a write-up go (a community, a newsletter, a blog, a shared doc)? Do they use a
  comment-keyword tool, and which? Is there anything they never want linked?
- **Crosspost:** which other platforms do they post on, and does anything differ per platform (length, tone,
  hashtags, a link in the text or not)? Switch off the destinations they don't use.

Tell them these two files are theirs to edit at any time, in plain words, and that the skills follow whatever
the files say. If they'd rather not decide now, leave the defaults: both work unedited and write drafts and
checklists into `posts/` without publishing anything.

## Step 8: First run

If outlier radar is off or the creator deferred the YouTube key, skip to the next step.
Otherwise run the radar so they see something real:
```
python "${CLAUDE_PLUGIN_ROOT}/scripts/radar.py"
```
Open the page it prints on its `page:` line (`radar/YYYY-MM-DD.html`) in their browser, and show them the three most interesting results in a sentence each: who, what, how
far above that channel's usual. If it found nothing, say so and suggest one broader search phrase.

## Step 9: What to type from now on

End with the lines for the modules they kept, in the order of a working day, in their words where you can:
- `/content-os:morning-intel` on demand for one brief with a scored content plan. When radar is enabled,
  show how to open the visual radar from that plan.
- `/content-os:outlier-radar`: the radar on its own, any time.
- `/content-os:script <idea>`: the words to record, short or long.
- `/content-os:trial-reels`: post the finished versions as trial reels, after they approve the caption.
- `/content-os:tool-post`: the written companion and the comment keyword.
- `/content-os:winner-check` the next day, and again a week later: did it beat their usual.
- `/content-os:crosspost`: take the winner to their other platforms.
- `/content-os:dashboard`: everything on one page.
- `/content-os:setup`: change the niche, switch a module on or off, or connect an account later.

Then list anything still to do ("Instagram is not connected yet: say 'connect Instagram' when you have half an
hour"). Offer to run their first morning brief now, or their first script if morning intel is off.
