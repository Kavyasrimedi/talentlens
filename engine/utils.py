"""Small helpers shared by the engine modules."""
from datetime import datetime


def norm(text):
    """Lowercase + trim. Safe for None."""
    return str(text).lower().strip() if text else ""


def num(value, default=0.0):
    """Return value as a float, or `default` if it is missing / not numeric."""
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def parse_date(text):
    """Parse 'YYYY-MM-DD' (or 'YYYY-MM', 'YYYY') into a date. Returns None if invalid."""
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y-%m", "%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None
