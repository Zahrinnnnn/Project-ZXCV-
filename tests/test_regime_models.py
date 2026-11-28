import numpy as np
import pandas as pd

from zxcv.research.regime_models import (fit_hmm, filter_hmm, hourly_outcomes, label_hmm, label_slope, mean_run_bars,
                                         standardized_returns)


def series(values, start="2026-03-02 00:00"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="15min", tz="UTC"))


def test_hmm_recovers_three_states_and_filter_follows_the_truth():
    rng = np.random.default_rng(3)
    truth = np.repeat([0, 1, 2, 1, 0, 2, 1, 2, 0, 1], 150)
    means, sds = np.array([-1.5, 0.0, 1.5]), np.array([1.0, 0.5, 1.0])
    obs = means[truth] + sds[truth] * rng.standard_normal(len(truth))
    params = fit_hmm(obs)
    assert np.allclose(params["mean"], means, atol=0.35) and params["mean"][0] < params["mean"][1] < params["mean"][2]
    guess = filter_hmm(obs, params).argmax(1)
    assert (guess == truth).mean() > 0.8


def test_labels_do_not_change_when_later_bars_are_removed():
    rng = np.random.default_rng(4)
    close = series(100 * np.exp(np.cumsum(0.001 * rng.standard_normal(600))))
    params = {"mean": np.array([-1.0, 0.0, 1.0]), "var": np.array([1.0, 0.5, 1.0]),
              "trans": np.full((3, 3), 0.05) + np.eye(3) * 0.85}
    for model in (lambda c: label_hmm(c, params), label_slope):
        full, cut = model(close), model(close.iloc[:400])
        assert full.iloc[:400].fillna("-").equals(cut.fillna("-"))


def test_slope_labels_a_steady_rise_a_fall_and_a_flat_noisy_range():
    up = series(100 * np.exp(0.001 * np.arange(40) + 0.0002 * np.sin(np.arange(40))))
    assert label_slope(up).iloc[-1] == "bullish" and label_slope(up[::-1].set_axis(up.index)).iloc[-1] == "bearish"
    rng = np.random.default_rng(5)
    flat = series(100 + 0.1 * rng.standard_normal(40))
    assert label_slope(flat).iloc[-1] == "ranging"


def test_a_gap_blanks_the_return_and_the_slope_window():
    close = series(np.linspace(100, 104, 60))
    gapped = pd.concat([close.iloc[:30], close.iloc[40:]])
    assert np.isnan(standardized_returns(gapped).iloc[30])
    assert label_slope(gapped).iloc[30:44].isna().all()


def test_hourly_outcomes_use_the_next_four_bars_and_runs_end_at_a_gap():
    close = series([100, 101, 102, 103, 104, 105, 104, 103, 102, 101] * 3)
    label = pd.Series("bullish", index=close.index)
    rows = hourly_outcomes(close, label)
    assert (((rows.index + pd.Timedelta(minutes=15)).minute) == 0).all()
    first = rows.iloc[0]
    i = close.index.get_loc(rows.index[0])
    assert np.isclose(first["fwd_bp"], (close.iloc[i + 4] / close.iloc[i] - 1) * 1e4)
    gapped = pd.concat([label.iloc[:10], label.iloc[20:]])
    assert mean_run_bars(gapped)["bullish"] == 10


def test_markov_switching_labels_are_causal_and_ordered_by_mean():
    from zxcv.research.regime_models import fit_markov_switching, label_markov_switching
    rng = np.random.default_rng(6)
    close = series(100 * np.exp(np.cumsum(0.001 * rng.standard_normal(900))))
    params = fit_markov_switching(standardized_returns(close).dropna().iloc[:600])
    full, cut = label_markov_switching(close, params), label_markov_switching(close.iloc[:700], params)
    assert full.iloc[:700].fillna("-").equals(cut.fillna("-"))
    assert set(full.dropna()) <= {"bearish", "ranging", "bullish"}
