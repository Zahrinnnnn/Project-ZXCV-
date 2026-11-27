from datetime import date, datetime, timezone

from zxcv.core.config import Config
from zxcv.core.splits import split_of

# Fixed dates, so these tests check the logic and not whichever periods the project uses today.
CFG = Config("research", "XAUUSD", "INFO", None, None,
             data_start=date(2024, 1, 1), research_end=date(2025, 6, 30), validation_end=date(2026, 3, 31))


def at(y, m, d, hour=0):
    return datetime(y, m, d, hour, tzinfo=timezone.utc)


def test_periods_follow_the_config_dates():
    assert split_of(at(2023, 12, 31, 23), CFG) == "outside"
    assert split_of(at(2024, 1, 1), CFG) == "research"
    assert split_of(at(2025, 6, 30, 23), CFG) == "research"
    assert split_of(at(2025, 7, 1), CFG) == "validation"
    assert split_of(at(2026, 3, 31, 23), CFG) == "validation"
    assert split_of(at(2026, 4, 1), CFG) == "test"
