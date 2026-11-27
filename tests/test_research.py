from datetime import date, datetime, timezone

import pandas as pd
import pytest

from zxcv.core.clock import server_epoch_to_utc
from zxcv.core.config import Config
from zxcv.data.storage import Storage
from zxcv.research.costs import profile_stability, spread_profile
from zxcv.research.data import ResearchDataError, load_bars

# Fixed dates, so these tests check the logic and not whichever periods the project uses today.
CFG = Config("research", "XAUUSD", "INFO", None, None,
             data_start=date(2024, 1, 1), research_end=date(2025, 6, 30), validation_end=date(2026, 3, 31))


def server_epoch(year, month, day, hour=0, minute=0):
    """Broker wall-clock reading, as MT5 reports it (labelled as UTC)."""
    return int(datetime(year, month, day, hour, minute, tzinfo=timezone.utc).timestamp())


@pytest.fixture
def store(tmp_path):
    with Storage(tmp_path / "t.db") as s:
        yield s


def bar_dataset(store, epochs, kind="bars"):
    ds = store.create_dataset(
        kind=kind, company="B", server="S", broker_symbol="XAUUSD.c", canonical_symbol="XAUUSD",
        point=0.01, digits=2, broker_timezone="Europe/Athens", tz_verified=True,
        collected_at_utc="2026-11-27T00:00:00+00:00", timeframe="M1")
    store.add_bars(ds, [(t, 2000.0, 2001.0, 1999.0, 2000.5, 5, 30, 0) for t in epochs])
    return ds


def test_final_test_period_is_dropped_and_cannot_be_requested(store):
    ds = bar_dataset(store, [
        server_epoch(2023, 12, 31, 12),   # before data_start
        server_epoch(2024, 6, 3, 12),     # research
        server_epoch(2025, 9, 3, 12),     # validation
        server_epoch(2026, 5, 4, 12),     # final test
    ])
    assert len(load_bars(store, ds, CFG, ("research",))) == 1
    assert len(load_bars(store, ds, CFG, ("research", "validation"))) == 2
    with pytest.raises(ResearchDataError, match="not available"):
        load_bars(store, ds, CFG, ("test",))


def test_index_is_utc_with_winter_and_summer_time(store):
    ds = bar_dataset(store, [server_epoch(2024, 1, 15, 12), server_epoch(2024, 7, 15, 12)])
    frame = load_bars(store, ds, CFG, ("research",))
    assert [t.hour for t in frame.index] == [10, 9]  # UTC+2 in winter, UTC+3 in summer
    assert str(frame.index.tz) == "UTC"


def test_bulk_conversion_matches_the_single_value_rule(store):
    epochs = [server_epoch(2024, m, 10, 8, 30) for m in range(1, 13)]
    frame = load_bars(store, bar_dataset(store, epochs), CFG, ("research", "validation"))
    for epoch, stamp in zip(epochs, frame.index):
        assert stamp.to_pydatetime() == server_epoch_to_utc(epoch, "Europe/Athens")


def test_out_of_order_bars_are_refused(store):
    ds = bar_dataset(store, [server_epoch(2024, 3, 4, 10, 1), server_epoch(2024, 3, 4, 10, 0)])
    with pytest.raises(ResearchDataError, match="strictly increasing"):
        load_bars(store, ds, CFG)


def test_ticks_dataset_is_refused(store):
    ds = bar_dataset(store, [], kind="ticks")
    with pytest.raises(ResearchDataError, match="not a bars dataset"):
        load_bars(store, ds, CFG)


def utc_bars(rows):
    """rows: (utc timestamp, spread, high, low). Open and close are placeholders."""
    index = pd.DatetimeIndex([pd.Timestamp(r[0], tz="UTC") for r in rows])
    return pd.DataFrame({"open": 1.0, "high": [r[2] for r in rows], "low": [r[3] for r in rows],
                         "close": 1.0, "spread": [r[1] for r in rows]}, index=index)


def five_minutes(start, spread, high, low):
    return [(pd.Timestamp(start) + pd.Timedelta(minutes=i), spread, high, low) for i in range(5)]


def test_profile_groups_by_new_york_hour_and_labels_malaysia_time():
    # 15:00 UTC in January is 10:00 New York. 14:00 UTC in July is also 10:00 New York.
    rows = five_minutes("2025-01-15 15:00", 40, 2002.0, 2000.0) + five_minutes("2025-07-15 14:00", 20, 2002.0, 2000.0)
    profile = spread_profile(utc_bars(rows), point=0.01)
    assert list(profile.index) == [10]
    assert profile.loc[10, "bars"] == 10 and profile.loc[10, "spread_median"] == 30
    assert (profile.loc[10, "myt_us_winter"], profile.loc[10, "myt_us_summer"]) == (23, 22)
    assert profile.loc[10, "m5_range_median"] == pytest.approx(2.0)
    assert profile.loc[10, "spread_pct_of_m5_range"] == pytest.approx(15.0)  # $0.30 of a $2.00 range


def test_zero_spread_bars_are_left_out():
    rows = five_minutes("2025-01-15 15:00", 40, 2002.0, 2000.0)
    rows[0] = (rows[0][0], 0, 2002.0, 2000.0)
    assert spread_profile(utc_bars(rows), 0.01).loc[10, "bars"] == 4


def test_incomplete_five_minute_windows_are_left_out():
    rows = five_minutes("2025-01-15 15:00", 40, 2002.0, 2000.0)[:4]
    assert spread_profile(utc_bars(rows), 0.01)["m5_range_median"].isna().all()


def test_stability_reports_the_largest_difference():
    base = utc_bars(five_minutes("2025-01-15 15:00", 40, 2002.0, 2000.0))
    wider = utc_bars(five_minutes("2025-01-15 15:00", 55, 2002.0, 2000.0))
    assert profile_stability(spread_profile(base, 0.01), spread_profile(wider, 0.01)) == (15.0, 10)
