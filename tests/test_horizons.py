import numpy as np
import pandas as pd
import pytest

from zxcv.research.horizons import efficiency, passes, persistence, resample_bars, trend_labels


def m1_bars(minutes=240, start="2025-03-03 08:00", seed=0):
    rng = np.random.default_rng(seed)
    close = 2000 + rng.normal(0, 0.3, minutes).cumsum()
    index = pd.date_range(start, periods=minutes, freq="1min", tz="UTC")
    return pd.DataFrame({"open": close, "high": close + 0.2, "low": close - 0.2, "close": close,
                         "tick_volume": 10, "spread": 20, "real_volume": 0}, index=index)


def test_resample_builds_whole_bars_and_drops_incomplete_ones():
    bars = m1_bars(minutes=60)
    out = resample_bars(bars.drop(bars.index[7]), 15)   # one minute missing in the first 15
    assert len(out) == 3
    full = resample_bars(bars, 15)
    assert len(full) == 4
    assert full["open"].iloc[0] == bars["open"].iloc[0] and full["close"].iloc[0] == bars["close"].iloc[14]
    assert full["high"].iloc[1] == bars["high"].iloc[15:30].max() and full["tick_volume"].iloc[0] == 150


def test_efficiency_of_a_straight_line_is_one_and_a_gap_blanks_it():
    index = pd.date_range("2025-03-03 08:00", periods=60, freq="5min", tz="UTC")
    line = pd.DataFrame({"close": np.arange(60) * 1.0 + 2000}, index=index)
    assert efficiency(line, 5).iloc[-1] == pytest.approx(1.0)
    gapped = line.drop(line.index[40])
    assert np.isnan(efficiency(gapped, 5).iloc[41:60]).all() or np.isnan(efficiency(gapped, 5).iloc[41])


def test_persistence_finds_a_planted_pattern_and_no_pattern_in_noise():
    rng = np.random.default_rng(3)
    base = rng.uniform(0, 1, 4000)
    planted = pd.Series(np.repeat(base, 40))   # each level lasts 40 bars, so it carries into the next 20
    result = persistence(planted)
    assert result["rank_corr"] > 0.3 and passes(result)
    noise = persistence(pd.Series(rng.uniform(0, 1, 80000)))
    assert abs(noise["t"]) < 3 and not passes({"rank_corr": 0.0, "t": 5.0})


def test_trend_labels_need_history_and_only_look_back():
    rng = np.random.default_rng(1)
    eff = pd.Series(rng.uniform(0, 1, 6000), index=pd.date_range("2025-01-06", periods=6000, freq="1h", tz="UTC"))
    labels = trend_labels(eff, 60)
    assert (labels.iloc[:100] == "unknown").all() and (labels.iloc[200:] != "unknown").all()
    changed = eff.copy()
    changed.iloc[5000:] = 0.5                                    # change only the future
    assert (trend_labels(changed, 60).iloc[:5000] == labels.iloc[:5000]).all()
