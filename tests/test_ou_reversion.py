import numpy as np
import pandas as pd

from zxcv.research.ou_reversion import ou_fit, simulate


def test_fit_recovers_the_pull_back_and_flags_a_stretch():
    rng = np.random.default_rng(1)
    x = np.zeros(4000)
    for t in range(1, 4000):
        x[t] = x[t - 1] - 0.1 * x[t - 1] + 0.01 * rng.standard_normal()   # pull of 0.1 per bar, half-life about 6.6
    close = pd.Series(np.exp(x), index=pd.date_range("2026-03-02", periods=4000, freq="15min", tz="UTC"))
    fit = ou_fit(close, window=500)
    assert 4 < fit["half_life"].iloc[-1] < 10
    stretched = close.copy()
    stretched.iloc[-1] = np.exp(0.06)                                      # about 4 sd above the centre
    assert ou_fit(stretched, window=500)["z"].iloc[-1] > 2


def test_random_walk_has_a_much_longer_half_life_than_the_ou_path():
    rng = np.random.default_rng(2)
    walk = pd.Series(np.exp(np.cumsum(0.01 * rng.standard_normal(4000))),
                     index=pd.date_range("2026-03-02", periods=4000, freq="15min", tz="UTC"))
    fit = ou_fit(walk, window=500).dropna()
    assert fit["half_life"].median() > 20 or len(fit) < 3000      # a walk is rarely a fast mean reverter


def frames(m5_path):
    """30 flat M15 bars (ATR 2) and M5 bars; a signal on M15 bar 25 starts 06:15 and closes 06:30."""
    i15 = pd.date_range("2026-03-02 00:00", periods=30, freq="15min", tz="UTC")
    m15 = pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0, "no_trade": False, "session": "london"}, index=i15)
    i5 = pd.date_range("2026-03-02 06:30", periods=len(m5_path), freq="5min", tz="UTC")
    m5 = pd.DataFrame(m5_path, columns=["open", "high", "low", "close"], index=i5).assign(no_trade=False, session="london")
    fit = pd.DataFrame({"z": np.nan, "half_life": np.nan}, index=i15)
    fit.loc[i15[25], ["z", "half_life"]] = [2.5, 6.0]                         # stretched up, so the trade is a short
    return m15, m5, fit


def test_short_waits_for_a_down_bar_then_enters_and_hits_the_target():
    path = [(100, 101, 100, 100.5),      # bar 0 closes up, no confirm
            (100.5, 101, 99.5, 99.8),    # bar 1 closes down: confirm, enter at bar 2 open
            (99.8, 100, 98, 98.5)]       # bar 2 opens 99.8: stop 101.8, target 3 below = 96.8
    path += [(98.5, 99, 96, 96.5)] + [(96.5, 97, 96, 96.5)] * 10
    m15, m5, fit = frames(path)
    t = simulate(m15, m5, rr=1.5, fit=fit, window=10)
    assert list(t["reason"]) == ["target"] and np.isclose(t["gross"].iloc[0], 3.0)


def test_time_exit_after_twelve_bars_and_no_trade_without_a_confirm():
    path = [(100, 101, 100, 100.5), (100.5, 101, 100, 99.9)] + [(99.9, 100.4, 99.6, 100.0)] * 14
    m15, m5, fit = frames(path)
    t = simulate(m15, m5, rr=None, fit=fit, window=10)
    assert list(t["reason"]) == ["time"] and np.isclose(t["gross"].iloc[0], 99.9 - 100.0)
    up = [(100, 101, 100, 100.5)] * 6                                          # never closes down in 3 bars
    m15, m5, fit = frames(up)
    assert simulate(m15, m5, rr=None, fit=fit, window=10).empty
