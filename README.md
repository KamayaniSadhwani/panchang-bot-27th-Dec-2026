# Panchang Bot (Telegram)

Message "hi" on Telegram → today's Delhi panchang, calculated live for the moment
you message. Type a date ("June 17 7am") for any day. Type a yoga name
("Amrit Siddhi Yoga") for its next 30 days of occurrences.

Uses Telegram Bot API (free forever, unlimited users). No scraping — pure
astronomical calculation (Swiss Ephemeris, Lahiri ayanamsha), locked to Delhi.

## Features
- 6 core values: Tithi, Paksha, Nakshatra, Yoga (with upto-times), Rahu Kalam, Abhijit
- Hides any window already passed
- Full pending Choghadiya schedule to next sunrise
- Type any date/time; header shows Now vs Requested
- Amrit Siddhi & Sarvartha Siddhi Yoga (shown when present, with window)
- Budha-Aditya Yoga (date range + combust flag)
- Yoga-name lookup → next 30 days

## Files
- panchang.py — calculation engine
- formatter.py — builds the WhatsApp message
- parse_when.py — date/time parser
- yoga_lookup.py — 30-day yoga occurrence lists
- app.py — Telegram webhook server
- requirements.txt / Procfile / render.yaml / runtime.txt — deploy config

## Env var (set in Render, never in code)
- TELEGRAM_TOKEN — bot token from BotFather

See SETUP_GUIDE.md for step-by-step.
