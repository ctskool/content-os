# Crosspost template

The crosspost skill follows this file. Your copy lives at `<workspace>/templates/crosspost.md`; edit that one,
not the copy inside the plugin. It works as it is: four platforms, all on, and you upload each one yourself with
the file and the text the skill hands you.

## How to make this yours

Go through the sections once. For each platform, set **On** to `yes` or `no`, change how its text should read,
and say how it gets posted. Keep the headings as they are (the skill looks for them by name). To add a platform
(Threads, Facebook, Pinterest...), copy a platform section, rename the heading and fill it in. Ask Claude to do
it with you if you like: "Let's set up my crosspost template."

## Every platform

**Yours**
- Say only what the video says. No feature lists or claims the video does not make.
- If the video is about someone else's tool or idea, name them.
- A comment keyword only works where an automation answers it. On a platform with none, point to the link in
  your bio or the description instead of "comment X".
- Your call to action: use `cta.shorts` from your profile, reworded for each platform as below.

## YouTube Shorts

**Yours**
- On: yes
- Ledger name: `youtube`
- Title: the video's hook as one plain sentence, under 70 characters. No clickbait the video does not pay off.
- Description: two lines on what it is, the link (if there is one to give), one call-to-action line, then two or
  three hashtags.
- Reminder: in YouTube Studio, set **Related video** to a long video of yours on the same subject.
- How it gets posted: you upload it; the skill gives you the file and the text.

## TikTok

**Yours**
- On: yes
- Ledger name: `tiktok`
- Caption: the hook line, one or two lines of what it is, "link in bio" for anything to get (no "comment X" unless
  you have an automation on TikTok), then three or four hashtags.
- If the video itself says "comment X", add a pinned comment that points at the caption or the bio.
- How it gets posted: you upload it; the skill gives you the file and the text.

## X

**Yours**
- On: yes
- Ledger name: `x`
- The post: one line in your own words, the way you would say it. The skill may offer one for you to rewrite.
  No hashtags, no links in the post itself.
- First reply: two lines on what it is and why it matters, then the link or the steps.
- Length: X takes videos up to 2 minutes 20 seconds on a standard account; longer needs a paid plan.
- How it gets posted: you upload it; the skill gives you the file and the text.

## LinkedIn

**Yours**
- On: yes
- Ledger name: `linkedin`
- The post: a short, cleaned-up version of what you say in the video. Hook first, then the what and the why, in
  short paragraphs. No hashtags. No link in the post body.
- First comment: the link, or what to comment if you have a keyword automation on LinkedIn.
- How it gets posted: you upload it; the skill gives you the file and the text.

## Automating this later

This release has no posting code for these platforms: you upload, and the skill keeps the record. To automate
one, a creator would add a small script per platform that takes the folder the skill writes (the video path and
`<platform>.txt`) and posts it through that platform's official API (the YouTube Data API's video upload, the X
API's media upload and post, LinkedIn's posts API, TikTok's Content Posting API) or through a scheduler they
already pay for, then appends the ledger line itself with the id and link the platform returns. Each needs its
own developer app and keys in `~/.content-os/.env`, and the skill's rule stays the same: show the text, get a
yes for that platform, then post. Write the platform's "How it gets posted" line as "script: <name>" once it
exists.
