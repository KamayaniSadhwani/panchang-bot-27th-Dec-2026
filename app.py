"""
app.py — the always-on "brain", now speaking WhatsApp Cloud API (Meta) instead
of Twilio.

Receives WhatsApp messages via Meta's webhook, computes the live Delhi panchang,
and replies by calling Meta's Graph API.

Two secrets come from environment variables (set in Render, never in this file):
  WHATSAPP_TOKEN       — the access token from Meta (permanent or temporary)
  WHATSAPP_PHONE_ID    — the Phone Number ID from Meta's WhatsApp dashboard
  VERIFY_TOKEN         — any phrase you invent; must match what you type in Meta
                         when registering the webhook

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

GRAPH_URL = "https://graph.facebook.com/v21.0"
WHATSAPP_TOKEN = os.environ.get("WHATSAPP_TOKEN", "")
WHATSAPP_PHONE_ID = os.environ.get("WHATSAPP_PHONE_ID", "")
VERIFY_TOKEN = os.environ.get("VERIFY_TOKEN", "panchang-verify")


def _build_reply(body_text):
    """Shared logic: turn an incoming text into the panchang reply string."""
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


def _send_whatsapp(to_number, text):
    """Send a text message back to the user via Meta's Graph API."""
    url = f"{GRAPH_URL}/{WHATSAPP_PHONE_ID}/messages"
    headers = {
        "Authorization": f"Bearer {WHATSAPP_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {"body": text},
    }
    r = requests.post(url, headers=headers, json=payload, timeout=20)
    if r.status_code >= 300:
        print("SEND ERROR", r.status_code, r.text)
    return r


@app.route("/", methods=["GET"])
def health():
    """Health check so a browser (and the keep-alive pinger) can confirm it's up."""
    return "Panchang bot is awake. Message it on WhatsApp."


@app.route("/whatsapp", methods=["GET"])
def verify():
    """
    Meta sends a GET here once, when you register the webhook, to verify you own
    it. We echo back the challenge if the verify token matches.
    """
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")
    if mode == "subscribe" and token == VERIFY_TOKEN:
        return Response(challenge or "", mimetype="text/plain")
    return Response("verification failed", status=403)


@app.route("/whatsapp", methods=["POST"])
def incoming():
    """Meta posts incoming WhatsApp messages here."""
    data = request.get_json(silent=True) or {}
    try:
        entry = data["entry"][0]["changes"][0]["value"]
        # Ignore delivery/read status callbacks — only act on actual messages
        if "messages" not in entry:
            return Response("ok", status=200)

        msg = entry["messages"][0]
        from_number = msg["from"]
        body_text = msg.get("text", {}).get("body", "") if msg.get("type") == "text" else ""

        reply = _build_reply(body_text)
        _send_whatsapp(from_number, reply)
    except Exception as e:
        print("ERROR:", e)
        # Try to tell the user something went wrong, if we know who to reply to
        try:
            _send_whatsapp(from_number,
                           "Sorry — couldn't compute the panchang. "
                           "Try again, e.g. 'June 17 7am' or just 'hi'.")
        except Exception:
            pass
    # Always 200 fast so Meta doesn't retry
    return Response("ok", status=200)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
