import numpy as np
import pandas as pd
import pytest

from zxcv.research.leakage import assert_no_lookahead
from zxcv.research.regimes import (MIN_VALID, STEP, WINDOW, average_run_minutes, classify,
                                   forward_outcomes, trailing_quantiles)
from zxcv.research.sessions import label_sessions


def label(*stamps):
    return label_sessions(pd.DatetimeIndex([pd.Timestamp(s, tz="UTC") for s in stamps]))


# --- sessions ---------------------------------------------------------------

def test_new_york_open_moves_one_hour_in_utc_with_summer_time():
    winter = label("2025-01-15 12:59", "2025-01-15 13:00")   # New York 07:59 and 08:00 (UTC-5)
    summer = label("2025-07-16 11:59", "2025-07-16 12:00")   # New York 07:59 and 08:00 (UTC-4)
    assert list(winter["session"]) == ["london", "london_ny_overlap"]
    assert list(summer["session"]) == ["london", "london_ny_overlap"]


def test_london_open_moves_with_london_summer_time():
    winter = label("2025-01-15 07:59", "2025-01-15 08:00")   # London 08:00 is 08:00 UTC
    summer = label("2025-07-16 06:59", "2025-07-16 07:00")   # London 08:00 is 07:00 UTC
    assert list(winter["session"]) == ["off_hours", "london"]
    assert list(summer["session"]) == ["off_hours", "london"]


def test_tokyo_does_not_move():
    both = label("2025-01-15 00:00", "2025-07-16 00:00")      # 09:00 in Tokyo, which has no summer time
    assert list(both["session"]) == ["tokyo", "tokyo"]


def test_weekend_and_evening_are_off_hours():
    assert list(label("2025-01-18 15:00", "2025-01-15 22:30")["session"]) == ["off_hours", "off_hours"]


def test_rollover_window_in_new_york_time():
    out = label("2025-01-15 21:44", "2025-01-15 21:45", "2025-01-15 23:14", "2025-01-15 23:15")  # winter
    assert list(out["no_trade"]) == [False, True, True, False]


def test_friday_close_and_sunday_open_windows():
    out = label("2025-01-17 20:59", "2025-01-17 21:00",   # Friday 15:59 and 16:00 New York
                "2025-01-19 23:00", "2025-01-19 23:59",   # Sunday 18:00 and 18:59
                "2025-01-20 00:00")                       # Sunday 19:00
    assert list(out["no_trade"]) == [False, True, True, True, False]


# --- regimes ----------------------------------------------------------------

def frame(n=20_000, seed=1):
    rng = np.random.default_rng(seed)
    return pd.DataFrame({"atr_pct_14": rng.uniform(1, 2, n), "efficiency_60": rng.uniform(0, 1, n),
                         "rv_60": rng.uniform(1, 2, n)},
                        index=pd.date_range("2025-01-06", periods=n, freq="1min", tz="UTC"))


def test_thresholds_come_only_from_bars_before_the_block():
    values = np.arange(30_000, dtype=float)
    out = trailing_quantiles(values, (0.5,))
    assert np.isnan(out[:MIN_VALID]).all()
    assert out[MIN_VALID, 0] == pytest.approx(np.median(values[:MIN_VALID]))
    assert out[MIN_VALID + STEP - 1, 0] == out[MIN_VALID, 0]            # same block, same threshold
    assert out[MIN_VALID + STEP, 0] == pytest.approx(np.median(values[:MIN_VALID + STEP]))
    late = 25_000 // STEP * STEP
    assert out[late, 0] == pytest.approx(np.median(values[max(0, late - WINDOW):late]))


def test_labels_are_unknown_until_there_is_history():
    out = classify(frame())
    assert (out["regime"].iloc[:MIN_VALID] == "unknown").all()
    assert (out["regime"].iloc[MIN_VALID:] != "unknown").all()


def test_a_spike_is_abnormal_and_high_and_low_follow_the_quantiles():
    data = frame()
    data.iloc[15_000, data.columns.get_loc("atr_pct_14")] = 50.0
    data.iloc[15_001, data.columns.get_loc("atr_pct_14")] = 1.001   # near the bottom of the 1 to 2 range
    data.iloc[15_002, data.columns.get_loc("atr_pct_14")] = 1.95    # near the top
    out = classify(data)
    assert out["vol_state"].iloc[15_000] == "abnormal"
    assert out["vol_state"].iloc[15_001] == "low"
    assert out["vol_state"].iloc[15_002] == "high"


def test_blank_feature_gives_unknown():
    data = frame()
    data.iloc[16_000, data.columns.get_loc("efficiency_60")] = np.nan
    assert classify(data)["regime"].iloc[16_000] == "unknown"


def test_regime_labels_do_not_use_future_data():
    assert_no_lookahead(classify, frame(), cuts=[7_300, 12_345, 19_000])


def test_forward_outcomes_are_the_next_60_bars_and_never_a_feature():
    data = frame()
    out = forward_outcomes(data)
    assert out["next_rv_60"].iloc[100] == data["rv_60"].iloc[160]
    assert out["next_efficiency_60"].iloc[100] == data["efficiency_60"].iloc[160]
    assert out["next_rv_60"].iloc[-60:].isna().all()


def test_run_length():
    runs = average_run_minutes(pd.Series(["a", "a", "b", "a", "a", "a"]))
    assert runs["a"] == 2.5 and runs["b"] == 1
