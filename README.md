<p align="center">
  <img src="assets/banner.png" alt="Content OS: a content system that runs inside Claude Code" width="100%">
</p>

<p align="center">
  <b>What should I film next? How should I open it? Did it work?</b><br>
  Turn research into a ranked video plan and use your own results to write the next script.
</p>

<p align="center">
  <a href="#install"><img alt="Claude Code plugin" src="https://img.shields.io/badge/Claude_Code-plugin-ff6a3d?style=flat-square&labelColor=0d0d0c"></a>
  <img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10+-ebe8e0?style=flat-square&labelColor=0d0d0c">
  <img alt="Python standard library" src="https://img.shields.io/badge/Python-standard_library-ebe8e0?style=flat-square&labelColor=0d0d0c">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-ebe8e0?style=flat-square&labelColor=0d0d0c"></a>
</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#skills">Skills</a> ·
  <a href="#accounts">Accounts</a> ·
  <a href="#results">Results</a> ·
  <a href="GETTING-STARTED.md">Beginner guide</a>
</p>

## The workflow

Run `/content-os:morning-intel` for **one brief**. It finds breakout videos in your niche,
checks what you already covered and ranks ideas for your audience. Pick one and ask for a recording outline.

```mermaid
flowchart TD
    A["Morning brief<br/>Research + outlier radar + ranked plan"] -->|You pick a topic| B["Script<br/>Hook + recording outline"]
    B -->|You record and edit| C["Publish<br/>Your channel or approved trial reels"]
    C --> D["Winner check<br/>24 hours and 7 days"]
    D -->|You confirm the version| E["Crosspost<br/>Platform drafts"]
    D -->|Log the opening and result| H["hook-bank.md"]
    H -. Topics already covered .-> A
    H -. Openings to try again .-> B
    classDef step fill:#151514,stroke:#858179,color:#ebe8e0
    classDef memory fill:#ff6a3d,stroke:#ff6a3d,color:#0d0d0c
    class A,B,C,D,E step
    class H memory
```

### Inside the morning brief

The **content plan** links to the **visual outlier radar**. Open the page to browse thumbnails,
sort videos and see how far each one rose above its channel’s usual views. Each idea drawn from
the radar links to the original video and suggests a different angle.

> **Example from a fictional home espresso channel**
>
> **16/18 · Can a cheap grinder fix a sour espresso?**<br>
> Two small channels tested grinder settings and reached **4.2×** and **3.1×** their usual views.<br>
> **Your angle** — Keep the beans and machine the same. Change only the grind.<br>
> **Opening** — “I made three shots with the same beans. Only one tasted good.”

Choose a topic and run `/content-os:script`. For long-form video you get a word-for-word opening,
timed sections, talking points, sources and notes on what to show. Record and cut the video with your
editor of choice. [Claude Edit](https://github.com/ctskool/claude-edit) installs separately.

## Install

Start with Claude Code and Python 3.10 or newer. The Python scripts use the standard library.

```
claude plugin marketplace add ctskool/content-os
claude plugin install content-os@content-os
```

Then start a session in the folder you want your content in and type `/content-os:setup`.

[Follow the beginner guide](GETTING-STARTED.md) for a step-by-step walkthrough.

## Skills

One plugin includes eight modules and the [setup skill](plugins/content-os/skills/setup/SKILL.md).
Open any command below to see the instructions Claude follows. The commands run on demand.

| Skill | What you get |
|---|---|
| [`/content-os:morning-intel`](plugins/content-os/skills/morning-intel/SKILL.md) | One brief with news, emerging stories, outliers and a ranked content plan. |
| [`/content-os:outlier-radar`](plugins/content-os/skills/outlier-radar/SKILL.md) | A filterable page of breakout YouTube videos and Shorts. Runs inside the brief when enabled. |
| [`/content-os:script`](plugins/content-os/skills/script/SKILL.md) | A long-form recording outline or a short script with alternate hooks. |
| [`/content-os:trial-reels`](plugins/content-os/skills/trial-reels/SKILL.md) | An Instagram dry run. Publishing requires your approval. |
| [`/content-os:tool-post`](plugins/content-os/skills/tool-post/SKILL.md) | A companion post and comment-keyword checklist. |
| [`/content-os:winner-check`](plugins/content-os/skills/winner-check/SKILL.md) | A comparison with your past videos of the same kind and an entry in your hook bank. |
| [`/content-os:crosspost`](plugins/content-os/skills/crosspost/SKILL.md) | Drafts for the version you confirm. |
| [`/content-os:dashboard`](plugins/content-os/skills/dashboard/SKILL.md) | A local results page with opening patterns and comparisons over time. |

<details>
<summary><b>Choose modules during setup</b></summary>

<p align="center">
  <img src="assets/modules.svg" alt="Setup shows the eight modules as a checklist with everything ticked; you switch off what you don't want" width="100%">
</p>

Change your choices anytime through setup. Tool post and crosspost use editable templates in
your workspace. The defaults prepare drafts and checklists. You control publishing.

</details>

## Results

**At 24 hours**, run `/content-os:winner-check` to see which version is ahead. Confirm the version
before you crosspost. **At seven days**, check again to see how the feed post or YouTube video performed.

<p align="center">
  <img src="assets/dashboard.png" alt="The dashboard: a headline saying how many videos beat your usual this week, and each video placed above or below your usual" width="100%">
</p>
<p align="center"><sub>The dashboard, on a made-up espresso channel. One file, opens from your disk, sends nothing anywhere.</sub></p>

### What changes next time?

Winner check records your opening pattern and the result in `hook-bank.md`. The next plan checks for
topics you’ve already covered. The script skill looks for openings that worked for you.
You keep creative control over the edit.

- Instagram trials are compared with other trials. A feed version is judged against other feed posts at
  seven days. A post published directly to the feed also gets an early comparison with other direct posts.
- YouTube Shorts and long videos have separate histories. Each comparison needs eight earlier videos of
  the same kind. Until then, you see the available numbers without a verdict.
- The brief collects snapshots when winner check is enabled and accounts are connected. Running
  `/content-os:winner-check` performs the analysis. Setup creates no background schedule.

<details>
<summary><b>Optional recurring analytics</b></summary>

If you use a scheduler, start with a daily check in your content workspace. Test a manual check first.
Use this prompt for the scheduled session.

> Run `/content-os:winner-check`. Report only new or changed day-one and week-one results.
> Update existing hook-bank rows in place. Flag missing data for review. Do not post, change
> visibility, crosspost or send messages.

The check uses the nearest available snapshot within 12–48 hours and 6–9 days, respectively.
A daily run can miss the exact hour. Collection starts when you connect an account and run a check or brief.

</details>

## Accounts

| To use | Connect |
|---|---|
| Scripts and drafts | No platform account required |
| Outlier radar and YouTube research | YouTube Data API key |
| YouTube results | The same key and your channel ID |
| Instagram results or trial reels | A professional Instagram account and Meta app. Trial posting also needs FFmpeg, FFprobe and cloudflared. |
| Optional sources | A GitHub token for higher search limits or a paid vidIQ connector for Instagram and TikTok research |

Keep keys in `~/.content-os/.env` on your computer. Enter them there yourself, outside the chat and
your content workspace. The radar page loads thumbnails from YouTube.

**Testing status** · The Instagram publishing and insights integrations have been exercised with
test responses. Verify a dry run and your Meta setup before using them on a live account.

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

See [file formats and data flow](plugins/content-os/CONTRACTS.md).

[Example profile](plugins/content-os/profile.example.json) · [MIT license](LICENSE)
