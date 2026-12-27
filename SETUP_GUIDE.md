# Panchang WhatsApp Bot — Setup Guide (WhatsApp Cloud API)

**No coding. ~45–60 minutes, once.** This version uses Meta's own WhatsApp Cloud
API — free for how this bot works (it only *replies*, and replies within 24 hours
of your message are free). No Twilio, no trial credit to run out.

The bot's brain is already built. Your job: create the accounts, copy a few
values, and point Meta's webhook at your bot.

> Keep a notes page open. You'll copy 4 values between sites. Labelled below.

---

## PART A — Put the bot online (Render) · ~10 min

**A1.** Sign in to **github.com** (free account if you don't have one).

**A2.** Create a new repository: **+** (top right) → **New repository** → name it
`panchang-bot` → **Public** → **Create**. Then **uploading an existing file** →
drag in ALL the bot files from the zip → **Commit changes**.

**A3.** Go to **render.com** → **Sign up** → **Sign in with GitHub**.

**A4.** **New +** → **Web Service** → pick **panchang-bot** → **Connect**.

**A5.** Render auto-reads the config (Python, gunicorn, Free plan). Leave as-is.
**Before clicking Create**, scroll to **Environment Variables** and add these
three (we'll fill two of them after Part B — for now add VERIFY_TOKEN):
- Key: `VERIFY_TOKEN`  →  Value: `panchang-verify` (or any phrase you like)
- Key: `WHATSAPP_TOKEN`  →  Value: *(leave blank for now)*
- Key: `WHATSAPP_PHONE_ID`  →  Value: *(leave blank for now)*

Click **Create Web Service**. Wait for "Live."

**👉 COPY the Render web address** (e.g. `https://panchang-bot-xxxx.onrender.com`).
**This is VALUE #1.**

---

## PART B — Set up WhatsApp Cloud API (Meta) · ~25 min

**B1.** Go to **developers.facebook.com** → log in with your Facebook account
(create one if needed). Click **My Apps** → **Create App**.

**B2.** Use case: choose **Other** → type: **Business** → give it a name
(e.g. "Panchang Bot") → create.

**B3.** On the app dashboard, find **WhatsApp** → **Set up**. Meta creates a free
**test phone number** for you and shows a dashboard.

**B4.** On that WhatsApp → **API Setup** page, note two things:
- **Phone number ID** (under the test number) → **this is VALUE #2**
- **Temporary access token** (top of the page) → **this is VALUE #3**
  (⚠️ this one expires in 24h — fine for testing; Part D makes it permanent)

**B5.** On the same page, there's a box to **add a recipient number**. Add YOUR
WhatsApp number and verify it with the code Meta sends. (The test number can only
message numbers you've added here — that's fine for personal use.)

---

## PART C — Wire Render ↔ Meta together · ~10 min

**C1.** Back in **Render** → your service → **Environment** → fill in the blanks:
- `WHATSAPP_TOKEN` = VALUE #3 (the access token)
- `WHATSAPP_PHONE_ID` = VALUE #2 (the phone number ID)

Save. Render redeploys automatically (~2 min).

**C2.** In **Meta's** app dashboard → **WhatsApp** → **Configuration** →
**Webhook** → **Edit**:
- **Callback URL**: VALUE #1 + `/whatsapp`
  (e.g. `https://panchang-bot-xxxx.onrender.com/whatsapp`)
- **Verify token**: the exact phrase you set as `VERIFY_TOKEN` (`panchang-verify`)
- Click **Verify and save**. (Meta pings your bot; it should succeed. If it
  fails, the bot may be asleep — open VALUE #1 in a browser first to wake it,
  then retry.)

**C3.** Still in **Configuration** → under **Webhook fields**, click **Manage** →
subscribe to **messages**. (This tells Meta to forward incoming messages.)

---

## PART D — Make it permanent (so the token doesn't expire in 24h) · ~10 min

The test token from B4 dies in a day. For a token that lasts:

**D1.** In Meta dashboard → **Business Settings** → **System Users** → create a
system user (Admin role).

**D2.** **Generate new token** → pick your app → permissions:
`whatsapp_business_messaging` and `whatsapp_business_management` → set expiry to
**Never** → generate.

**D3.** Copy that token → in **Render** → **Environment** → replace
`WHATSAPP_TOKEN` with this permanent one → Save.

> You can skip Part D for now to test quickly, but do it within 24h or the bot
> goes quiet when the temporary token expires.

---

## PART E — Keep it awake (fixes the "first hi doesn't reply" issue) · ~5 min

Render's free tier sleeps after 15 min idle; the first message then waits ~1 min
to wake it and Meta may not see a reply. A free pinger keeps it warm:

**E1.** Go to **uptimerobot.com** → free account.
**E2.** **Add New Monitor** → Type: **HTTP(s)** → URL: VALUE #1 (plain, no
`/whatsapp`) → Interval: **5 minutes** → **Create Monitor**.

Done — the bot stays awake and replies instantly.

---

## PART F — Test · 2 min

Message **hi** to your test WhatsApp number (the one Meta assigned). You should
get the Delhi panchang back in seconds. Then try `June 17 7am` and
`Amrit Siddhi Yoga`.

---

## What you can send the bot

- **hi** (or hello / anything) → today's panchang, live for right now
- **June 17 7am** / **17/06 07:00** / **tomorrow 9am** → that date's panchang
- **Amrit Siddhi Yoga** / **Sarvartha Siddhi Yoga** → every occurrence in the
  next 30 days with dates and windows

---

## Honest notes

- **Free tier:** Meta gives free service-window replies (your bot only replies),
  plus a monthly free conversation allowance. For personal use you stay free.
- **Test number limit:** the free test number can only message numbers you add in
  B5. To message anyone freely, you'd register your own number and do a one-time
  business verification — not needed for just you.
- **Cold start:** handled by Part E. Without the pinger, the first message after a
  long idle gap can be missed.
- **Safety:** the only secret is the access token — it lives ONLY in Render's
  Environment settings, never in the code or anywhere public. Never paste it into
  a chat or a file you share.
