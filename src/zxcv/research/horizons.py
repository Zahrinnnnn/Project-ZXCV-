"""Does trendiness persist at longer bar sizes? A fixed, pre-declared test.

Set before looking (2026-11-27): bar sizes 5, 15 and 60 minutes, built from stored M1 bars.
Window 20 bars at every size, no tuning. The question: does a bar's efficiency over the last
20 bars predict its efficiency over the next 20? Measured as rank correlation on samples
taken every 20 bars so windows do not overlap. Three sizes are tried, so the bar is |t| > 2.4,
stricter than the usual 2, and the result must hold in both research and validation.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import contiguous
from zxcv.research.regimes import trailing_quantiles

BAR_MINUTES = (5, 15, 60)
EFFICIENCY_BARS = 20
# H1 uses 8 bars. The first run gave zero H1 samples: 20+20 hours always spans the daily break.
# Changed because of that, before any H1 result existed.
WINDOW_BARS = {5: 20, 15: 20, 60: 8}
T_BAR = 2.4
TRADING_DAYS_FOR_THRESHOLDS, TRADING_DAYS_MIN = 21, 5  # same history rule as the M1 regimes
BARS_PER_TRADING_DAY_MINUTES = 1380                    # about 23 hours quoted per day


def resample_bars(m1: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """Complete bars only: a bar missing any of its minutes is dropped, not patched."""
    grouped = m1.resample(f"{minutes}min")
    out = grouped.agg({"open": "first", "high": "max", "low": "min", "close": "last",
                       "tick_volume": "sum", "spread": "mean"})
    return out[grouped["close"].count().to_numpy() == minutes]


def efficiency(bars: pd.DataFrame, minutes: int, n: int = EFFICIENCY_BARS) -> pd.Series:
    """Net move over n bars divided by the path travelled. Blank if a closure sits inside the window."""
    close = bars["close"]
    step = close.diff().abs().where(contiguous(bars.index, 1, minutes))
    net = close.diff(n).abs().where(contiguous(bars.index, n, minutes))
    return net / step.rolling(n, min_periods=n).sum()


def persistence(eff: pd.Series, n: int = EFFICIENCY_BARS) -> dict:
    """Rank correlation between efficiency now and over the next n bars, on non-overlapping samples."""
    pairs = pd.DataFrame({"now": eff, "next": eff.shift(-n)}).iloc[::n].dropna()
    count = len(pairs)
    r = float(pairs["now"].rank().corr(pairs["next"].rank())) if count > 2 else float("nan")
    t = r * np.sqrt((count - 2) / (1 - r * r)) if count > 2 and abs(r) < 1 else float("nan")
    return {"samples": count, "rank_corr": r, "t": float(t)}


def trend_labels(eff: pd.Series, minutes: int) -> pd.Series:
    """ranging, mixed or trending against trailing quantiles of earlier bars only."""
    per_day = BARS_PER_TRADING_DAY_MINUTES // minutes
    values = eff.to_numpy()
    low, high = trailing_quantiles(
        values, (0.25, 0.75), window=TRADING_DAYS_FOR_THRESHOLDS * per_day,
        step=max(1, 60 // minutes), min_valid=TRADING_DAYS_MIN * per_day).T
    labels = np.select([np.isnan(values) | np.isnan(low), values > high, values < low],
                       ["unknown", "trending", "ranging"], default="mixed")
    return pd.Series(labels, index=eff.index)


def passes(result: dict) -> bool:
    return result["rank_corr"] > 0 and result["t"] > T_BAR
