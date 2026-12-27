"""
app.py — the always-on "brain", now speaking Telegram instead of WhatsApp.

Receives Telegram messages via a webhook, computes the live Delhi panchang,
and replies by calling Telegram's Bot API.

One secret comes from an environment variable (set in Render, never in this file):
  TELEGRAM_TOKEN — the bot token from BotFather

The panchang engine (panchang.py, formatter.py, parse_when.py, yoga_lookup.py)
is unchanged.
"""

import os
import requests
from flask import Flask, request, Response
from datetime import datetime
from zoneinfo import ZoneInfo

from panchang import compute, choghadiya_schedule, special_yogas, budha_aditya
from formatter import build_message
from parse_when import parse_when
from yoga_lookup import detect_yoga_query, build_yoga_list_message

app = Flask(__name__)
IST = ZoneInfo("Asia/Kolkata")

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
API_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"


def _build_reply(body_text):
    """Turn an incoming text into the panchang reply string."""
    # /start or /help -> a short welcome
    t = (body_text or "").strip().lower()
    if t in ("/start", "/help"):
        return (
            "🕉️ *Panchang Bot — Delhi*\n\n"
            "Send me:\n"
            "• *hi* — today's panchang, live for now\n"
            "• *June 17 7am* — any date/time\n"
            "• *Amrit Siddhi Yoga* or *Sarvartha Siddhi Yoga* — next 30 days\n"
        )

    # Yoga-name lookup: list all occurrences over the next 30 days
    yoga_key = detect_yoga_query(body_text)
    if yoga_key:
        return build_yoga_list_message(yoga_key, start=datetime.now(IST), days=30)

    when = parse_when(body_text, now=datetime.now(IST))
    is_now = abs((when - datetime.now(IST)).total_seconds()) < 90

    snapshot = compute(now=when)
    snapshot["schedule"] = choghadiya_schedule(now=when)
    snapshot["special_yogas"] = special_yogas(moment=when)
    snapshot["budha_aditya"] = budha_aditya(moment=when)
    snapshot["time_label"] = "Now" if is_now else "Requested"
    return build_message(snapshot)


def _send_telegram(chat_id, text):
    """Send a message back to the user via Telegram's Bot API."""
    url = f"{API_URL}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "Markdown",
    }
    r = requests.post(url, json=payload, timeout=20)
    if r.status_code >= 300:
        # If Markdown parsing failed, retry as plain text so the user still gets it
        payload.pop("parse_mode", None)
        r = requests.post(url, json=payload, timeout=20)
        if r.status_code >= 300:
            print("SEND ERROR", r.status_code, r.text)
    return r


@app.route("/", methods=["GET"])
def health():
    """Health check so a browser (and the keep-alive pinger) can confirm it's up."""
    return "Panchang bot is awake. Message it on Telegram."


@app.route("/telegram", methods=["POST"])
def incoming():
    """Telegram posts incoming messages here."""
    data = request.get_json(silent=True) or {}
    try:
        msg = data.get("message") or data.get("edited_message")
        if not msg:
            return Response("ok", status=200)

        chat_id = msg["chat"]["id"]
        body_text = msg.get("text", "")

        reply = _build_reply(body_text)
        _send_telegram(chat_id, reply)
    except Exception as e:
        print("ERROR:", e)
        try:
            _send_telegram(chat_id,
                           "Sorry — couldn't compute the panchang. "
                           "Try again, e.g. 'June 17 7am' or just 'hi'.")
        except Exception:
            pass
    return Response("ok", status=200)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
