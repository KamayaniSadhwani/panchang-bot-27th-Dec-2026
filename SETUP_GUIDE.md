# Panchang Bot — Telegram Setup (updating your existing deploy)

You already have the bot on **GitHub** and **Render**. You're only swapping the
front door from WhatsApp to Telegram. Keep GitHub and Render — just do the steps
below. ~15 minutes.

---

## STEP 1 — Update the files on GitHub (5 min)

Only ONE file changed: `app.py`. (requirements.txt is unchanged.)

1. Go to your GitHub repo.
2. Click on **app.py** → click the **pencil icon** (Edit) at the top right.
3. Select all the text (Ctrl+A) and delete it.
4. Open the new `app.py` I gave you, copy ALL of it, and paste it in.
5. Scroll down → **Commit changes**.

*(Or simpler: delete the old app.py in GitHub and upload the new one — either way works.)*

Render will automatically start redeploying when you commit. Leave it for ~2 min.

---

## STEP 2 — Create your Telegram bot (5 min)

1. Install **Telegram** on your phone (free, from the app store) if you don't have it.
2. In Telegram, search for **@BotFather** (it has a blue verified tick) and open it.
3. Tap **Start**, then send: `/newbot`
4. It asks for a **name** — type anything, e.g. `Delhi Panchang`.
5. It asks for a **username** — must end in `bot`, e.g. `delhi_panchang_bot`
   (if taken, try another).
6. BotFather replies with a **token** that looks like
   `1234567890:ABCdefGHIjklMNOpqrs...` → **copy it. This is your TELEGRAM_TOKEN.**

⚠️ Keep this token private — don't paste it in any chat.

---

## STEP 3 — Add the token to Render (3 min)

1. Go to your Render service → **Environment** (left menu).
2. Click **Add Environment Variable**:
   - Key: `TELEGRAM_TOKEN`
   - Value: *(paste the BotFather token)*
3. Save. Render redeploys automatically (~2 min). Wait for "Live."

*(You can delete the old VERIFY_TOKEN / WHATSAPP_* variables if you like — they're
harmless if left.)*

---

## STEP 4 — Connect Telegram to your bot (2 min)

Telegram needs to know where to send messages. You do this ONCE by opening a
special web link in your browser. Replace the two placeholders and visit it:

```
https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://panchang-bot-27th-dec-2026.onrender.com/telegram
```

- Replace `<YOUR_TOKEN>` with your BotFather token.
- The Render part is already your real address.

Paste the finished link into your browser's address bar and press Enter.
You should see: `{"ok":true,"result":true,"description":"Webhook was set"}`

---

## STEP 5 — Test (1 min)

1. In Telegram, open your bot (search its username, or tap the `t.me/...` link
   BotFather gave you).
2. Tap **Start** (sends `/start`).
3. Send **hi** → you get today's Delhi panchang. 🎉
4. Try `June 17 7am` and `Amrit Siddhi Yoga`.

---

## STEP 6 — Share with your 3 family members

1. Send them your bot's link: `t.me/your_bot_username` (BotFather gave you this).
2. They tap it, press **Start**, and message it. No setup, no codes. Done.

Unlimited users, free forever.

---

## STEP 7 — Keep it awake (5 min) — fixes "first message is slow"

Render's free host sleeps after 15 min idle. A free pinger keeps it warm:

1. Go to **uptimerobot.com** → free account.
2. **Add New Monitor** → Type: **HTTP(s)** → URL: your Render address
   (`https://panchang-bot-27th-dec-2026.onrender.com`, no `/telegram`) →
   Interval: **5 minutes** → **Create Monitor**.

Done. The bot stays awake and replies instantly.

---

## What you can send the bot

- **hi** (or /start) → today's panchang, live for now
- **June 17 7am** / **17/06 07:00** / **tomorrow 9am** → that date's panchang
- **Amrit Siddhi Yoga** / **Sarvartha Siddhi Yoga** → every occurrence, next 30 days

## Notes
- **Free forever** — Telegram bots have no per-message charges, ever.
- **The token is the only secret** — it lives only in Render's Environment, never
  in the code or a chat.
- If you ever want to redo the webhook (Step 4), just visit that link again.
