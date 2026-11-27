import numpy as np
import pandas as pd

from zxcv.research.m5follow import eligible, forward_change, pick_trades, signal


def make(closes, start="2026-02-02 08:00"):
    idx = pd.date_range(start, periods=len(closes), freq="5min", tz="UTC")
    close = pd.Series(closes, index=idx, dtype=float)
    return pd.DataFrame({"open": close.shift(1).fillna(close.iloc[0]), "high": close, "low": close, "close": close, "spread": 34.0})


def test_signal_fires_on_big_move_and_not_before_history():
    rng = np.random.default_rng(1)
    closes = 2000 + np.cumsum(rng.normal(0, 1, 200))
    closes[150] = closes[149] + 15                      # a huge up move
    sig = signal(make(closes))
    assert sig.iloc[150] == 1
    assert (sig.iloc[:60] == 0).all()                    # volatility unknown, no signal


def test_signal_ignores_future():
    rng = np.random.default_rng(2)
    closes = 2000 + np.cumsum(rng.normal(0, 1, 200))
    full = signal(make(closes))
    cut = signal(make(closes[:120]))
    assert (full.iloc[:120] == cut).all()


def test_forward_change_is_entry_open_to_exit_open():
    bars = make([100, 101, 103, 106, 110, 115, 121])
    # open of bar i is close of bar i-1. Signal bar 0, hold 2: entry open[1]=100, exit open[3]=103
    assert forward_change(bars, 2).iloc[0] == 3.0
    assert forward_change(bars, 2).iloc[-1] != forward_change(bars, 2).iloc[-1]    # NaN past the end


def test_forward_change_blank_across_closure():
    bars = make([100, 101, 103, 106, 110, 115, 121])
    gap = bars.copy()
    gap.index = gap.index[:3].append(gap.index[3:] + pd.Timedelta(minutes=60))
    assert np.isnan(forward_change(gap, 2).iloc[0])


def test_pick_trades_one_at_a_time():
    idx = pd.date_range("2026-02-02 08:00", periods=10, freq="5min", tz="UTC")
    direction = pd.Series(1, index=idx)
    ok = pd.Series(True, index=idx)
    taken = pick_trades(direction, ok, hold=3)           # next signal from bar T + 3
    assert list(taken.index) == [idx[0], idx[3], idx[6], idx[9]]


def test_eligible_blocks_no_trade_and_closure():
    bars = make(np.linspace(2000, 2010, 40))
    abnormal = pd.Series(False, index=bars.index)
    assert eligible(bars, abnormal, 3).iloc[:30].all()
    assert not eligible(bars, abnormal, 3).iloc[-1]       # exit beyond the data
    flagged = abnormal.copy()
    flagged.iloc[11] = True                               # entry bar of signal 10
    assert not eligible(bars, flagged, 3).iloc[10]
