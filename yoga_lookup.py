"""
yoga_lookup.py — when the user types a yoga name, list every occurrence over
the next 30 days (from the prompt date) with dates and active time windows.

Supported: "amrit siddhi yoga", "sarvartha siddhi yoga".
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from panchang import _special_yoga, AMRIT_SIDDHI, SARVARTHA_SIDDHI, _sun_event

IST = ZoneInfo("Asia/Kolkata")


def detect_yoga_query(text):
    """Return a canonical yoga key if the text is a lookup request, else None."""
    t = text.strip().lower()
    # normalise spacing/spelling variants
    t = t.replace("-", " ")
    if "amrit" in t and "siddhi" in t:
        return "amrit"
    if ("sarvartha" in t or "sarvarth" in t) and "siddhi" in t:
        return "sarvartha"
    return None


def _fmt_time(dt, ref_date):
    s = dt.strftime("%I:%M %p").lstrip("0")
    if dt.date() != ref_date:
        s += dt.strftime(" (%b %d)")
    return s


def list_yoga_occurrences(key, start=None, days=30):
    """
    Scan `days` days from `start` and collect each day where the yoga is active,
    with its window. Checks each day at sunrise+1min so we catch the day's
    qualifying nakshatra window.
    """
    if start is None:
        start = datetime.now(IST)
    start = start.astimezone(IST)

    table = AMRIT_SIDDHI if key == "amrit" else SARVARTHA_SIDDHI
    title = "Amrit Siddhi Yoga" if key == "amrit" else "Sarvartha Siddhi Yoga"

    results = []
    seen = set()
    for i in range(days):
        day = (start + timedelta(days=i))
        sr = _sun_event(day.date(), rise=True)
        # sample a few moments across the day so we catch windows that begin
        # after sunrise (when the qualifying nakshatra starts mid-day)
        for probe_h in range(0, 24, 2):
            moment = day.replace(hour=0, minute=1) + timedelta(hours=probe_h)
            info = _special_yoga(moment, table)
            if info:
                k = (info["start"].date(), info["start"].hour, info["nakshatra"])
                if k not in seen:
                    seen.add(k)
                    results.append(info)
                break  # one hit per day is enough; window is the same

    return title, results


def build_yoga_list_message(key, start=None, days=30):
    title, results = list_yoga_occurrences(key, start=start, days=days)
    if start is None:
        start = datetime.now(IST)
    start = start.astimezone(IST)
    end = start + timedelta(days=days)

    lines = []
    lines.append(f"📜 *{title}*")
    lines.append(f"_Delhi · next {days} days_")
    lines.append(f"_{start.strftime('%d %b')} – {end.strftime('%d %b %Y')}_")
    lines.append("")

    if not results:
        lines.append("No occurrences in this period.")
        return "\n".join(lines)

    for info in sorted(results, key=lambda x: x["start"]):
        d = info["start"].strftime("%a, %d %b").replace(" 0", " ")
        s = _fmt_time(info["start"], info["start"].date())
        e = _fmt_time(info["end"], info["start"].date())
        lines.append(f"• *{d}* — {info['nakshatra']}")
        lines.append(f"    {s} – {e}")

    lines.append("")
    lines.append(f"_{len(results)} occurrence(s) found._")
    return "\n".join(lines)
