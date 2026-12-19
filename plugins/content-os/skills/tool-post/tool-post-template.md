# Tool post template

The tool-post skill follows this file. Your copy lives at `<workspace>/templates/tool-post.md`; edit that one,
not the copy inside the plugin. It works as it is: every section below has a neutral default.

## How to make this yours

Read each numbered section once and change the lines under **Yours** to how you do things. Keep the section
headings as they are (the skill looks for them by name). Anything you leave alone keeps the default. You can
ask Claude to do it with you: "Let's set up my tool-post template."

The idea: when a video covers a tool, product or resource, publish a short written companion where your
audience can get it, and set up a comment keyword that sends people there. The video makes them curious; the
write-up gives them the link, the steps and your take; the keyword turns a comment into a DM with the link.

## 1. Where the write-up goes

**Yours**
- Destination: a Markdown file in `<workspace>/posts/`. You post it yourself.
- Where readers find it: (blank: fill in once you know, e.g. "my newsletter archive", "the Resources section
  of my community", "a public doc linked from my bio")
- Connected for publishing: none

Examples of what people use: a free or paid community, a newsletter, a blog, a public Notion or Google Doc, a
GitHub gist. If Claude has a connector or browser access to it, write "Connected for publishing: <name>" and
the skill offers to post it there after you approve the text. Otherwise it hands you the text and a checklist.

## 2. How the write-up is laid out

**Yours**
- Length: about 1,200 to 1,500 characters. Shorter is better.
- Title: `<Name>: <what it is in plain words>`
- Then, in this order:
  1. The link to the tool (its official page or repository).
  2. One line on why it is worth a look right now, with one true number if there is one (users, stars, price).
  3. **What it is**: two or three sentences, how it works folded in.
  4. **Why it matters**: three or four short bullets.
  5. **What you'd use it for**: three bullets.
  6. **What you need**: one line (account, price, computer, skill level).
  7. **How to start**: the first steps, or a ready-to-paste prompt for an AI assistant if it is that kind of
     tool, written as a paragraph.
  8. A closing line pointing at more of your stuff (leave blank for none).
- Voice: plain and spoken, like your videos. Say plainly whether you have used it yourself.

## 3. Covered-tools list

**Yours**
- Keep a list: yes
- File: `<workspace>/posts/covered-tools.md`
- One line per tool: `- <date> **<Name>** (<tool link>): <one line on what it is> | keyword: <KEYWORD> | write-up: <link or file>`

Some creators keep this as a public "everything I've covered" page. If yours is public, say where under
"Where readers find it" in section 1, and the skill adds the line in both places. Write "Keep a list: no" to
skip it.

## 4. Comment keyword automation

**Yours**
- Tool: none
- Platforms: Instagram
- Keyword: the tool's name as one word, in capitals in captions (`NOTION`, `RAYCAST`)
- Ask people to follow first: no
- DM text: `Here's the <Name> write-up: what it is, why it's worth a look, and how to start. <link>`
- Follow-up DM (if your tool sends one when nobody taps): `Still want the <Name> write-up? It's here: <link>`
- Public reply to the comment: `Sent! Check your DMs.`

With "Tool: none", the skill still writes the keyword, the DM text and a checklist, so you can set it up by
hand or reply to comments yourself. If you use a comment-automation tool (ManyChat, for example, or your
platform's own), write its name, how you usually make a new automation (for example "duplicate my template
automation and change the keyword and the link"), and whether Claude can reach it ("connected through the
browser" or "not connected").

## 5. Never link

**Yours**
- The DM links to the write-up only, not straight to the tool, so people get your notes and steps with it.
- No affiliate or paid link unless the write-up says so in plain words.
- No link shorteners or tracking links you did not make yourself.
- (add your own: competitors, a paid product you don't want in free posts, anything else)
