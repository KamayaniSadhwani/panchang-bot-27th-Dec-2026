"""
formatter.py — turns a panchang snapshot into the WhatsApp reply text.

Core rule (per Kamy's spec): if a time window or an "upto" time has already
passed relative to `now`, that line is omitted entirely.
"""

from panchang import _fmt


def _still_relevant_end(end_dt, now):
    """An 'upto X' item is shown only if X is still in the future."""
    return end_dt is not None and end_dt > now


def _still_relevant_window(start_dt, end_dt, now):
    """A 'start–end' window is shown only if it hasn't fully passed."""
    return end_dt is not None and end_dt > now


def build_message(p):
    now = p["now"]
    ref = p["today"]
    lines = []

    # Header
    lines.append("🕉️ *Panchang — Delhi*")
    label = p.get("time_label", "")
    stamp = now.strftime("%a, %d %b %Y · %I:%M %p").replace(" 0", " ")
    if label:
        lines.append(f"_{label}: {stamp}_")
    else:
        lines.append("_" + stamp + "_")
    lines.append("")

    # Tithi (hide if its end has passed)
    if _still_relevant_end(p["tithi"]["end"], now):
        lines.append(f"*Tithi:* {p['tithi']['name']} (upto {_fmt(p['tithi']['end'], ref)})")
    else:
        # Tithi has rolled over since sunrise; still show name without stale time
        lines.append(f"*Tithi:* {p['tithi']['name']}")

    # Paksha (no time window — always shown)
    lines.append(f"*Paksha:* {p['paksha']}")

    # Nakshatra
    if _still_relevant_end(p["nakshatra"]["end"], now):
        lines.append(f"*Nakshatra:* {p['nakshatra']['name']} (upto {_fmt(p['nakshatra']['end'], ref)})")
    else:
        lines.append(f"*Nakshatra:* {p['nakshatra']['name']}")

    # Yoga
    if _still_relevant_end(p["yoga"]["end"], now):
        lines.append(f"*Yoga:* {p['yoga']['name']} (upto {_fmt(p['yoga']['end'], ref)})")
    else:
        lines.append(f"*Yoga:* {p['yoga']['name']}")

    # Abhijit (hide if passed)
    if _still_relevant_window(p["abhijit"]["start"], p["abhijit"]["end"], now):
        lines.append(f"*Abhijit:* {_fmt(p['abhijit']['start'], ref)} – {_fmt(p['abhijit']['end'], ref)}")

    # Rahu Kalam (hide if passed)
    if _still_relevant_window(p["rahu"]["start"], p["rahu"]["end"], now):
        lines.append(f"*Rahu Kalam:* {_fmt(p['rahu']['start'], ref)} – {_fmt(p['rahu']['end'], ref)}")

    # Special auspicious yogas (Amrit Siddhi / Sarvartha Siddhi) — only if present
    specials = p.get("special_yogas") or {}
    if specials:
        lines.append("")
        for yname, info in specials.items():
            lines.append(f"✨ *{yname}*")
            lines.append(f"    {info['nakshatra']} · {_fmt(info['start'], ref)} – {_fmt(info['end'], ref)}")

    # Budha-Aditya Yoga (planetary, spans days) — only if present
    ba = p.get("budha_aditya")
    if ba:
        s = ba["start_date"].strftime("%b %d").replace(" 0", " ")
        e = ba["end_date"].strftime("%b %d").replace(" 0", " ")
        note = " ⚠️ Mercury combust" if ba["combust"] else ""
        lines.append("")
        lines.append(f"✨ *Budha-Aditya Yoga* (in {ba['sign']})")
        lines.append(f"    Active {s} – {e}{note}")

    # Full pending Choghadiya schedule (now → tomorrow's sunrise)
    sched = p.get("schedule")
    if sched and sched["segments"]:
        lines.append("")
        lines.append("━━━━━━━━━━━━━━━")
        lines.append("*Choghadiya — pending*")
        lines.append("")
        last_period = None
        for i, seg in enumerate(sched["segments"]):
            if seg["period"] != last_period:
                if last_period is not None:
                    lines.append("")
                lines.append(f"*{seg['period']}*")
                last_period = seg["period"]
            dot = "🔸" if i == 0 else "•"
            lines.append(f"{dot} {_fmt(seg['start'], ref)} – {_fmt(seg['end'], ref)} — "
                         f"{seg['name']} ({seg['quality']})")

    return "\n".join(lines)
