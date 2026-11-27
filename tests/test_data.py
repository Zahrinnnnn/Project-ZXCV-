import json
from datetime import date, datetime, timezone

import pytest
from fake_mt5 import EPOCH, FakeMt5, make_bars, make_tick, make_ticks

from zxcv.core.clock import offset_matches, server_epoch_to_utc, utc_to_display
from zxcv.core.config import Config
from zxcv.data.collector import monitor_quotes
from zxcv.data.historical import DataError, collect_bars, collect_ticks, session
from zxcv.data.report import build_report
from zxcv.data.storage import Storage
from zxcv.data.validation import validate_bars, validate_ticks

NOW = datetime(2026, 11, 27, 7, 0, tzinfo=timezone.utc)
NOW_EPOCH = int(NOW.timestamp()) + 2 * 3600  # server clock in winter: UTC+2


def cfg(**kw):
    return Config("research", "XAUUSD", "INFO", kw.pop("login", None), kw.pop("server", None), **kw)


@pytest.fixture
def store(tmp_path):
    with Storage(tmp_path / "t.db") as s:
        yield s


def live_mt5(**kw):
    return FakeMt5(tick=make_tick(time=NOW_EPOCH), **kw)


# --- time -------------------------------------------------------------------

def test_winter_and_summer_server_time_to_utc():
    winter = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc).timestamp()
    summer = datetime(2026, 7, 15, 12, 0, tzinfo=timezone.utc).timestamp()
    # The same server clock reading is 2 hours behind UTC in winter and 3 in summer.
    assert server_epoch_to_utc(winter, "Europe/Athens").hour == 10
    assert server_epoch_to_utc(summer, "Europe/Athens").hour == 9


def test_malaysia_has_no_summer_time():
    for month in (1, 7):
        utc = datetime(2026, month, 15, 0, 0, tzinfo=timezone.utc)
        assert utc_to_display(utc, "Asia/Kuala_Lumpur").hour == 8


def test_offset_check_fresh_stale_and_wrong_zone():
    assert offset_matches(NOW_EPOCH, NOW, "Europe/Athens")
    assert not offset_matches(NOW_EPOCH - 7200, NOW, "Europe/Athens")  # stale tick
    assert not offset_matches(NOW_EPOCH, NOW, "Asia/Kuala_Lumpur")


# --- storage ----------------------------------------------------------------

def make_dataset(store, kind="bars", timeframe="M1"):
    return store.create_dataset(
        kind=kind, company="B", server="S", broker_symbol="XAUUSD.c", canonical_symbol="XAUUSD",
        point=0.01, digits=2, broker_timezone="Europe/Athens", tz_verified=True,
        collected_at_utc=NOW.isoformat(), timeframe=timeframe)


def test_bars_round_trip_with_metadata(store):
    ds = make_dataset(store)
    rows = [(100, 1.0, 2.0, 0.5, 1.5, 10, 30, 0), (160, 1.5, 2.5, 1.0, 2.0, 11, 31, 0)]
    store.add_bars(ds, rows)
    assert store.load_bars(ds) == rows
    meta = store.get_dataset(ds)
    assert (meta["row_count"], meta["start_epoch"], meta["end_epoch"]) == (2, 100, 160)
    assert meta["broker_symbol"] == "XAUUSD.c" and meta["tz_verified"] == 1


def test_raw_ticks_keep_duplicates_and_order(store):
    ds = make_dataset(store, "ticks", None)
    rows = [(2000, 1.0, 1.1, 0.0, 0, 6, None), (1000, 1.0, 1.1, 0.0, 0, 6, None),
            (1000, 1.0, 1.1, 0.0, 0, 6, None)]
    store.add_ticks(ds, rows)
    assert store.load_ticks(ds) == rows
    assert store.get_dataset(ds)["start_epoch"] == 1


def test_rows_for_unknown_dataset_are_refused(store):
    with pytest.raises(Exception, match="FOREIGN KEY"):
        store.add_bars(99, [(1, 1, 1, 1, 1, 1, 1, 1)])


# --- validation -------------------------------------------------------------

def test_clean_ticks_are_ok():
    result = validate_ticks([(1000, 2000.0, 2000.3), (2000, 2000.1, 2000.5)])
    assert result["ok"] and not result["warnings"]
    assert result["spread_min"] == pytest.approx(0.3) and result["spread_max"] == pytest.approx(0.4)


def test_tick_problems():
    assert not validate_ticks([])["ok"]
    assert not validate_ticks([(2000, 1.0, 1.1), (1000, 1.0, 1.1)])["ok"]  # back in time
    assert not validate_ticks([(1000, 2001.0, 2000.0)])["ok"]  # crossed
    assert not validate_ticks([(1000, 0.0, 1.0)])["ok"]  # zero bid


def test_tick_warnings_do_not_fail():
    result = validate_ticks([(1000, 1.0, 1.1), (1000, 1.0, 1.1), (1000 + 400_000, 1.0, 1.1)])
    assert result["ok"] and len(result["warnings"]) == 2  # duplicate and a 400 s gap


def test_bar_checks():
    good = [(0, 1, 2, 0.5, 1.5), (60, 1, 2, 0.5, 1.5)]
    assert validate_bars(good, 60)["ok"]
    assert not validate_bars([(0, 1, 2, 0.5, 3.0)], 60)["ok"]  # close above high
    assert not validate_bars([(60, 1, 2, 0.5, 1.5), (0, 1, 2, 0.5, 1.5)], 60)["ok"]
    gap = validate_bars([(0, 1, 2, 0.5, 1.5), (240, 1, 2, 0.5, 1.5)], 60)
    assert gap["ok"] and gap["missing_bars"] == 3


# --- history ----------------------------------------------------------------

def test_session_checks_identity_and_always_shuts_down():
    mt5 = live_mt5(login=1)
    with pytest.raises(DataError, match="login"):
        with session(mt5, cfg(login=2), NOW):
            pass
    assert mt5.closed


def test_session_fails_when_init_fails():
    with pytest.raises(DataError, match="initialize"):
        with session(FakeMt5(init_ok=False), cfg(), NOW):
            pass


def test_session_flags_unverified_timezone_but_still_runs():
    with session(FakeMt5(tick=make_tick(time=NOW_EPOCH - 7200)), cfg(), NOW) as source:
        assert not source.tz_verified
    with session(live_mt5(), cfg(), NOW) as source:
        assert source.tz_verified and source.broker_timezone == "Europe/Athens"


def test_collect_bars_skips_forming_bar_and_stores(store):
    mt5 = live_mt5()
    with session(mt5, cfg(), NOW) as source:
        ds = collect_bars(mt5, source, store, "M1", 5, NOW)
    assert mt5.rates_args[2] == 1  # start at position 1, not the open bar
    assert store.get_dataset(ds)["row_count"] == 5


def test_collect_bars_since_keeps_only_closed_bars(store):
    mt5 = live_mt5()
    mt5.bars = make_bars([NOW_EPOCH - 180, NOW_EPOCH - 120, NOW_EPOCH - 60, NOW_EPOCH])
    with session(mt5, cfg(), NOW) as source:
        ds = collect_bars(mt5, source, store, "M1", 0, NOW, since=date(2024, 1, 1))
    _, _, start, end = mt5.range_args
    assert start == datetime(2024, 1, 1, tzinfo=timezone.utc) and end.timestamp() == NOW_EPOCH
    assert store.get_dataset(ds)["row_count"] == 3  # the bar opening at the last tick is still forming


def test_collect_bars_refuses_bad_input(store):
    mt5 = live_mt5()
    with session(mt5, cfg(), NOW) as source:
        with pytest.raises(DataError, match="timeframe"):
            collect_bars(mt5, source, store, "M7", 5, NOW)
        mt5.bars = None
        with pytest.raises(DataError, match="no bars"):
            collect_bars(mt5, source, store, "M1", 5, NOW)
    assert store.list_datasets() == []  # nothing half-written


def test_collect_ticks_uses_broker_clock_for_range(store):
    mt5 = live_mt5()
    mt5.ticks = make_ticks([(NOW_EPOCH - 100 + i) * 1000 for i in range(5)])
    with session(mt5, cfg(), NOW) as source:
        ds = collect_ticks(mt5, source, store, 1, NOW)
    _, start, end, _ = mt5.ticks_args
    assert end.timestamp() == NOW_EPOCH and end.timestamp() - start.timestamp() == 3600
    assert store.get_dataset(ds)["row_count"] == 5


def test_long_tick_ranges_are_fetched_in_chunks_with_no_loss(store):
    mt5 = live_mt5()
    stamps = [(NOW_EPOCH - 3600 * h) * 1000 for h in (1, 100, 200, 300, 399)]  # spans 3 weekly chunks
    calls = []

    def copy_ticks_range(symbol, start, end, flags):
        calls.append((start, end))
        lo, hi = start.timestamp() * 1000, end.timestamp() * 1000
        inside = [s for s in stamps if lo <= s < hi]
        return make_ticks(inside) if inside else None

    mt5.copy_ticks_range = copy_ticks_range
    with session(mt5, cfg(), NOW) as source:
        ds = collect_ticks(mt5, source, store, 400, NOW)
    assert len(calls) == 3 and store.get_dataset(ds)["row_count"] == 5


def test_ticks_outside_requested_range_are_refused(store):
    mt5 = live_mt5()
    mt5.ticks = make_ticks([(NOW_EPOCH - 99999) * 1000])
    with session(mt5, cfg(), NOW) as source:
        with pytest.raises(DataError, match="outside"):
            collect_ticks(mt5, source, store, 1, NOW)
    assert store.list_datasets() == []


# --- live monitor -----------------------------------------------------------

class Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run_monitor(store, ticks, seconds, stale_after=30):
    mt5 = live_mt5()
    mt5.tick = ticks
    clock = Clock()
    with session(mt5, cfg(), NOW) as source:
        mt5.tick = ticks
        return monitor_quotes(mt5, source, store, seconds, poll_s=1, stale_after_s=stale_after,
                              clock=clock, sleep=clock.sleep)


def test_monitor_stores_only_changes_and_counts_stale(store):
    a, b = make_tick(2000.0, 2000.3, time_msc=1), make_tick(2000.1, 2000.4, time_msc=2)
    summary = run_monitor(store, [a, a, b], seconds=10, stale_after=3)
    assert summary["quotes"] == 2 and summary["polls"] == 10
    assert summary["stale_events"] == 1  # one stretch, counted once
    rows = store.load_ticks(summary["dataset"])
    assert [r[0] for r in rows] == [1, 2] and rows[0][6] is not None  # receive time saved


def test_monitor_counts_missing_ticks_as_stale(store):
    summary = run_monitor(store, None, seconds=5, stale_after=2)
    assert summary["quotes"] == 0 and summary["missed_polls"] == 5 and summary["stale_events"] == 1


# --- report -----------------------------------------------------------------

def test_report_shows_utc_and_malaysia_time(store):
    ds = make_dataset(store)
    server_noon = int(datetime(2026, 7, 15, 12, 0, tzinfo=timezone.utc).timestamp())  # summer
    store.add_bars(ds, [(server_noon, 1, 2, 0.5, 1.5, 1, 1, 0), (server_noon + 60, 1, 2, 0.5, 1.5, 1, 1, 0)])
    item = build_report(store, "Asia/Kuala_Lumpur")[0]
    assert item["quality"]["ok"]
    assert item["dataset"]["start"]["utc"].startswith("2026-07-15T09:00")  # summer: UTC+3
    assert item["dataset"]["start"]["display"].startswith("2026-07-15T17:00")  # Malaysia UTC+8
    json.dumps(item, default=str)


def test_report_warns_when_timezone_unverified(store):
    ds = store.create_dataset(
        kind="ticks", company="B", server="S", broker_symbol="X", canonical_symbol="X", point=0.01,
        digits=2, broker_timezone="Europe/Athens", tz_verified=False, collected_at_utc=NOW.isoformat())
    store.add_ticks(ds, [(1000, 2000.0, 2000.3, 0.0, 0, 6, None)])
    item = build_report(store, "Asia/Kuala_Lumpur")[0]
    assert item["quality"]["spread_points_mean"] == 30.0
    assert any("not verified" in w for w in item["quality"]["warnings"])
