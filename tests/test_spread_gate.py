import numpy as np
import pandas as pd
import pytest

from zxcv.research.leakage import assert_no_lookahead
from zxcv.research.spread_gate import round_trip_cost, spread_gate, spread_state

POINT = 0.01


def bars(minutes=3000, spread=20, move=0.3, seed=0):
    rng = np.random.default_rng(seed)
    close = 2000 + rng.normal(0, move, minutes).cumsum()
    index = pd.date_range("2025-03-03 08:00", periods=minutes, freq="1min", tz="UTC")
    return pd.DataFrame({"open": close, "high": close + 0.2, "low": close - 0.2, "close": close,
                         "tick_volume": 10, "spread": spread, "real_volume": 0}, index=index)


def test_round_trip_cost_is_one_spread_plus_slippage_on_both_sides():
    assert round_trip_cost(20, POINT, slippage_points=5, commission=0.1, exit_slippage_points=8) == pytest.approx(0.20 + 0.13 + 0.1)


def test_wide_spread_blocks_trading_and_first_bars_are_unknown():
    spread = pd.Series([34.0] * 600 + [36.0, 37.0, 46.0, 47.0, 0.0])
    state = spread_state(spread)
    assert state.iloc[0] == "unknown" and state.iloc[300] == "normal"
    assert list(state.iloc[600:]) == ["normal", "wide", "wide", "abnormal", "unknown"]   # 34 to 36 is normal


def test_bigger_expected_move_opens_the_gate_and_a_wider_spread_closes_it():
    quiet, busy = bars(move=0.02), bars(move=1.0)
    assert not spread_gate(quiet, POINT, 5)["allow"].any()
    assert spread_gate(busy, POINT, 5)["allow"].iloc[-1]
    assert not spread_gate(busy, POINT, 5, flat_spread_points=400)["allow"].any()


def test_missing_or_zero_spread_bars_are_never_allowed():
    b = bars(move=1.0)
    b.iloc[2000, b.columns.get_loc("spread")] = 0
    gate = spread_gate(b, POINT, 5)
    assert not gate["allow"].iloc[2000] and gate["allow"].iloc[1999]


def test_gate_uses_no_future_data():
    b = bars(move=1.0)
    b.iloc[1800:1810, b.columns.get_loc("spread")] = 60    # a spread spike in the middle
    assert_no_lookahead(lambda x: spread_gate(x, POINT, 5), b, cuts=[1500, 1805, 2500])


def test_adaptive_slippage_is_base_when_calm_rises_in_a_fast_market_and_is_capped():
    from zxcv.research.spread_gate import SLIPPAGE_CAP_MULTIPLE, SLIPPAGE_POINTS, adaptive_slippage
    rv = pd.Series([0.001] * 600 + [0.0025, 0.1, np.nan])
    out = adaptive_slippage(rv)
    assert out.iloc[300] == SLIPPAGE_POINTS                       # calm: base
    assert out.iloc[0] == SLIPPAGE_POINTS * SLIPPAGE_CAP_MULTIPLE  # no history yet: worst case
    assert out.iloc[600] == pytest.approx(SLIPPAGE_POINTS * 2.5)  # 2.5 times the usual volatility
    assert out.iloc[601] == SLIPPAGE_POINTS * SLIPPAGE_CAP_MULTIPLE
    assert out.iloc[602] == SLIPPAGE_POINTS * SLIPPAGE_CAP_MULTIPLE


def test_adaptive_gate_costs_at_least_the_fixed_gate_and_uses_no_future_data():
    b = bars(move=1.0)
    b.iloc[1800:1810, b.columns.get_loc("spread")] = 60
    fixed, adaptive = spread_gate(b, POINT, 5), spread_gate(b, POINT, 5, adaptive=True)
    assert (adaptive["cost"].dropna() >= fixed["cost"].dropna() - 1e-12).all()
    assert_no_lookahead(lambda x: spread_gate(x, POINT, 5, adaptive=True), b, cuts=[1500, 1805, 2500])
