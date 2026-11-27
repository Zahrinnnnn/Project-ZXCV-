"""Baseline market regimes from simple, explainable rules. Nothing is fitted.

Two labels per bar, each judged against the bar's own recent past:
  vol_state:   low, normal, high, abnormal, unknown   (price-relative ATR against its trailing quantiles)
  trend_state: ranging, mixed, trending, unknown      (60-bar efficiency against its trailing quantiles)
The thresholds for each block of bars come only from bars before that block, so a label
never depends on the future. Unknown means not enough clean history or a blank feature.
A label describes the recent past. It does not promise what comes next.
"""

import numpy as np
import pandas as pd

VOL_FEATURE = "atr_pct_14"
TREND_FEATURE = "efficiency_60"
VOL_QUANTILES = (0.20, 0.80, 0.99)   # low below the first, high above the second, abnormal above the third
TREND_QUANTILES = (0.25, 0.75)       # ranging below the first, trending above the second
WINDOW = 28_800        # bars of history for the thresholds, about 21 trading days
STEP = 60              # thresholds are refreshed every 60 bars
MIN_VALID = 7_200      # clean bars needed in the history, about 5 trading days


def trailing_quantiles(values: np.ndarray, quantiles: tuple[float, ...], window: int = WINDOW,
                       step: int = STEP, min_valid: int = MIN_VALID) -> np.ndarray:
    """Per row, the quantiles of the `window` values before that row's block. NaN until enough history."""
    out = np.full((len(values), len(quantiles)), np.nan)
    for start in range(min_valid, len(values), step):
        past = values[max(0, start - window):start]
        past = past[~np.isnan(past)]
        if len(past) >= min_valid:
            out[start:start + step] = np.quantile(past, quantiles)
    return out


def classify(features: pd.DataFrame) -> pd.DataFrame:
    vol = features[VOL_FEATURE].to_numpy()
    low, high, abnormal = trailing_quantiles(vol, VOL_QUANTILES).T
    vol_state = np.select(
        [np.isnan(vol) | np.isnan(low), vol > abnormal, vol > high, vol < low],
        ["unknown", "abnormal", "high", "low"], default="normal")

    trend = features[TREND_FEATURE].to_numpy()
    ranging, trending = trailing_quantiles(trend, TREND_QUANTILES).T
    trend_state = np.select(
        [np.isnan(trend) | np.isnan(ranging), trend > trending, trend < ranging],
        ["unknown", "trending", "ranging"], default="mixed")

    regime = np.where((vol_state == "unknown") | (trend_state == "unknown"), "unknown",
                      np.char.add(np.char.add(vol_state, "/"), trend_state))
    return pd.DataFrame({"vol_state": vol_state, "trend_state": trend_state, "regime": regime},
                        index=features.index)


def forward_outcomes(features: pd.DataFrame) -> pd.DataFrame:
    """What happened over the NEXT 60 bars. For checking labels only. Never use as a feature.

    Row T of rv_60 and efficiency_60 describes bars T-59..T, so shifting back 60 rows
    gives bars T+1..T+60. A closure inside that span is already blank in the source row.
    """
    return features[["rv_60", "efficiency_60"]].shift(-60).rename(
        columns={"rv_60": "next_rv_60", "efficiency_60": "next_efficiency_60"})


def average_run_minutes(labels: pd.Series) -> pd.Series:
    """Mean number of bars a label lasts once entered. Short runs mean the label flickers."""
    run_id = (labels != labels.shift()).cumsum()
    return labels.groupby(run_id).agg(["first", "size"]).groupby("first")["size"].mean()
