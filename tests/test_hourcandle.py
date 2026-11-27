import numpy as np
import pandas as pd

from zxcv.research.hourcandle import candle_table, hour_trades


def make_bars(jump_at="2026-03-04 10:00", after=0.0):
    """Two days of quiet M1 bars (small steps), then one big up candle at :00 and a drift of `after` per minute after it."""
    idx = pd.date_range("2026-03-03 00:00", "2026-03-05 00:00", freq="1min", tz="UTC", inclusive="left")
    rng = np.random.default_rng(1)
    close = 2000 + np.cumsum(rng.normal(0, 0.05, len(idx)))
    jump = pd.Timestamp(jump_at, tz="UTC")
    pos = idx.get_loc(jump)
    close[pos:] += np.concatenate([np.linspace(0, 5, 5), np.full(len(idx) - pos - 5, 5.0)])   # +5 over the first candle
    close[pos + 5:] += after * np.arange(1, len(idx) - pos - 4)
    open_ = np.concatenate([[close[0]], close[:-1]])
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close), "low": np.minimum(open_, close), "close": close,
                         "tick_volume": 1, "spread": 34.0}, index=idx)


def test_big_first_candle_is_traded_in_its_direction():
    m1 = make_bars(after=0.1)
    t = hour_trades(m1, 2.0, 10)
    row = t.loc[pd.Timestamp("2026-03-04 10:00", tz="UTC")]
    entry, exit_ = pd.Timestamp("2026-03-04 10:05", tz="UTC"), pd.Timestamp("2026-03-04 10:15", tz="UTC")
    assert row["side"] == 1
    assert np.isclose(row["gross"], m1.loc[exit_, "open"] - m1.loc[entry, "open"])
    assert row["gross"] > 0.5


def test_down_candle_sells_and_gross_is_signed_by_side():
    m1 = make_bars(after=0.0)
    m1[["open", "high", "low", "close"]] = 4000 - (m1[["open", "high", "low", "close"]] - 2000)   # mirror: now a down move
    t = hour_trades(m1, 2.0, 5)
    row = t.loc[pd.Timestamp("2026-03-04 10:00", tz="UTC")]
    assert row["side"] == -1
    entry, exit_ = pd.Timestamp("2026-03-04 10:05", tz="UTC"), pd.Timestamp("2026-03-04 10:10", tz="UTC")
    assert np.isclose(row["gross"], -(m1.loc[exit_, "open"] - m1.loc[entry, "open"]))


def test_missing_bar_in_span_drops_trade():
    m1 = make_bars()
    m1 = m1.drop(pd.Timestamp("2026-03-04 10:12", tz="UTC"))
    t = hour_trades(m1, 2.0, 15)
    assert pd.Timestamp("2026-03-04 10:00", tz="UTC") not in t.index


def test_wide_spread_at_entry_drops_trade():
    m1 = make_bars()
    m1.loc[pd.Timestamp("2026-03-04 10:05", tz="UTC"), "spread"] = 500.0
    assert pd.Timestamp("2026-03-04 10:00", tz="UTC") not in hour_trades(m1, 2.0, 5).index


def test_z_uses_only_earlier_candles():
    m1 = make_bars()
    t = pd.Timestamp("2026-03-04 10:00", tz="UTC")
    z_full = candle_table(m1).loc[t, "z"]
    z_cut = candle_table(m1[m1.index < t + pd.Timedelta(minutes=5)]).loc[t, "z"]
    assert np.isclose(z_full, z_cut)


def arrays(n=80, price=100.0, spread=0.3):
    o = np.full(n, price)
    return o, o.copy(), o.copy(), np.full(n, spread)


def test_rr_buy_target_is_twice_stop_and_stop_loses_r():
    from zxcv.research.hourcandle import simulate_rr
    from zxcv.research.volstructures import SLIP_IN
    o, h, l, sp = arrays()
    h[5] = 100 + 0.3 + SLIP_IN + 4.0 + 0.01
    assert simulate_rr("conservative", 1, 2, 2.0, o, h, l, sp) == (4.0, "tp")
    l[3] = 100 + 0.3 + SLIP_IN - 2.0 - 0.01
    assert simulate_rr("conservative", 1, 2, 2.0, o, h, l, sp) == (-2.0, "sl")


def test_rr_same_bar_rule_and_time_exit():
    from zxcv.research.hourcandle import simulate_rr
    o, h, l, sp = arrays()
    h[4], l[4] = 110.0, 90.0
    assert simulate_rr("conservative", 1, 2, 2.0, o, h, l, sp)[1] == "sl"
    assert simulate_rr("optimistic", 1, 2, 2.0, o, h, l, sp)[1] == "tp"
    o, h, l, sp = arrays()
    pnl, how = simulate_rr("conservative", -1, 2, 2.0, o, h, l, sp)
    assert how == "time" and pnl < 0                     # flat price, a sell pays spread and both slippages


def test_rr_trades_skips_r_under_cost_and_keeps_big_candle():
    from zxcv.research.hourcandle import rr_trades
    m1 = make_bars(after=0.0)
    assert len(rr_trades(m1, 2.0, 0.01, 0.47, "conservative")) == 1       # body 5, R 2.5
    assert len(rr_trades(m1, 2.0, 0.01, 3.0, "conservative")) == 0        # R 2.5 under a cost of 3
