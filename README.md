<p align="center">
  <img src="assets/banner.png" alt="Content OS: a content system that runs inside Claude Code" width="100%">
</p>

<p align="center">
  <b>Find what is working in your niche. Write it. Post it. Learn which openings win. Repeat.</b><br>
  Eight skills for Claude Code that run a creator's whole week, on your own accounts.
</p>

<p align="center">
  <a href="#install"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude_Code-plugin-ff6a3d?style=flat-square&labelColor=0d0d0c"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10+-ebe8e0?style=flat-square&labelColor=0d0d0c">
  <img alt="No dependencies" src="https://img.shields.io/badge/dependencies-none-ebe8e0?style=flat-square&labelColor=0d0d0c">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-ebe8e0?style=flat-square&labelColor=0d0d0c"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#what-you-get">What you get</a> ·
  <a href="#accounts">Accounts</a> ·
  <a href="#how-it-learns">How it learns</a> ·
  <a href="GETTING-STARTED.md">Beginner guide</a>
</p>

---

## The loop

<p align="center">
  <img src="assets/loop.svg" alt="The Content OS loop: fifteen steps from the morning brief to why a video won, feeding back into the hook bank and the content plan" width="100%">
</p>

Every morning it reads your niche and finds the small channels that are breaking out. You pick a topic. It
writes the words. You record. It posts the versions, checks a day and a week later which one beat your usual,
and writes down which opening that was, so the next script starts from what worked for **you**.

People call these "agents". Each one is a skill: a page of instructions Claude follows, plus a few small
scripts. Open any file and read exactly what it does.

## Pick what you want

<p align="center">
  <img src="assets/modules.svg" alt="Setup shows the eight modules as a checklist with everything ticked; you switch off what you don't want" width="100%">
</p>

It installs as one plugin with eight modules. Setup shows them as a checklist with everything ticked. Untick
what you don't want and it skips the accounts those would have needed. Switch any of them on or off later by
asking ("turn on trial reels").

## What you get

| Module | What it does | Needs | You type |
|---|---|---|---|
| **Morning intel** | One brief a day: news in your niche, what is working on YouTube, small-channel outliers, short-form breakouts, running stories it remembers from yesterday, and a scored plan of what to make. | a free YouTube key | `/content-os:morning-intel` |
| **Outlier radar** | Finds videos and Shorts from channels under 100k subscribers that are doing several times that channel's usual numbers, and lays them out on a page with thumbnails and a bar for how far above usual each one is. | a free YouTube key | `/content-os:outlier-radar` |
| **Script** | Writes a 30 to 60 second short, or a long-form outline with a word-for-word hook. Checks every number at its source the day it writes. Comes with the hook bank. | nothing | `/content-os:script <idea>` |
| **Trial reels** | Posts several versions of one video to Instagram as trial reels, after you approve the caption. Dry run first, every time. | your Instagram connected | `/content-os:trial-reels` |
| **Tool post** | A written companion for the thing your video covers, and the comment keyword that sends people to it. | nothing: a template you edit | `/content-os:tool-post` |
| **Winner check** | A day after you post, and again at seven days: did it beat your usual, and which opening was it. Logs the result in the hook bank. | a YouTube key, your Instagram, or both | `/content-os:winner-check` |
| **Crosspost** | Takes the version that won and prepares it for your other platforms. | nothing: a template you edit | `/content-os:crosspost` |
| **Dashboard** | One page: every video, its numbers at a day and a week, and which openings are winning. | winner check | `/content-os:dashboard` |

Plus **setup** (`/content-os:setup`), which asks about your niche, lets you pick modules, walks you through
each account one step at a time, and checks that everything works.

<p align="center">
  <img src="assets/dashboard.png" alt="The dashboard: a headline saying how many videos beat your usual this week, and each video placed above or below your usual" width="100%">
</p>
<p align="center"><sub>The dashboard, on a made-up espresso channel. One file, opens from your disk, sends nothing anywhere.</sub></p>

### Templates, not my accounts

Tool post and crosspost are the two places where every creator's setup is different: your community, your
newsletter, your comment-keyword tool, your other platforms. So they ship as plain-text templates that land in
your content folder as `templates/tool-post.md` and `templates/crosspost.md`. Setup fills them in with you, and
you can edit them in words at any time. The skills follow whatever the files say. Left unedited, they write
drafts and a checklist and publish nothing.

## Install

You need a paid Claude plan (Claude Code is not on the free one) and Python 3.10 or newer. Nothing else gets
installed: the scripts use only what comes with Python.

In Claude Code, paste:

> Install the content-os plugin from the GitHub marketplace `ctskool/content-os` for my user, then tell me how
> to check it worked.

Or in a terminal:

```
claude plugin marketplace add ctskool/content-os
claude plugin install content-os@content-os
```

Then start a session in the folder you want your content in and type `/content-os:setup`.

Never installed anything in Claude before? [GETTING-STARTED.md](GETTING-STARTED.md) goes click by click.

## Accounts

Setup walks you through these. Only the first is required for the core.

| Account | What it unlocks | Cost |
|---|---|---|
| Google key for the YouTube Data API | The radar, the brief's YouTube table, and winner check on your YouTube channel | Free. 10,000 units a day; a normal day uses about 1,500. |
| Instagram, through a Meta app you create | Trial reels, and winner check on your reels | Free. About half an hour, once. Needs a professional Instagram account. |
| GitHub token | More GitHub searches per hour. Tech niches only. | Free |
| vidIQ connector | Instagram and TikTok in the brief's short-form section | A paid vidIQ plan; one search per brief |

Setup only asks for the accounts your chosen modules need, and any of them can wait until later.

Your keys go in one file on your computer, `~/.content-os/.env`. You paste them there yourself. They are never
typed into a chat and never stored in your content folder.

## How it learns

1. The script skill names the opening pattern each hook uses.
2. After you post, winner check reads the numbers a day and a week later and logs the result against that
   pattern. It only ever compares like with like: trial versions against trial versions, feed posts against feed
   posts, Shorts against Shorts.
3. The next script and the next morning brief read the log. Patterns with wins behind them get used more;
   topics you already covered are not pitched again.

It learns words and topics. It does not decide how your videos look.

## Your files

Everything lands in your content folder as plain files you can read, edit and back up:

```
profile.json     who you are, which modules are on, what to search for
hook-bank.md     opening patterns and your results
templates/       tool-post.md and crosspost.md, yours to edit
briefs/          one morning brief per day
scripts/         what you recorded from
radar/           one outlier report per day, as a page to read and a file the brief uses
posts/           what was posted where, plus drafts and checklists
dashboard.html   everything on one page
```

Where every file lives and what shape it has: [CONTRACTS.md](plugins/content-os/CONTRACTS.md).

## The editor

Content OS covers everything except cutting the video. For that, [claude-edit](https://github.com/ctskool/claude-edit)
turns a raw recording into a finished short or long video inside Claude Code. It installs separately.

## License

MIT.
