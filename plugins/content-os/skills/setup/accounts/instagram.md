# Connecting Instagram

Setup follows this file when the creator turns on trial reels or winner-check with Instagram. It is written for
someone who has never opened Meta's developer site. Give it one or two steps at a time and wait for "done".

Tell them first: about 20 to 30 minutes, free, done once. It lets Content OS post trial reels to their own
Instagram and read their posts' numbers. Nothing is posted while connecting, and every post later needs their
yes. Meta moves these screens around; whenever a button is not where this says, ask Claude what you see.

**The rule about keys still holds.** The token and the app secret go into `~/.content-os/.env`, typed or pasted
by the creator into the file. Never ask for them in the chat and never read them back. If one is pasted into the
chat anyway, they should make a new one (a new token in Graph API Explorer; for the app secret, **Reset** under
App settings > Basic).

## What you need before starting

1. **An Instagram professional account** (Business or Creator, both work). In the Instagram app: Settings,
   **Account type and tools**, **Switch to professional account**. It is free and can be switched back.
2. **A Facebook Page linked to that Instagram account.** Content OS connects the way Meta's "Facebook Login"
   route works: through a Facebook Page that the Instagram account is linked to. If they have no Page, make one
   at facebook.com/pages/create (any name; it can stay empty). Then link it: in the Instagram app,
   **Edit profile**, **Page**, and pick it (or from the Page's settings, **Linked accounts**, Instagram).
3. **A Facebook account that runs that Page.** They sign in to Meta's developer site with it.

## Step 1: The Meta app (about 10 minutes)

An "app" here is just a named key holder on Meta's side. Nobody else sees it.

1. Go to **developers.facebook.com**, sign in with the Facebook account that runs the Page, and click
   **Get started** if it asks you to register as a developer (free; it may ask to confirm a phone number or email).
2. **My Apps**, then **Create app**. Name it anything ("content-os"). When it asks what the app is for, pick the
   option about managing Instagram posts and insights through a Page, or **Other** and then **Business** if
   that is offered. Meta moves these screens; ask Claude what you see.
3. Make sure the app has **Facebook Login** (sometimes called "Facebook Login for Business") and the
   **Instagram** product added, if the app's dashboard asks you to add products. Leave the app in
   **Development** mode. It only has to work for your own accounts.
4. Open **App settings**, then **Basic**. You will need the **App ID** and the **App secret** (click **Show**) in
   Step 3. Keep this tab open.

## Step 2: The token (about 5 minutes)

1. Open **developers.facebook.com/tools/explorer** (Graph API Explorer).
2. On the right, under **Meta App**, pick the app from Step 1. Under **User or Page**, pick **User token**.
3. Under **Permissions**, add each of these:
   - `pages_show_list`: to find your Page
   - `pages_read_engagement`: to read the Page and its link to Instagram
   - `instagram_basic`: to read your Instagram account
   - `instagram_content_publish`: to post trial reels
   - `instagram_manage_insights`: to read views, reach and watch time for winner-check
4. Click **Generate Access Token**. A Facebook window asks what to allow. Choose **your Page** and **your
   Instagram account** when it asks which ones, and allow everything it lists. If you leave the Page or the
   Instagram account unticked here, the next steps cannot find them.
5. A long token appears in the **Access Token** box. Copy it. Do not paste it into the chat.

## Step 3: Put the keys in the file

1. Open the keys file: `notepad "%USERPROFILE%\.content-os\.env"` on Windows, `open -e ~/.content-os/.env` on a
   Mac. Add these four lines if they are not there:
   ```
   IG_ACCESS_TOKEN=
   IG_USER_ID=
   META_APP_ID=
   META_APP_SECRET=
   ```
2. Paste the token from Step 2 right after `IG_ACCESS_TOKEN=`, the App ID after `META_APP_ID=`, and the App
   secret after `META_APP_SECRET=`. No spaces, no quotes. Leave `IG_USER_ID=` empty. Save and close.
3. Run:
   ```
   python "${CLAUDE_PLUGIN_ROOT}/scripts/instagram.py" --renew
   ```
   This swaps the token from Step 2 (it lasts about an hour) for a long-lived one, finds the Page linked to the
   Instagram account, saves that Page's token over `IG_ACCESS_TOKEN`, and fills in `IG_USER_ID` (the Instagram
   account's number; not secret). It prints what it did, never the token.
   - "Several Pages have a linked Instagram account": it lists them; the creator copies the right
     `IG_USER_ID=...` line into the file and runs `--renew` again.
   - "None of the Pages this token can see has an Instagram professional account linked": go back to "What you
     need" step 2, or Step 2.4 (the Page or account was not ticked), and make a new token.
   - "Could not swap for a long-lived token": the App ID or secret was copied wrong.

## Step 4: Check it worked, without posting anything

```
python "${CLAUDE_PLUGIN_ROOT}/scripts/instagram.py" --check
```
Read-only. It reports each key as found or missing, whether Meta accepts the token, its type (it should say
`PAGE`) and how many days it has left, the account's @handle and post count, and how many API posts are left
today. Read the lines back in plain words. Fix any `missing` or `error` before going on.

- `the token lacks instagram_content_publish` (or another): that permission was not added in Step 2.3. Make a
  new token with it and run `--renew` again.
- `this is a user token`: `--renew` has not been run, or did not finish.

## Step 5: Two programs for posting

Posting needs two free programs. Reading numbers does not.

- **ffmpeg** checks each video and makes a copy Instagram accepts. Windows `winget install Gyan.FFmpeg`, Mac
  `brew install ffmpeg`, Linux `sudo apt install ffmpeg`.
- **cloudflared** lets Meta fetch the video from this computer. Meta only keeps trial settings when it fetches
  the video from a web address, so for about a minute per post the script serves that one file at a random,
  unguessable address, then shuts it down. Nothing else on the computer is reachable. Windows
  `winget install --id Cloudflare.cloudflared`, Mac `brew install cloudflared`, Linux: the downloads page at
  developers.cloudflare.com (search "cloudflared downloads").

Close and reopen the terminal (or the Claude app) after installing, then try a dry run:
`python "${CLAUDE_PLUGIN_ROOT}/scripts/ig_post.py" <any video> --caption "test"`. It checks the file and the
account and posts nothing. If a program is missing it prints the one line to install it.

## When the token runs out

The Page token has no end date, but Meta stops its access to data about 90 days after the permissions were
granted. The posting script and `--check` warn 14 days ahead. To renew, about 3 minutes:
1. Graph API Explorer again (Step 2): same app, same five permissions, **Generate Access Token**.
2. Paste the new token over the old one after `IG_ACCESS_TOKEN=` in the keys file. Save.
3. Run `python "${CLAUDE_PLUGIN_ROOT}/scripts/instagram.py" --renew`, then `--check`.

## What it cannot do

- Delete or archive posts. If one ever needs to come down, the creator does it in the Instagram app.
- Add music from Instagram's library. The sound in the file is what goes up.

## Check this

Things this walkthrough could not confirm and that may differ on Meta's current screens:
- The exact use-case names in **Create app** (Step 1.2) and whether the Instagram product must be added by hand.
- Whether `business_management` is also needed when the Page belongs to a Meta Business portfolio (if `--renew`
  finds no Pages although the Page is linked, add it in Step 2.3 and try again).
- That an app left in Development mode can publish to the app owner's own account with no app review.
- Where the Instagram app keeps the "link a Page" setting (Edit profile > Page, or the Page's Linked accounts).
- The 90-day data-access period: Meta sets it and can change it; `--check` shows the real date for each token.
