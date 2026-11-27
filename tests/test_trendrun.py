import numpy as np
import pandas as pd

from zxcv.research.trendrun import MAX_HOLD, run_a, run_b, simulate_trail, triggers_a
from zxcv.research.volstructures import SLIP_OUT


def arrays(n=200, price=100.0, spread=0.3):
    o = np.full(n, price)
    return o, o.copy(), o.copy(), np.full(n, spread)


def test_buy_stop_trails_up_and_pays_a_gain():
    o, h, l, sp = arrays()
    for x in (o, h, l):
        x[3:] = 110.0                                    # price jumps to 110, stop trails to 108
    l[6] = 107.9                                         # a later bar touches the trailed stop
    k, pnl, how = simulate_trail(1, 0, 100.0, 2.0, o, h, l, sp)
    assert (k, how) == (6, "stop") and np.isclose(pnl, 8.0)


def test_stop_does_not_rise_inside_the_same_bar_and_gaps_fill_at_the_open():
    o, h, l, sp = arrays()
    h[2], l[2] = 110.0, 99.0                             # spike up and back to 99 in one bar: the stop was still 98
    k, pnl, how = simulate_trail(1, 0, 100.0, 2.0, o, h, l, sp)
    assert (k, how) == (3, "stop")                       # stop moved to 108 after bar 2, bar 3 opens at 100 and fills there
    assert np.isclose(pnl, 0.0)


def test_sell_stop_and_time_exit():
    o, h, l, sp = arrays()
    h[5] = 100 + 2.0 - 0.3 + 0.01                        # ask reaches the initial stop of a short
    k, pnl, how = simulate_trail(-1, 0, 100.0, 2.0, o, h, l, sp)
    assert how == "stop" and np.isclose(pnl, -2.0) and k == 5
    o, h, l, sp = arrays()
    k, pnl, how = simulate_trail(-1, 0, 99.95, 5.0, o, h, l, sp)
    assert how == "time" and k == MAX_HOLD and np.isclose(pnl, 99.95 - (100 + 0.3 + SLIP_OUT))


def make_bars(days=3, move_at="2026-03-04 10:00"):
    idx = pd.date_range("2026-03-03 00:00", periods=days * 1440, freq="1min", tz="UTC")
    rng = np.random.default_rng(2)
    close = 2000 + np.cumsum(rng.normal(0, 0.05, len(idx)))
    pos = idx.get_loc(pd.Timestamp(move_at, tz="UTC"))
    close[pos:pos + 15] += np.linspace(0, 6, 15)         # +6 in 15 minutes, then it keeps going
    close[pos + 15:] += 6 + 0.1 * np.arange(1, len(idx) - pos - 14)
    open_ = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + 0.02, "low": np.minimum(open_, close) - 0.02,
                         "close": close, "tick_volume": 1, "spread": 34.0}, index=idx)


def test_trigger_a_finds_the_move_and_rides_it():
    m1 = make_bars()
    trig = triggers_a(m1)
    big = trig[trig["r"] >= 0.47]                         # noise triggers are small and skipped by the cost rule
    assert len(big) >= 1 and (big["side"] == 1).all()
    trades = run_a(m1, 0.01, 0.47, trig)
    assert len(trades) >= 1 and trades["net"].iloc[0] > 0


def test_straddle_fills_one_side_and_missing_forecast_means_no_trade():
    m1 = make_bars()
    starts = pd.to_datetime(["2026-03-03"], utc=True)
    trades, both = run_b(m1, 0.01, 0.47, pd.Series(1.5, index=m1.index), starts=starts)
    assert len(trades) >= 1
    assert run_b(m1, 0.01, 0.47, pd.Series(np.nan, index=m1.index), starts=starts)[0].empty
