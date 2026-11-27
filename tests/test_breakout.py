import numpy as np
import pandas as pd

from zxcv.research.breakout import (
    LOOKBACK, continuation, day_level_t, pick_trades, placebo_random_direction, placebo_random_times,
    range_width, signal)
from zxcv.research.leakage import assert_no_lookahead


def m1(n=40, start="2025-03-03 08:00", seed=0, step=0.2):
    rng = np.random.default_rng(seed)
    close = 2000 + rng.normal(0, step, n).cumsum()
    index = pd.date_range(start, periods=n, freq="1min", tz="UTC")
    return pd.DataFrame({"open": close, "high": close + 0.1, "low": close - 0.1, "close": close,
                         "tick_volume": 10, "spread": 20, "real_volume": 0}, index=index)


def test_range_uses_only_the_bars_before_and_goes_blank_across_a_closure():
    b = m1(40)
    r = range_width(b)
    assert r["hi"].iloc[LOOKBACK] == b["high"].iloc[:LOOKBACK].max()   # bar 30 sees bars 0 to 29
    assert r["lo"].iloc[LOOKBACK] == b["low"].iloc[:LOOKBACK].min()
    assert r["hi"].iloc[:LOOKBACK].isna().all()
    gapped = range_width(b.drop(b.index[10]))
    assert gapped["hi"].iloc[LOOKBACK:].isna().all()


def test_pick_trades_takes_one_position_at_a_time():
    index = pd.date_range("2025-03-03 08:00", periods=30, freq="1min", tz="UTC")
    direction = pd.Series(0, index=index)
    direction.iloc[[0, 3, 5, 12, 20]] = [1, 1, -1, 1, -1]
    ok = pd.Series(True, index=index)
    taken = pick_trades(direction, ok, hold=5)
    assert list(taken.index.minute) == [0, 5, 12, 20]   # 08:03 is skipped, 08:05 is free again
    assert not pick_trades(direction, ok & False, 5).size


def test_continuation_is_signed_with_the_breakout_and_a_random_direction_averages_nothing():
    index = pd.date_range("2025-03-03 08:00", periods=60, freq="1min", tz="UTC")
    bars = pd.DataFrame({"open": np.arange(60) * 1.0 + 2000}, index=index)   # price rises $1 a minute
    trades = pd.Series([1, -1], index=[index[0], index[20]])
    frame = continuation(bars, trades, 5)
    assert list(frame["signed"]) == [5.0, -5.0]                  # the sell lost $5 as price kept rising
    big = pd.DataFrame({"day": pd.Timestamp("2025-03-03", tz="UTC"), "signed": np.full(4000, 0.3)})
    mean, p95 = placebo_random_direction(big)
    assert abs(mean) < 0.01 and p95 < 0.02 and day_level_t(big)[0] < 0.31


def test_random_times_placebo_shows_drift_and_needs_enough_eligible_bars():
    change = pd.Series(np.full(1000, 0.5))                       # price always rises 0.5
    ok = pd.Series(True, index=change.index)
    mean, p95 = placebo_random_times(change, ok, trades=100, buy_share=1.0)
    assert mean == 0.5 and p95 == 0.5                           # all buys in a rising market win
    assert np.isnan(placebo_random_times(change, ok, trades=2000, buy_share=1.0)[0])


def test_signal_uses_no_future_data():
    b = m1(9000, seed=3, step=0.3)
    b.iloc[8000:8040, b.columns.get_loc("high")] += 3.0   # a burst, so some breakouts exist
    assert_no_lookahead(lambda x: signal(x).to_frame("s"), b, cuts=[7500, 8020, 8800])
