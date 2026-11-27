from datetime import datetime, timezone

from zxcv.core.config import Config
from zxcv.core.splits import split_of

CFG = Config("research", "XAUUSD", "INFO", None, None)  # default periods


def at(y, m, d, hour=0):
    return datetime(y, m, d, hour, tzinfo=timezone.utc)


def test_periods_follow_the_config_dates():
    assert split_of(at(2023, 12, 31, 23), CFG) == "outside"
    assert split_of(at(2024, 1, 1), CFG) == "research"
    assert split_of(at(2025, 6, 30, 23), CFG) == "research"
    assert split_of(at(2025, 7, 1), CFG) == "validation"
    assert split_of(at(2026, 3, 31, 23), CFG) == "validation"
    assert split_of(at(2026, 4, 1), CFG) == "test"
