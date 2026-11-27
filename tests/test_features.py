import numpy as np
import pandas as pd
import pytest

from zxcv.research.features import bar_features
from zxcv.research.leakage import LeakageError, assert_no_lookahead, find_lookahead

POINT = 0.01


def make_bars(minutes=400, seed=0, drop=None):
    rng = np.random.default_rng(seed)
    index = pd.date_range("2025-03-03 08:00", periods=minutes, freq="1min", tz="UTC")
    close = 2000 + rng.normal(0, 0.4, minutes).cumsum()
    bars = pd.DataFrame({
        "open": np.r_[close[0], close[:-1]], "high": close + rng.uniform(0.1, 0.6, minutes),
        "low": close - rng.uniform(0.1, 0.6, minutes), "close": close,
        "tick_volume": rng.integers(20, 200, minutes), "spread": 20, "real_volume": 0,
    }, index=index)
    return bars.drop(bars.index[drop]) if drop is not None else bars


def features(bars):
    return bar_features(bars, POINT)


def test_features_do_not_use_future_data():
    assert_no_lookahead(features, make_bars(), cuts=[70, 150, 233, 399])


def test_the_test_catches_a_feature_that_peeks_ahead():
    def leaky(bars):
        out = features(bars)
        out["peek"] = np.log(bars["close"]).shift(-1) - np.log(bars["close"])  # uses the next bar
        return out

    assert find_lookahead(leaky, make_bars(), cuts=[200]) == [(200, "peek")]
    with pytest.raises(LeakageError, match="peek"):
        assert_no_lookahead(leaky, make_bars(), cuts=[200])


def test_return_matches_a_hand_calculation():
    bars = make_bars()
    got = features(bars)["ret_5"].iloc[100]
    assert got == pytest.approx(np.log(bars["close"].iloc[100] / bars["close"].iloc[95]))


def test_window_over_a_closure_is_blank_not_guessed():
    bars = make_bars(drop=list(range(200, 210)))  # ten minutes missing
    out = features(bars)
    after = bars.index.get_loc(pd.Timestamp("2025-03-03 11:30", tz="UTC"))  # first bar after the gap
    assert np.isnan(out["ret_5"].iloc[after])          # spans the gap
    assert not np.isnan(out["ret_5"].iloc[after + 5])  # clear of it again
    assert np.isnan(out["rv_15"].iloc[after + 10])     # window still holds the gap
    assert not np.isnan(out["rv_15"].iloc[after + 20])


def test_warm_up_rows_are_blank():
    out = features(make_bars())
    assert out["ret_60"].iloc[:60].isna().all() and out["atr_14"].iloc[:13].isna().all()
    assert out["rv_60"].iloc[:60].isna().all()


def test_atr_of_a_flat_market_with_fixed_range():
    index = pd.date_range("2025-03-03 08:00", periods=30, freq="1min", tz="UTC")
    bars = pd.DataFrame({"open": 2000.0, "high": 2001.0, "low": 1999.0, "close": 2000.0,
                         "tick_volume": 50, "spread": 20, "real_volume": 0}, index=index)
    out = features(bars)
    assert out["atr_14"].iloc[-1] == pytest.approx(2.0)
    assert out["spread_to_atr"].iloc[-1] == pytest.approx(0.2 / 2.0)  # 20 points = $0.20
    assert out["atr_pct_14"].iloc[-1] == pytest.approx(2.0 / 2000.0)


def test_efficiency_is_one_on_a_straight_line_and_low_on_noise():
    index = pd.date_range("2025-03-03 08:00", periods=200, freq="1min", tz="UTC")
    line = np.arange(200) * 0.1 + 2000
    straight = pd.DataFrame({"open": line, "high": line + 0.05, "low": line - 0.05, "close": line,
                             "tick_volume": 50, "spread": 20, "real_volume": 0}, index=index)
    assert features(straight)["efficiency_60"].iloc[-1] == pytest.approx(1.0)
    zigzag = straight.assign(close=2000 + (np.arange(200) % 2) * 1.0)
    assert features(zigzag)["efficiency_60"].iloc[-1] < 0.05


def test_no_infinite_values():
    bars = make_bars()
    bars.iloc[50:80, bars.columns.get_loc("tick_volume")] = 0  # zero average activity
    out = features(bars)
    assert not np.isinf(out.to_numpy()).any()
