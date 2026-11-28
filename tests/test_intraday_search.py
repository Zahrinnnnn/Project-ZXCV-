from datetime import date

import numpy as np
import pandas as pd
import pytest

from zxcv.research.data import ResearchDataError, load_range
from zxcv.research.intraday_search import prior_day_signals, range_breaks, simulate


def bars(start, path, freq="1min"):
    """M1 bars from (open, high, low, close) tuples, all tradable."""
    index = pd.date_range(start, periods=len(path), freq=freq, tz="UTC")
    return pd.DataFrame(path, columns=["open", "high", "low", "close"], index=index).assign(no_trade=False)


def flat(n, price=100.0):
    return [(price, price + 0.5, price - 0.5, price)] * n


ATR = pd.Series([2.0], index=pd.DatetimeIndex(["2026-03-02 00:00"], tz="UTC"))


def test_exit_a_holds_sixty_minutes_and_exit_b_hits_the_target():
    path = flat(30) + [(100, 104, 100, 103)] + flat(39, 103)
    m1 = bars("2026-03-02 09:00", path)
    entry = pd.Series([1], index=m1.index[:1])
    a = simulate(m1, entry, None, ATR)
    assert a["reason"].iloc[0] == "time" and np.isclose(a["gross"].iloc[0], 3.0)
    b = simulate(m1, entry, 1.5, ATR)
    assert b["reason"].iloc[0] == "target" and np.isclose(b["gross"].iloc[0], 3.0)


def test_same_bar_stop_and_target_counts_as_a_stop_and_short_mirrors():
    path = flat(5) + [(100, 104, 97, 100)] + flat(54)
    m1 = bars("2026-03-02 09:00", path)
    long = simulate(m1, pd.Series([1], index=m1.index[:1]), 1.5, ATR)
    short = simulate(m1, pd.Series([-1], index=m1.index[:1]), 1.5, ATR)
    assert long["reason"].iloc[0] == "stop" and np.isclose(long["gross"].iloc[0], -2.0)
    assert short["reason"].iloc[0] == "stop" and np.isclose(short["gross"].iloc[0], -2.0)


def test_entry_is_skipped_when_the_hour_holds_a_no_trade_bar_or_too_few_bars():
    m1 = bars("2026-03-02 09:00", flat(60))
    m1.loc[m1.index[40], "no_trade"] = True
    assert simulate(m1, pd.Series([1], index=m1.index[:1]), None, ATR).empty
    short_hour = bars("2026-03-02 09:00", flat(30))
    assert simulate(short_hour, pd.Series([1], index=short_hour.index[:1]), None, ATR).empty


def test_range_break_enters_the_bar_after_the_first_close_outside():
    path = flat(30) + flat(5) + [(100, 102, 100, 101)] + flat(10, 101) + [(101, 101, 98, 98.5)]
    m1 = bars("2026-03-02 08:00", path)            # March: London is UTC, so 08:00 local is 08:00 UTC
    london = ("Europe/London", 8 * 60, 30)
    entries = range_breaks(m1, london, ("Europe/London", 8 * 60 + 30, 120))
    assert list(entries) == [1] and entries.index[0] == m1.index[36]


def test_prior_day_break_and_sweep():
    day1 = bars("2026-03-02 22:00", flat(60))                                # broker day 2026-03-03 starts 22:00 UTC
    day2_path = flat(10) + [(100, 101.5, 100, 100.2)] + [(100.2, 100.4, 99.8, 99.9)] + [(99.9, 101, 99.9, 100.8)] + flat(20)
    day2 = bars("2026-03-03 22:00", day2_path)
    m1 = pd.concat([day1, day2])
    breaks, sweeps = prior_day_signals(m1)
    assert list(breaks) == [1] and breaks.index[0] == day2.index[13]          # first close above 100.5
    assert list(sweeps) == [-1] and sweeps.index[0] == day2.index[11]         # poke on bar 10 closed back inside


def test_load_range_refuses_the_locked_period():
    cfg = type("Cfg", (), {"validation_end": date(2026, 12, 31)})()
    with pytest.raises(ResearchDataError):
        load_range(None, 1, cfg, date(2026, 1, 1), date(2027, 1, 5))
