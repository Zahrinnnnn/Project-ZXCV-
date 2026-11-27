"""Bar features. Each row uses only that bar and earlier bars, never later ones.

A row is labelled by its bar's open time, but the bar's close is only known one minute
later. So a decision made from row T is taken at the close of bar T, and any outcome
(such as a forward return) must start after it. Forward returns never go in here.

A window that spans a market closure or a missing minute gives NaN, not a guess.
Return and volatility use log changes of the close. Prices are in price units.
"""

import numpy as np
import pandas as pd

RETURN_BARS = (1, 5, 15, 60)
VOL_BARS = (15, 60)
ATR_BARS = 14
EFFICIENCY_BARS = 60
ACTIVITY_BARS = 60


def contiguous(index: pd.DatetimeIndex, back: int, bar_minutes: int = 1) -> np.ndarray:
    """True where the bar `back` rows earlier opened exactly `back` bars earlier: no closure between."""
    gap = index.to_series().diff(back)
    return (gap == pd.Timedelta(minutes=back * bar_minutes)).to_numpy()


_contiguous = contiguous  # the feature code below uses the short name


def _only(series: pd.Series, ok: np.ndarray) -> pd.Series:
    return series.where(ok)


def bar_features(bars: pd.DataFrame, point: float) -> pd.DataFrame:
    """bars: M1 frame indexed by UTC bar open time. point: price size of one spread point."""
    index = bars.index
    close, high, low = bars["close"], bars["high"], bars["low"]
    log_close = np.log(close)
    out = pd.DataFrame(index=index)

    for n in RETURN_BARS:
        out[f"ret_{n}"] = _only(log_close.diff(n), _contiguous(index, n))

    one_bar = out["ret_1"]
    for n in VOL_BARS:
        out[f"rv_{n}"] = one_bar.rolling(n, min_periods=n).std()

    previous_close = _only(close.shift(1), _contiguous(index, 1))
    true_range = pd.concat([high - low, (high - previous_close).abs(), (low - previous_close).abs()],
                           axis=1).max(axis=1, skipna=False)
    out[f"atr_{ATR_BARS}"] = true_range.rolling(ATR_BARS, min_periods=ATR_BARS).mean()
    # Same range as a share of price, so it means the same thing when gold is at 2000 or 4000.
    out[f"atr_pct_{ATR_BARS}"] = out[f"atr_{ATR_BARS}"] / close

    # Efficiency: net move over the window divided by the path travelled. 1 is a straight line.
    step = _only(close.diff().abs(), _contiguous(index, 1))
    net = _only(close.diff(EFFICIENCY_BARS).abs(), _contiguous(index, EFFICIENCY_BARS))
    out[f"efficiency_{EFFICIENCY_BARS}"] = net / step.rolling(EFFICIENCY_BARS, min_periods=EFFICIENCY_BARS).sum()

    # Tick count against its own recent average. Tick volume is quote updates, not traded volume.
    recent = bars["tick_volume"].rolling(ACTIVITY_BARS, min_periods=ACTIVITY_BARS).mean()
    out[f"activity_{ACTIVITY_BARS}"] = _only(bars["tick_volume"] / recent, _contiguous(index, ACTIVITY_BARS - 1))

    out["spread_points"] = bars["spread"].astype(float)
    # Cost against typical movement: one spread as a share of the average bar range.
    out["spread_to_atr"] = out["spread_points"] * point / out[f"atr_{ATR_BARS}"]
    return out.replace([np.inf, -np.inf], np.nan)
