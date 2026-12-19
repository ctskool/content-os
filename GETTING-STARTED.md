# Getting started with Content OS

This guide assumes you have never installed anything in Claude before. Follow it top to bottom. It takes about
20 minutes, and you only do it once.

## What you need

- **A paid Claude plan** (Pro or higher). The free plan does not include Claude Code.
- **A computer** running Windows 10/11 or a Mac.
- **A Google account.** Any one. You will make one free key with it.
- An idea of your niche in one sentence, and a few sites or creators you already follow in it.

## Step 1: Install the Claude desktop app

1. Go to **claude.ai/download**, download the app and install it. Sign in.
2. At the top of the app, click the **Code** tab. This is Claude Code: the version of Claude that can work
   with files on your computer.

## Step 2: Make a folder for your content

1. Make a new folder somewhere easy to find, for example `Documents/content-os`.
2. In the Code tab, choose that folder as the one to work in.

Every time you work on content, start a session in this same folder.

## Step 3: Install the plugin

A plugin is a pack of skills. In the Code tab, paste this message and press Enter:

> Install the content-os plugin from the GitHub marketplace `ctskool/content-os` for my user, then tell me how
> to check it worked.

If Claude asks for permission to run a command, allow it.

**Check it worked:** close and reopen the Claude app, start a session in your content folder, and type
`/content-os` in the message box. You should see a list that starts with `/content-os:setup` and includes
`/content-os:morning-intel`, `/content-os:script` and `/content-os:winner-check`.

## Step 4: Run setup

Type `/content-os:setup` and answer the questions. Claude will:

1. Check that Python is installed, and walk you through installing it if not.
2. Show you the eight modules as a checklist, all ticked, with a line on what each does. Untick the ones you
   don't want. Not on Instagram? Untick trial reels. Only want ideas and scripts? Untick the rest. You can
   change this any time by saying "switch off crosspost" or "turn on trial reels".
3. Ask about your niche, who it is for, and what you make.
4. Suggest what to search for and which news sources to read, and let you change them.
5. Walk you through the accounts your modules need, one click at a time. The free Google key takes five
   minutes. Instagram takes about half an hour and can wait: say "later" and come back to it.
6. Fill in the tool post and crosspost templates with you: where your write-ups go, which platforms you post
   on. Skip this and they still work; they just write drafts.
7. Check that everything works and tell you in plain words what is ready.
8. Run your first radar scan so you see real results.

**About the key.** Claude opens a small text file and you paste the key into it yourself. Do not paste a key
into the chat. If you do by accident, delete that key in Google's console and make a new one.

## Step 5: Your first day

- Run `/content-os:morning-intel` for one brief with a ranked content plan. If radar is enabled, open
  **Open the visual outlier radar** inside the plan to browse the thumbnails and filters. The ideas
  link to the original videos behind them. You can open the page again without using more search quota.
- Pick one and type `/content-os:script` followed by the idea.
- Record it and edit it however you edit.
- `/content-os:trial-reels` posts your versions to Instagram as trial reels. It shows you the caption and a dry
  run first and posts nothing until you say yes.
- `/content-os:tool-post` writes the companion post and the comment-keyword checklist.
- The next day, `/content-os:winner-check` tells you whether it beat your usual and logs it in your hook bank.
  It needs about eight earlier videos before it has a "usual" to compare with, and it says so until then.
- Confirm the version you want before `/content-os:crosspost` prepares drafts. Run `/content-os:winner-check`
  again at seven days and open `/content-os:dashboard` to review the results. These are on-demand commands.
  Setup does not schedule checks or posts.

No Instagram connected, or winner check switched off? Just tell Claude how a video did ("the espresso short
got 12,000 views in a day, my usual is 4,000") and it will log the result in your hook bank.

## Troubleshooting

- **`/content-os` shows nothing.** Close and reopen the app. If it is still missing, ask Claude: "Is the
  content-os plugin installed for my user? If not, install it from `ctskool/content-os`."
- **"No profile found".** You are in a different folder from the one you ran setup in. Start the session in
  your content folder, or run `/content-os:setup` again here.
- **The radar finds nothing.** Your search phrases are too narrow, or your niche words are missing an obvious
  one. Ask Claude to "tune my radar" and it will show you what was dropped and why.
- **"Today's free quota is used up".** Google gives 10,000 units a day and resets at midnight Pacific time.
  Fewer search phrases use fewer units.
- **"That module is switched off".** Say "turn it on" and Claude will switch it on and walk you through
  anything it needs.
- **"Instagram is not connected yet".** Type `/content-os:setup` and say "connect Instagram".
- **A key stopped working.** Type `/content-os:setup` and say "check my accounts".
