import numpy as np
import pandas as pd

from zxcv.research.intraday_momentum import net_units, sides, trade_table

KW = dict(hold=4, first=2, vol_min_bars=2)


def make(closes, skip_after=None):
    idx = pd.date_range("2026-03-02 00:00", periods=len(closes), freq="60min", tz="UTC")
    if skip_after is not None:
        idx = idx[:skip_after].append(idx[skip_after:] + pd.Timedelta(hours=3))   # a 3 hour gap
    opens = [closes[0]] + list(closes[:-1])
    return pd.DataFrame({"open": opens, "close": closes, "no_trade": False}, index=idx)


def test_trades_hold_four_bars_one_at_a_time():
    bars = make([100.0 + k + (k % 2) for k in range(20)])
    t = trade_table(bars, **KW)
    assert list(t["held"])[:3] == [4, 4, 4]
    assert list(t["signal"])[:3] == [2, 6, 10]      # next signal is read at the exit bar's close


def test_hold_stops_at_a_gap():
    bars = make([100.0 + (k % 3) for k in range(20)], skip_after=5)   # bar 5 starts after a gap, cutting the first trade short
    t = trade_table(bars, **KW)
    assert t["held"].iloc[0] == 2


def test_side_follows_the_lookback_and_cost_is_charged():
    bars = make([100.0 + k + (k % 2) for k in range(12)])
    t = trade_table(bars, **KW).iloc[:1]
    assert list(sides(bars, t, 2)) == [1.0]
    free = net_units(t, np.array([1.0]), cost_bp=0.0).iloc[0]
    paid = net_units(t, np.array([1.0]), cost_bp=10.0).iloc[0]
    assert paid < free and np.isclose(free - paid, 10.0 * 1e-4 / t["vol"].iloc[0])
