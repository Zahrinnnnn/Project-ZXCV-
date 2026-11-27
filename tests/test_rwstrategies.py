import numpy as np
import pandas as pd

from zxcv.research.rwstrategies import HOLD_BARS, r2_sides, run_market, simulate_market, variance_ratio
from zxcv.research.volstructures import SLIP_IN, SLIP_OUT


def arrays(n=20, price=100.0, spread=0.3):
    o = np.full(n, price); return o, o.copy(), o.copy(), np.full(n, spread), o.copy()


def test_buy_hits_target():
    o, h, l, sp, c = arrays()
    h[3] = 100 + 0.3 + SLIP_IN + 2.0 + 0.01             # bid reaches entry + d
    pnl, free, how = simulate_market("conservative", 1, 0, 2.0, o, h, l, sp, c)
    assert (pnl, how, free) == (2.0, "tp", 4)


def test_sell_hits_stop_and_conservative_beats_optimistic_on_both_in_one_bar():
    o, h, l, sp, c = arrays()
    h[2] = 100 + 3.0                                     # ask side above stop for a short
    assert simulate_market("conservative", -1, 0, 2.0, o, h, l, sp, c)[:3:2] == (-2.0, "sl")
    l[2] = 100 - 3.0                                     # same bar also reaches the target
    assert simulate_market("conservative", -1, 0, 2.0, o, h, l, sp, c)[0] == -2.0
    assert simulate_market("optimistic", -1, 0, 2.0, o, h, l, sp, c)[0] == 2.0


def test_time_exit_pays_costs():
    o, h, l, sp, c = arrays()
    pnl, free, how = simulate_market("conservative", 1, 0, 50.0, o, h, l, sp, c)
    assert how == "time" and free == HOLD_BARS + 2
    assert abs(pnl - (-(0.3 + SLIP_IN + SLIP_OUT))) < 1e-9


def test_variance_ratio_near_one_for_random_walk_and_blank_across_closure():
    rng = np.random.default_rng(3)
    idx = pd.date_range("2026-02-02", periods=2000, freq="min", tz="UTC")
    bars = pd.DataFrame({"close": 2000 + np.cumsum(rng.normal(0, 1, 2000))}, index=idx)
    vr = variance_ratio(bars)
    assert vr.iloc[:359].isna().all()
    assert 0.7 < vr.dropna().mean() < 1.3
    gap = bars.copy(); gap.index = gap.index[:1000].append(gap.index[1000:] + pd.Timedelta(hours=1))
    assert variance_ratio(gap).iloc[1000:1359].isna().all()


def test_r2_sides_fade_on_reversal_and_follow_on_trend():
    rng = np.random.default_rng(4)
    idx = pd.date_range("2026-02-02", periods=1500, freq="min", tz="UTC")
    noise = pd.DataFrame({"close": 2000 + rng.normal(0, 1, 1500)}, index=idx)            # level noise: moves reverse, VR about 0.2
    step = np.zeros(1500)
    eps = rng.normal(0, 1, 1500)
    for i in range(1, 1500):
        step[i] = 0.8 * step[i - 1] + eps[i]                                              # persistent steps: VR well above 1
    trend = pd.DataFrame({"close": 2000 + np.cumsum(step)}, index=idx)
    for bars, sign in ((noise, -1), (trend, 1)):
        side = r2_sides(bars).iloc[400:]
        move = np.sign(bars["close"].diff(10)).iloc[400:]
        assert (side != 0).mean() > 0.9
        assert (side[side != 0] == sign * move[side != 0]).all()


def test_run_market_one_at_a_time():
    idx = pd.date_range("2026-02-02 08:00", periods=60, freq="min", tz="UTC")
    bars = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "spread": 30.0}, index=idx)
    d = pd.Series(50.0, index=idx); ok = pd.Series(True, index=idx); sides = pd.Series(1, index=idx)
    trades = run_market(bars, 0.01, d, ok, sides, "conservative")
    assert list(trades.index.minute) == [0, 20, 40]       # each trade occupies 12 bars, next decision on the 10-minute clock after that
