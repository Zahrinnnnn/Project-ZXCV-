"""Time rules. Storage keeps the broker's raw server time. Convert only through here.

MT5 reports server wall-clock time as if it were UTC. The broker's real zone,
with its own summer time, is set in config as an IANA name.
"""

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

__all__ = ["ZoneInfoNotFoundError", "server_epoch_to_utc", "utc_to_display", "offset_matches"]


def server_epoch_to_utc(epoch: float, broker_tz: str) -> datetime:
    wall = datetime.fromtimestamp(epoch, tz=timezone.utc).replace(tzinfo=None)
    # shortcut: the repeated hour when summer time ends maps to its first pass, fix if sub-hour accuracy matters there
    return wall.replace(tzinfo=ZoneInfo(broker_tz)).astimezone(timezone.utc)


def utc_to_display(moment: datetime, display_tz: str) -> datetime:
    return moment.astimezone(ZoneInfo(display_tz))


def offset_matches(tick_server_epoch: float, now_utc: datetime, broker_tz: str,
                   tolerance_s: float = 120) -> bool:
    """True when a fresh tick's server time agrees with the configured zone right now.

    False means unverified, not wrong: a stale tick (market closed) also gives False.
    """
    expected = now_utc.astimezone(ZoneInfo(broker_tz)).utcoffset().total_seconds()
    return abs((tick_server_epoch - now_utc.timestamp()) - expected) <= tolerance_s
