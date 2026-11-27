import numpy as np
import pandas as pd

from zxcv.research.leakage import assert_no_lookahead
from zxcv.research.momentum import move_z, signal


def bars(close):
    index = pd.date_range("2026-03-03 08:00", periods=len(close), freq="1min", tz="UTC")
    c = np.asarray(close, dtype=float)
    return pd.DataFrame({"open": c, "high": c + 0.1, "low": c - 0.1, "close": c, "tick_volume": 10,
                         "spread": 34, "real_volume": 0}, index=index)


def noisy(n=300, jump_at=None, jump=0.0, seed=0):
    close = 2000 + np.random.default_rng(seed).normal(0, 0.3, n).cumsum()
    if jump_at is not None:
        close[jump_at:] += jump
    return bars(close)


def test_a_big_rise_signals_a_buy_and_a_big_fall_a_sell_and_quiet_bars_nothing():
    up, down, quiet = noisy(jump_at=200, jump=15), noisy(jump_at=200, jump=-15), noisy()
    assert signal(up).iloc[200] == 1 and signal(down).iloc[200] == -1
    assert 0 < (signal(quiet) != 0).mean() < 0.10          # a plain random walk crosses 2 sd only now and then


def test_no_signal_before_a_volatility_history_exists_or_across_a_closure():
    b = noisy(jump_at=30, jump=15)
    assert signal(b).iloc[30] == 0                          # fewer than 60 bars of history
    gap = noisy(jump_at=200, jump=15).drop(noisy().index[198:200])
    assert (signal(gap).loc[gap.index[198]:gap.index[203]] == 0).all()   # window spans the missing minutes


def test_flat_prices_give_no_division_error_and_no_signal():
    b = bars([2000.0] * 200)
    assert move_z(b).isna().all() and (signal(b) == 0).all()


def test_signal_uses_no_future_data():
    b = noisy(jump_at=200, jump=15)
    assert_no_lookahead(lambda x: signal(x).to_frame("s"), b, cuts=[150, 201, 260])
