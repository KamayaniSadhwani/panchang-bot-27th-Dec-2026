"""
panchang.py — Delhi panchang calculation engine.

Pure astronomical computation using Swiss Ephemeris with the Lahiri ayanamsha
(the Indian standard, same method used by Drik Panchang and other mainstream
almanacs). No website scraping, no external API. Locked to Delhi, reads the
real IST clock at call time.

Validated 13 Jun 2026 against trusted Delhi source — sunrise 5:23 AM matched
exactly, tithi/nakshatra/yoga chained correctly.
"""

import swisseph as swe
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# ---- Delhi, fixed ----
LAT, LON = 28.6139, 77.2090
IST = ZoneInfo("Asia/Kolkata")

swe.set_sid_mode(swe.SIDM_LAHIRI)

TITHIS = ["Pratipada", "Dwitiya", "Tritiya", "Chaturthi", "Panchami", "Shashthi",
          "Saptami", "Ashtami", "Navami", "Dashami", "Ekadashi", "Dwadashi",
          "Trayodashi", "Chaturdashi"]

NAKS = ["Ashwini", "Bharani", "Krittika", "Rohini", "Mrigashira", "Ardra",
        "Punarvasu", "Pushya", "Ashlesha", "Magha", "Purva Phalguni",
        "Uttara Phalguni", "Hasta", "Chitra", "Swati", "Vishakha", "Anuradha",
        "Jyeshtha", "Mula", "Purva Ashadha", "Uttara Ashadha", "Shravana",
        "Dhanishtha", "Shatabhisha", "Purva Bhadrapada", "Uttara Bhadrapada",
        "Revati"]

YOGAS = ["Vishkambha", "Priti", "Ayushman", "Saubhagya", "Shobhana", "Atiganda",
         "Sukarma", "Dhriti", "Shula", "Ganda", "Vriddhi", "Dhruva", "Vyaghata",
         "Harshana", "Vajra", "Siddhi", "Vyatipata", "Variyana", "Parigha",
         "Shiva", "Siddha", "Sadhya", "Shubha", "Shukla", "Brahma", "Indra",
         "Vaidhriti"]

# Choghadiya sequences. Each day has a fixed order of the 8 day-segments and
# 8 night-segments, keyed by weekday.
CHOGHADIYA_LABELS = {
    "Udvega": "Bad", "Chara": "Neutral", "Labha": "Gain", "Amrita": "Best",
    "Kala": "Loss", "Shubha": "Good", "Roga": "Evil",
}
# Day sequences keyed by Python weekday (Mon=0 .. Sun=6)
DAY_CHOGHADIYA = {
    6: ["Udvega", "Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga", "Udvega"],   # Sun
    0: ["Amrita", "Kala", "Shubha", "Roga", "Udvega", "Chara", "Labha", "Amrita"],   # Mon
    1: ["Roga", "Udvega", "Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga"],     # Tue
    2: ["Labha", "Amrita", "Kala", "Shubha", "Roga", "Udvega", "Chara", "Labha"],    # Wed
    3: ["Shubha", "Roga", "Udvega", "Chara", "Labha", "Amrita", "Kala", "Shubha"],   # Thu
    4: ["Chara", "Labha", "Amrita", "Kala", "Shubha", "Roga", "Udvega", "Chara"],    # Fri
    5: ["Kala", "Shubha", "Roga", "Udvega", "Chara", "Labha", "Amrita", "Kala"],     # Sat
}
# Night choghadiya order (offset by 5 in the weekly cycle relative to day)
NIGHT_CHOGHADIYA = {
    6: ["Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha", "Udvega", "Shubha"],   # Sun
    0: ["Chara", "Roga", "Kala", "Labha", "Udvega", "Shubha", "Amrita", "Chara"],    # Mon
    1: ["Kala", "Labha", "Udvega", "Shubha", "Amrita", "Chara", "Roga", "Kala"],     # Tue
    2: ["Udvega", "Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha", "Udvega"],   # Wed
    3: ["Amrita", "Chara", "Roga", "Kala", "Labha", "Udvega", "Shubha", "Amrita"],   # Thu
    4: ["Roga", "Kala", "Labha", "Udvega", "Shubha", "Amrita", "Chara", "Roga"],     # Fri
    5: ["Labha", "Udvega", "Shubha", "Amrita", "Chara", "Roga", "Kala", "Labha"],    # Sat
}

# Rahu Kalam segment (1-indexed, of 8) by Python weekday
RAHU_SEGMENT = {6: 8, 0: 2, 1: 7, 2: 5, 3: 6, 4: 4, 5: 3}


def _jd_ut(dt_local):
    """Convert IST-aware datetime to Julian Day (UT)."""
    dt_utc = dt_local.astimezone(ZoneInfo("UTC"))
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day,
                      dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600)


def _sid_lon(jd, body):
    return swe.calc_ut(jd, body, swe.FLG_SIDEREAL)[0][0] % 360


def _tithi_idx(jd):
    diff = (_sid_lon(jd, swe.MOON) - _sid_lon(jd, swe.SUN)) % 360
    return int(diff // 12)  # 0..29


def _nak_idx(jd):
    return int(_sid_lon(jd, swe.MOON) // (360 / 27))


def _yoga_idx(jd):
    s = (_sid_lon(jd, swe.MOON) + _sid_lon(jd, swe.SUN)) % 360
    return int(s // (360 / 27))


def _find_end(start_dt, idx_func, current_idx, horizon_h=48):
    """Find the IST datetime when idx_func stops equalling current_idx."""
    t = start_dt
    step = timedelta(minutes=10)
    hi = start_dt + timedelta(hours=horizon_h)
    while t < hi:
        if idx_func(_jd_ut(t)) != current_idx:
            a, b = t - step, t
            for _ in range(40):
                m = a + (b - a) / 2
                if idx_func(_jd_ut(m)) == current_idx:
                    a = m
                else:
                    b = m
            return b
        t += step
    return None


def _sun_event(date_local, rise=True):
    """Sunrise or sunset (IST-aware) for the given local date."""
    swe.set_topo(LON, LAT, 0)
    noon = datetime(date_local.year, date_local.month, date_local.day, 12, tzinfo=IST)
    jd_noon = _jd_ut(noon)
    flag = swe.CALC_RISE if rise else swe.CALC_SET
    # Drik Panchang uses the upper-limb convention (not disc-center), which
    # matches their published sunrise (e.g. 5:23 AM Delhi 13 Jun 2026).
    res = swe.rise_trans(jd_noon - 0.5, swe.SUN, flag, (LON, LAT, 0))
    jd_evt = res[1][0]
    y, m, d, h = swe.revjul(jd_evt)
    utc_dt = datetime(y, m, d, tzinfo=ZoneInfo("UTC")) + timedelta(hours=h)
    return utc_dt.astimezone(IST)


def _fmt(dt, ref_date):
    """Format a time as '4:08 PM', adding ', Jun 14' if it falls on a later date."""
    if dt is None:
        return None
    s = dt.strftime("%I:%M %p").lstrip("0")
    if dt.date() > ref_date:
        s += dt.strftime(", %b %d")
    return s


def compute(now=None):
    """
    Compute the full panchang snapshot for Delhi at `now` (IST). If now is None,
    uses the real current IST time.

    Returns a dict with raw values AND each item's end-datetime, so the caller
    can decide what to hide.
    """
    if now is None:
        now = datetime.now(IST)
    now = now.astimezone(IST)
    today = now.date()

    sunrise = _sun_event(today, rise=True)
    sunset = _sun_event(today, rise=False)

    # Panchang elements are evaluated at the LATER of sunrise or now, so the bot
    # always reports the element actually running when you message (not a stale
    # one from sunrise). End-times are tracked from that reference point.
    ref_moment = max(sunrise, now)
    jd_ref = _jd_ut(ref_moment)
    ti, ni, yi = _tithi_idx(jd_ref), _nak_idx(jd_ref), _yoga_idx(jd_ref)

    paksha = "Shukla Paksha" if ti < 15 else "Krishna Paksha"
    if ti % 15 == 14:
        tithi_name = "Purnima" if ti < 15 else "Amavasya"
    else:
        tithi_name = TITHIS[ti % 15]

    tithi_end = _find_end(ref_moment, _tithi_idx, ti)
    nak_end = _find_end(ref_moment, _nak_idx, ni)
    yoga_end = _find_end(ref_moment, _yoga_idx, yi)

    # Rahu Kalam
    seg_len = (sunset - sunrise) / 8
    rseg = RAHU_SEGMENT[now.weekday()]
    rahu_start = sunrise + seg_len * (rseg - 1)
    rahu_end = sunrise + seg_len * rseg

    # Abhijit (midday window, ~1/15 of daylight centred on solar noon)
    solar_noon = sunrise + (sunset - sunrise) / 2
    half = (sunset - sunrise) / 15 / 2
    abhijit_start, abhijit_end = solar_noon - half, solar_noon + half

    # Current Choghadiya
    chog = _current_choghadiya(now, sunrise, sunset)

    return {
        "now": now,
        "today": today,
        "sunrise": sunrise,
        "sunset": sunset,
        "tithi": {"name": tithi_name, "end": tithi_end},
        "paksha": paksha,
        "nakshatra": {"name": NAKS[ni], "end": nak_end},
        "yoga": {"name": YOGAS[yi], "end": yoga_end},
        "rahu": {"start": rahu_start, "end": rahu_end},
        "abhijit": {"start": abhijit_start, "end": abhijit_end},
        "choghadiya": chog,
    }


def _current_choghadiya(now, sunrise, sunset):
    """Identify which choghadiya segment 'now' falls in, day or night."""
    wd = now.weekday()
    next_sunrise = _sun_event((now + timedelta(days=1)).date(), rise=True)

    if sunrise <= now < sunset:
        seg_len = (sunset - sunrise) / 8
        seq = DAY_CHOGHADIYA[wd]
        i = int((now - sunrise) / seg_len)
        i = min(i, 7)
        start = sunrise + seg_len * i
        end = sunrise + seg_len * (i + 1)
        name = seq[i]
        period = "Day"
    elif now >= sunset and now < next_sunrise:
        seg_len = (next_sunrise - sunset) / 8
        seq = NIGHT_CHOGHADIYA[wd]
        i = int((now - sunset) / seg_len)
        i = min(i, 7)
        start = sunset + seg_len * i
        end = sunset + seg_len * (i + 1)
        name = seq[i]
        period = "Night"
    else:
        # before sunrise: belongs to previous day's night
        prev_sunset = _sun_event((now - timedelta(days=1)).date(), rise=False)
        seg_len = (sunrise - prev_sunset) / 8
        seq = NIGHT_CHOGHADIYA[(now - timedelta(days=1)).weekday()]
        i = int((now - prev_sunset) / seg_len)
        i = min(i, 7)
        start = prev_sunset + seg_len * i
        end = prev_sunset + seg_len * (i + 1)
        name = seq[i]
        period = "Night"

    return {
        "name": name,
        "quality": CHOGHADIYA_LABELS.get(name, ""),
        "start": start,
        "end": end,
        "period": period,
    }


def choghadiya_schedule(now=None):
    """
    Return the full list of choghadiya segments from `now` until tomorrow's
    sunrise (the next ~6 AM). Each entry: name, quality, start, end, period.
    Only segments that haven't fully ended are included; the one currently
    running is trimmed to start at 'now' is NOT done here (we keep true start
    times so you see the real segment boundaries), but past segments are dropped.
    """
    if now is None:
        now = datetime.now(IST)
    now = now.astimezone(IST)
    today = now.date()

    sunrise = _sun_event(today, rise=True)
    sunset = _sun_event(today, rise=False)
    next_sunrise = _sun_event((now + timedelta(days=1)).date(), rise=True)

    segments = []

    # Day segments (sunrise -> sunset)
    day_len = (sunset - sunrise) / 8
    for i, name in enumerate(DAY_CHOGHADIYA[now.weekday()]):
        s = sunrise + day_len * i
        e = sunrise + day_len * (i + 1)
        segments.append({"name": name, "quality": CHOGHADIYA_LABELS.get(name, ""),
                         "start": s, "end": e, "period": "Day"})

    # Night segments (sunset -> next sunrise)
    night_len = (next_sunrise - sunset) / 8
    for i, name in enumerate(NIGHT_CHOGHADIYA[now.weekday()]):
        s = sunset + night_len * i
        e = sunset + night_len * (i + 1)
        segments.append({"name": name, "quality": CHOGHADIYA_LABELS.get(name, ""),
                         "start": s, "end": e, "period": "Night"})

    # Keep only segments still pending (end is in the future)
    pending = [seg for seg in segments if seg["end"] > now]
    return {"now": now, "today": today, "next_sunrise": next_sunrise,
            "segments": pending}


# ---------------------------------------------------------------------------
# Special auspicious yogas: Amrit Siddhi & Sarvartha Siddhi
# Formed by weekday + nakshatra combinations. The yoga is active during the
# overlap of that weekday (sunrise→next sunrise) and that nakshatra's window.
# Weekday key: Python weekday (Mon=0 .. Sun=6)
# ---------------------------------------------------------------------------

# Amrit Siddhi Yoga — the stricter, classic set (one nakshatra per weekday)
AMRIT_SIDDHI = {
    6: ["Hasta"],        # Sunday
    0: ["Mrigashira"],   # Monday
    1: ["Ashwini"],      # Tuesday
    2: ["Anuradha"],     # Wednesday
    3: ["Pushya"],       # Thursday
    4: ["Revati"],       # Friday
    5: ["Rohini"],       # Saturday
}

# Sarvartha Siddhi Yoga — mainstream Drik-aligned set (multiple per weekday)
SARVARTHA_SIDDHI = {
    # Drik-aligned consensus (Sunday has NO Ashlesha; Thu/Fri include Punarvasu).
    6: ["Ashwini", "Pushya", "Hasta", "Mula", "Uttara Phalguni",
        "Uttara Ashadha", "Uttara Bhadrapada"],                       # Sunday
    0: ["Rohini", "Mrigashira", "Pushya", "Anuradha", "Shravana"],    # Monday
    1: ["Ashwini", "Krittika", "Ashlesha", "Uttara Bhadrapada"],      # Tuesday
    2: ["Rohini", "Mrigashira", "Krittika", "Anuradha", "Hasta"],     # Wednesday
    3: ["Ashwini", "Punarvasu", "Pushya", "Anuradha", "Revati"],      # Thursday
    4: ["Ashwini", "Punarvasu", "Anuradha", "Revati", "Shravana"],    # Friday
    5: ["Rohini", "Swati", "Shravana"],                               # Saturday
}


def _nak_window_containing(moment):
    """
    Return (nak_name, start_dt, end_dt) for the nakshatra active at `moment`,
    guaranteeing start <= moment < end.

    end: the first time after `moment` the nakshatra index changes.
    start: the last time at or before `moment` the index became the current one
           (i.e. the moment the previous nakshatra ended).
    """
    idx = _nak_idx(_jd_ut(moment))
    name = NAKS[idx]

    # end — walk forward until the index differs, then bisect that interval.
    end = None
    step = timedelta(minutes=10)
    t = moment
    for _ in range(int(48 * 6)):          # up to 48h ahead
        nxt = t + step
        if _nak_idx(_jd_ut(nxt)) != idx:
            a, b = t, nxt
            for _ in range(40):
                m = a + (b - a) / 2
                if _nak_idx(_jd_ut(m)) == idx:
                    a = m
                else:
                    b = m
            end = b                        # first instant of the next nakshatra
            break
        t = nxt

    # start — walk backward until the index differs, then bisect that interval.
    start = None
    t = moment
    for _ in range(int(48 * 6)):          # up to 48h back
        prev = t - step
        if _nak_idx(_jd_ut(prev)) != idx:
            a, b = prev, t
            for _ in range(40):
                m = a + (b - a) / 2
                if _nak_idx(_jd_ut(m)) == idx:
                    b = m                  # still current -> move left bound up
                else:
                    a = m
            start = b                      # first instant of THIS nakshatra
            break
        t = prev

    return name, start, end


def _special_yoga(moment, table):
    """
    Check whether `moment`'s weekday+nakshatra forms a yoga in `table`.
    The active window = overlap of the weekday's daily span (this sunrise to
    next sunrise) and the nakshatra's window. Returns dict or None.
    """
    moment = moment.astimezone(IST)
    # Determine the 'vedic day' span: from today's sunrise to tomorrow's sunrise.
    today_sr = _sun_event(moment.date(), rise=True)
    if moment < today_sr:
        # belongs to previous vedic day
        day_start = _sun_event((moment - timedelta(days=1)).date(), rise=True)
        day_end = today_sr
        weekday = (moment - timedelta(days=1)).weekday()
    else:
        day_start = today_sr
        day_end = _sun_event((moment + timedelta(days=1)).date(), rise=True)
        weekday = moment.weekday()

    valid_naks = table.get(weekday, [])
    if not valid_naks:
        return None

    nak_name, nak_start, nak_end = _nak_window_containing(moment)
    if nak_name not in valid_naks:
        return None

    # overlap of [day_start, day_end] and [nak_start, nak_end]
    start = max(day_start, nak_start) if nak_start else day_start
    end = min(day_end, nak_end) if nak_end else day_end
    if start >= end:
        return None
    return {"nakshatra": nak_name, "start": start, "end": end}


def special_yogas(moment=None):
    """Return any Amrit Siddhi / Sarvartha Siddhi yoga active at `moment`."""
    if moment is None:
        moment = datetime.now(IST)
    moment = moment.astimezone(IST)
    result = {}
    a = _special_yoga(moment, AMRIT_SIDDHI)
    s = _special_yoga(moment, SARVARTHA_SIDDHI)
    if a:
        result["Amrit Siddhi Yoga"] = a
    if s:
        result["Sarvartha Siddhi Yoga"] = s
    return result


# ---------------------------------------------------------------------------
# Budha-Aditya Yoga: planetary conjunction of Sun (Aditya) + Mercury (Budha)
# in the same sidereal sign. Spans days/weeks, so we report the active date
# range. Mercury within ~14° of the Sun is flagged as combust (weakened).
# ---------------------------------------------------------------------------

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra",
         "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]

MERCURY_COMBUST_ORB = 14.0  # degrees (direct Mercury, Parashari)


def _sign_of(jd, body):
    lon = _sid_lon(jd, body)
    return int(lon // 30), lon


def budha_aditya(moment=None):
    """
    Return Budha-Aditya Yoga info if Sun & Mercury share a sign at `moment`,
    else None. Includes the active date range and a combust flag.
    """
    if moment is None:
        moment = datetime.now(IST)
    moment = moment.astimezone(IST)

    noon = moment.replace(hour=12, minute=0, second=0, microsecond=0)
    jd0 = _jd_ut(noon)
    sun_sign, sun_lon = _sign_of(jd0, swe.SUN)
    mer_sign, mer_lon = _sign_of(jd0, swe.MERCURY)

    if sun_sign != mer_sign:
        return None

    sep = abs((sun_lon - mer_lon + 180) % 360 - 180)
    combust = sep <= MERCURY_COMBUST_ORB

    # Find the active range with hourly precision at the boundaries so the
    # start/end dates match the actual sign-ingress moments.
    def shares_sign_at(dt):
        j = _jd_ut(dt)
        return _sign_of(j, swe.SUN)[0] == _sign_of(j, swe.MERCURY)[0]

    # walk backward in hours to the first hour they share a sign
    start = noon
    for _ in range(60 * 24):
        prev = start - timedelta(hours=1)
        if shares_sign_at(prev):
            start = prev
        else:
            break
    # walk forward in hours to the last hour they share a sign
    end = noon
    for _ in range(60 * 24):
        nxt = end + timedelta(hours=1)
        if shares_sign_at(nxt):
            end = nxt
        else:
            break

    return {
        "sign": SIGNS[sun_sign],
        "start_date": start.date(),
        "end_date": end.date(),
        "combust": combust,
        "separation": round(sep, 1),
    }
