from datetime import datetime, time

from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")

MARKET_OPEN = time(9, 30)
MARKET_CLOSE = time(16, 0)


def is_market_open() -> bool:
    now = datetime.now(ET)
    if now.weekday() >= 5:  # Saturday/Sunday
        return False
    current_time = now.time()
    return MARKET_OPEN <= current_time <= MARKET_CLOSE


def next_market_open() -> datetime:
    now = datetime.now(ET)
    candidate = now.replace(hour=9, minute=30, second=0, microsecond=0)
    if now.time() >= MARKET_CLOSE or now.weekday() >= 5:
        # Move to next weekday
        days_ahead = 1
        while (now + __import__("datetime").timedelta(days=days_ahead)).weekday() >= 5:
            days_ahead += 1
        candidate = (now + __import__("datetime").timedelta(days=days_ahead)).replace(
            hour=9, minute=30, second=0, microsecond=0
        )
    return candidate
