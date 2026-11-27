import numpy as np
import pandas as pd

from zxcv.research.momentum_daily import COST_DOLLARS, direction, net_returns, placebo_p, size, stats


def series(values):
    return pd.Series(values, index=pd.bdate_range("2020-01-01", periods=len(values)), dtype=float)


def test_direction_uses_only_the_past():
    close = series(np.r_[np.linspace(100, 120, 60), np.linspace(120, 80, 60)])
    full = direction(close, 20)
    cut = direction(close.iloc[:80], 20)
    assert (full.iloc[:80] == cut).all()
    assert full.iloc[30] == 1 and full.iloc[-1] == -1 and full.iloc[5] == 0


def test_size_is_capped_and_blank_early():
    close = series(100 + np.cumsum(np.random.default_rng(1).normal(0, 0.05, 200)))
    s = size(close)
    assert (s.iloc[:30] == 0).all()
    assert s.max() <= 3.0


def test_return_uses_yesterdays_position_and_costs_one_change():
    close = series([100, 101, 102, 103, 104])
    pos = series([1, 1, 1, 1, 1])
    r = net_returns(close, pos)
    assert r.iloc[0] == 0                                         # nothing is held before day 0 closes
    assert abs(r.iloc[2] - (102 / 101 - 1)) < 1e-12              # no trade cost any more
    assert r.iloc[1] < 101 / 100 - 1                              # the entry on day 0 paid its cost on day 1
    assert abs((101 / 100 - 1 - r.iloc[1]) - COST_DOLLARS / 100) < 1e-12


def test_flip_costs_two_units():
    close = series([100.0] * 6)
    pos = series([1, 1, -1, -1, -1, -1])
    r = net_returns(close, pos)
    assert abs(r.iloc[3] + 2 * COST_DOLLARS / 100) < 1e-12      # flip made at close of day 2, paid on day 3


def test_stats_and_placebo_run():
    rng = np.random.default_rng(2)
    close = series(100 * np.exp(np.cumsum(rng.normal(0, 0.01, 1000))))
    d, s = direction(close, 20), size(close)
    r = net_returns(close, d * s)
    st = stats(r, d * s)
    assert st["months"] > 30 and 0 <= st["max_drawdown"] < 1
    p = placebo_p(close, d, s, slice(None), st["sharpe"], draws=50)
    assert 0 < p <= 1
