import numpy as np
import pandas as pd

from zxcv.research.leakage import assert_no_lookahead
from zxcv.research.volforecast import features, fit, forward_abs, predict, target


def bars(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    scale = np.where((np.arange(n) // 500) % 2 == 0, 0.2, 1.0)          # calm and busy blocks: volatility clusters
    close = 2000 + (rng.normal(0, 1, n) * scale).cumsum()
    index = pd.date_range("2026-03-03 00:00", periods=n, freq="1min", tz="UTC")
    return pd.DataFrame({"open": close, "high": close + 0.1, "low": close - 0.1, "close": close,
                         "tick_volume": 10, "spread": 34, "real_volume": 0}, index=index)


def test_features_use_no_future_data():
    assert_no_lookahead(lambda b: features(b)[["lv_5", "lv_15", "lv_60", "lv_240"]], bars(), cuts=[1500, 2600, 3300])


def test_target_looks_ahead_and_is_blank_at_the_end_or_across_a_closure():
    b = bars()
    y = target(b, 10)
    assert y.iloc[-10:].isna().all() and y.iloc[-11:-10].notna().all()
    gap = b.drop(b.index[2000:2005])
    assert target(gap, 10).iloc[1990:2000].isna().all()                 # the next 10 bars reach over the missing minutes


def test_model_is_fitted_and_is_no_worse_than_persistence_when_volatility_clusters():
    b = bars(n=14000)
    feat, y = features(b), target(b, 10)
    train = np.arange(len(b)) < 9000
    model = fit(feat[train], y[train])
    pred = predict(model, feat[~train])
    ok = pred.notna().all(axis=1) & y[~train].notna()
    assert ok.sum() > 2000
    err = lambda c: float(((y[~train][ok] - pred[c][ok]) ** 2).mean())
    assert err("model") <= 1.05 * min(err("base15"), err("base60"))


def test_forward_abs_is_the_mean_move_of_the_next_bars():
    b = bars()
    assert np.isclose(forward_abs(b, 5).iloc[10], b["close"].diff().abs().iloc[11:16].mean())
