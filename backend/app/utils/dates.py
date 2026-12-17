from __future__ import annotations

import datetime as dt
import re
from typing import Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    KOLKATA_TZ: dt.tzinfo = ZoneInfo("Asia/Kolkata")
except ZoneInfoNotFoundError:
    KOLKATA_TZ = dt.timezone(dt.timedelta(hours=5, minutes=30), name="Asia/Kolkata")

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}


def today_kolkata() -> dt.date:
    """Return current date in Asia/Kolkata timezone."""
    return dt.datetime.now(KOLKATA_TZ).date()


def parse_date_string(raw: str) -> Optional[dt.date]:
    """Deterministically parse common date formats (ISO, DD/MM/YYYY, DD Month YYYY)."""
    if not raw:
        return None
    s = raw.strip()

    # ISO YYYY-MM-DD
    m = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if m:
        try:
            return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            return None

    # DD/MM/YYYY or DD-MM-YYYY
    m = re.match(r"^(\d{1,2})[-/](\d{1,2})[-/](\d{4})$", s)
    if m:
        try:
            return dt.date(int(m.group(3)), int(m.group(2)), int(m.group(1)))
        except ValueError:
            return None

    # DD Month YYYY (e.g. 30 July 2025)
    m = re.match(r"^(\d{1,2})\s+([A-Za-z]+),?\s+(\d{4})$", s)
    if m:
        month = MONTH_MAP.get(m.group(2).lower())
        if month:
            try:
                return dt.date(int(m.group(3)), month, int(m.group(1)))
            except ValueError:
                return None

    # Month DD, YYYY (e.g. July 30, 2025)
    m = re.match(r"^([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})$", s)
    if m:
        month = MONTH_MAP.get(m.group(1).lower())
        if month:
            try:
                return dt.date(int(m.group(3)), month, int(m.group(2)))
            except ValueError:
                return None

    return None


def compute_validity_status(
    expiry_date: Optional[dt.date],
    reference_date: Optional[dt.date] = None,
) -> Tuple[str, Optional[int]]:
    """Compute validity bucket and remaining days using Asia/Kolkata calendar date."""
    if expiry_date is None:
        return "unknown", None

    today = reference_date or today_kolkata()
    delta_days = (expiry_date - today).days

    if delta_days < 0:
        return "expired", delta_days
    if delta_days <= 7:
        return "expiring_7d", delta_days
    if delta_days <= 30:
        return "expiring_30d", delta_days
    return "valid", delta_days
