---
name: tool-post
description: When a video covers a tool, product or resource, write the short written companion the audience can get (what it is, why it matters, how to start), the comment keyword that sends people to it, and a checklist for posting both, following the creator's own tool-post template. Use when someone types /content-os:tool-post, says "do the tool post for X", "write up X for my audience", "set up the keyword for X", or picks a tool from the morning brief to cover.
---

# Tool post

One tool in, three things out: a write-up, a comment keyword with its DM text, and a checklist (or, where the
creator has connected the place it goes, the post itself, after their yes). Everything follows the creator's
template, so the same skill works for a community post, a newsletter section or a public doc.

**Paths.** `${CLAUDE_PLUGIN_ROOT}` is this plugin's folder. Where files live is in
`${CLAUDE_PLUGIN_ROOT}/CONTRACTS.md`.

## 0. Is the module on?

Read `<workspace>/profile.json`. If there is no profile, tell them to run `/content-os:setup` and stop.
If `modules.tool_post` is `false`, say the tool-post module is switched off, offer to switch it on (set the flag
to `true`, and copy the template as below), and do nothing else until they say yes. A missing flag counts as on.

## 1. Read the template

Read `<workspace>/templates/tool-post.md`. If it is not there, copy
`${CLAUDE_PLUGIN_ROOT}/skills/tool-post/tool-post-template.md` to that path, tell them in one sentence that it
holds their settings for tool posts with neutral defaults, and that they can edit it any time.

Its **How to make this yours** block is for the creator; skip it. Follow the rest of their copy, section by
section, by heading:
- **1. Where the write-up goes**: the destination, where readers find it, and whether it is connected.
- **2. How the write-up is laid out**: length, title, the order of parts, the voice.
- **3. Covered-tools list**: whether to keep one, the file, the line format.
- **4. Comment keyword automation**: the tool, platforms, keyword style, DM texts.
- **5. Never link**: what must never be linked.

Where their copy says something different from this file, theirs wins. If a section is missing, use the
plugin template's default for it and mention it once.

## 2. Gather, today

- Read the tool's own page or repository yourself today: what it is, what it needs, its price or licence, and
  any number you will quote (users, stars, version). Round a number down to a milestone it has passed.
- If the morning brief or the radar named it, note why it showed up (new, growing fast) for the "why now" line.
- Ask whether they have used it. If not, the write-up describes what the tool says it does, and says so. Never
  invent a verdict or an experience for them.
- **The keyword.** Per section 4: usually the tool's name as one word. If section 3 keeps a list, check it for
  the same keyword already in use. If their automation tool is connected, check there too.

## 3. Draft everything, show it, stop

In one message, show:
1. **The write-up**, laid out exactly as section 2 says.
2. **The keyword**, and the caption line for the video (from `cta.shorts` in the profile if it names a keyword
   pattern, else "Comment <KEYWORD> and I'll send you the write-up").
3. **The DM text, follow-up and public reply** from section 4, with `<Name>` and `<link>` filled (the link stays
   a placeholder until the write-up is live).
4. **The covered-tools line** from section 3, if they keep a list.
5. Anything unverified: a step you did not run, a claim only the tool's own page makes.

Check every link against section 5 before showing it. Then wait. **Nothing is posted, published or switched on
before a clear yes to what was shown.** A yes covers the text shown, not later changes: show changes again.

## 4. After the yes

Write the files into `<workspace>/posts/<YYYY-MM-DD>-tool-<slug>/`:
- `write-up.md`: the approved write-up.
- `keyword.md`: the keyword, the caption line, the DM, follow-up and public reply.
- `checklist.md`: the manual steps, as tick boxes, in order. By default:
  1. Post the write-up at <where readers find it>; copy its public link.
  2. Put that link into the DM and follow-up texts.
  3. Set up the keyword automation in <tool> for <platforms> (or: reply to comments with the DM text by hand).
  4. Test it: comment the keyword from a second account and check the DM arrives with the right link.
  5. Use the caption line as line 1 when posting the video (`/content-os:trial-reels`).

**Where something is connected** (section 1 or 4 names a tool Claude can reach, through a connector or the
browser): offer to do that step, say exactly what will be posted or switched on and where, and do it only after
a yes to that step. Then read it back (open the post, reopen the automation) and compare it with the approved
text. If a step fails midway, stop and say exactly what is live and what is not. Do not retry a publish blind.
Never switch on an automation that sends a link you have not checked against section 5.

When they give you the live link, put it into `keyword.md` and add the covered-tools line (section 3) to its
file, creating it if needed.

## 5. Report

What exists now and where: the folder, the write-up's link if it is live, the keyword and whether the automation
is on, the covered-tools line, and what is still on the checklist. Suggest the real test: comment the keyword
from a second account.

## Rules

- Publish or automate only through tools the creator has connected, and only after showing the text and getting
  a yes for that step.
- Do not reply to comments on the write-up unless asked; draft replies instead.
- Never bulk-read members, followers or other people's posts anywhere.
