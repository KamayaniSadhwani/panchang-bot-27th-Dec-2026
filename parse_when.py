"""
parse_when.py — turn a user's WhatsApp text into an IST datetime.

Accepts things like:
  "hi"                       -> now
  "June 17 7am"              -> 17 Jun (current year) 07:00
  "17 June 7:00"             -> same
  "17/06 07:00"              -> same
  "17/06/2026 19:30"
  "tomorrow 9am"
  "today"
If nothing parseable is found, returns None -> caller uses now.
"""

import re
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")

MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}


def _parse_time(text):
    """Find a time like '7am', '7:30 pm', '19:30'. Returns (hour, minute) or None."""
    # 12-hour with am/pm
    m = re.search(r'(\d{1,2})(?::(\d{2}))?\s*([ap]\.?m\.?)', text, re.I)
    if m:
        h = int(m.group(1))
        mn = int(m.group(2)) if m.group(2) else 0
        ampm = m.group(3).lower().replace(".", "")
        if ampm == "pm" and h != 12:
            h += 12
        if ampm == "am" and h == 12:
            h = 0
        return h, mn
    # 24-hour like 19:30 or 07:00
    m = re.search(r'\b(\d{1,2}):(\d{2})\b', text)
    if m:
        return int(m.group(1)), int(m.group(2))
    return None


def parse_when(text, now=None):
    """Parse user text into an IST datetime. None-ish text -> now."""
    if now is None:
        now = datetime.now(IST)
    now = now.astimezone(IST)
    t = text.strip().lower()

    # Greetings / empty -> now
    if t in ("", "hi", "hello", "hey", "namaste", "now", "panchang"):
        return now

    tm = _parse_time(t)
    hour, minute = (tm if tm else (now.hour, now.minute))

    # "today" / "tomorrow"
    if "tomorrow" in t:
        d = now + timedelta(days=1)
        return d.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if "today" in t:
        return now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    year = now.year
    month = None
    day = None

    # Month name + day  (e.g. "june 17", "17 june")
    mname = re.search(r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)', t)
    if mname:
        month = MONTHS[mname.group(1)]
        dmatch = re.search(r'\b(\d{1,2})\b', t)
        if dmatch:
            day = int(dmatch.group(1))
        ymatch = re.search(r'\b(20\d{2})\b', t)
        if ymatch:
            year = int(ymatch.group(1))

    # Numeric dd/mm or dd/mm/yyyy
    if month is None:
        dm = re.search(r'\b(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?\b', t)
        if dm:
            day = int(dm.group(1))
            month = int(dm.group(2))
            if dm.group(3):
                y = int(dm.group(3))
                year = y if y > 99 else 2000 + y

    if month and day:
        try:
            dt = datetime(year, month, day, hour, minute, tzinfo=IST)
            # If date already passed this year and no explicit year, roll forward
            if not re.search(r'20\d{2}', t) and dt < now - timedelta(days=300):
                dt = dt.replace(year=year + 1)
            return dt
        except ValueError:
            return now

    # Only a time given -> assume today (or next occurrence if you prefer today)
    if tm:
        return now.replace(hour=hour, minute=minute, second=0, microsecond=0)

    # Couldn't parse -> now
    return now
