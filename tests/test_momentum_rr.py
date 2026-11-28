import pandas as pd

from zxcv.research.momentum_rr import simulate


def make(rows, step=15):
    """rows: (open, high, low, close). Flat run-up first so the signal fires on bar 2."""
    idx = pd.date_range("2026-03-02 10:00", periods=len(rows), freq=f"{step}min", tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx).assign(no_trade=False, session="london")


# bars 0-2 climb by 2 with range 2 (ATR 2). Signal z = 4 / (2 * sqrt(2)) = 1.41 on bar 2. Entry at bar 3 open 6.
RUN = [(0, 1, -1, 0), (2, 3, 1, 2), (4, 5, 3, 4), (6, 6.5, 5.5, 6)]
KW = dict(lookback=2, atr_window=2, z_min=1.0, hold=3)


def test_target_hit_pays_rr_times_stop():
    t = simulate(make(RUN + [(6, 11, 6, 10)]), rr=2, **KW)   # stop gap = ATR 2, target = entry + 4 = 10
    assert list(t["reason"]) == ["target"] and t["gross"].iloc[0] == 4.0


def test_stop_hit_loses_one_atr():
    t = simulate(make(RUN + [(6, 6.5, 3, 4)]), rr=2, **KW)
    assert list(t["reason"]) == ["stop"] and t["gross"].iloc[0] == -2.0


def test_stop_wins_when_both_inside_one_bar():
    t = simulate(make(RUN + [(6, 12, 3, 8)]), rr=2, **KW)
    assert list(t["reason"]) == ["stop"]


def test_time_cap_exits_at_close():
    flat = [(6, 7, 5, 6.5)] * 3
    t = simulate(make(RUN + flat), rr=2, **KW)
    assert list(t["reason"]) == ["time"] and t["gross"].iloc[0] == 0.5
