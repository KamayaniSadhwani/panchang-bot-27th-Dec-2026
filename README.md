# Panchang WhatsApp Bot (WhatsApp Cloud API)

Message "hi" on WhatsApp → today's Delhi panchang, calculated live for the moment
you message. Type a date ("June 17 7am") for any day. Type a yoga name
("Amrit Siddhi Yoga") for its next 30 days of occurrences.

Uses Meta's WhatsApp Cloud API (free for reply-only bots). No scraping — pure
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
- app.py — WhatsApp Cloud API webhook server
- requirements.txt / Procfile / render.yaml / runtime.txt — deploy config

## Env vars (set in Render, never in code)
- WHATSAPP_TOKEN — Meta access token
- WHATSAPP_PHONE_ID — Meta phone number ID
- VERIFY_TOKEN — any phrase; must match Meta webhook setup

See SETUP_GUIDE.md for step-by-step.
