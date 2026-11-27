"""Spread gate: does the expected move beat today's cost of a round trip?

Pure functions, bars in and a frame out. It decides nothing about direction, only whether a trade
is worth taking at the cost of the moment. A buy fills at the ask and a sell at the bid, so one
round trip pays the spread once, plus any slippage on both sides.

Everything is computed from bars before the decision, and bad or missing input means no trade.
Fixed in advance and not tuned: MIN_RATIO, the spread bands, the slippage figures.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import bar_features

MIN_RATIO = 2.0          # expected move must be at least 2 times the round-trip cost (was 3 until the user changed it)
NORMAL_BAND_POINTS = 2.0     # spread up to 2 points above its recent median is normal (HFM: 34 to 36)
ABNORMAL_BAND_POINTS = 12.0  # more than 12 points above it is abnormal (HFM: above 46, the highest in 30 days). Between: wide
BASELINE_BARS = 1_440    # about one trading day of M1 bars, the spread's recent median
BASELINE_MIN_BARS = 240
SLIPPAGE_POINTS = 5.0        # entry side. HFM real fills 2026-11-27: median 1, mean 4, p90 22 (97 deals, rough)
SLIPPAGE_EXIT_POINTS = 8.0   # exit side. Same fills: median 3, mean 9, p90 30. Stop and target fills had no slippage
COMMISSION = 0.0         # per round trip, in price units. Unknown for this broker
SLIPPAGE_CAP_MULTIPLE = 4.0  # adaptive slippage never goes above 4 times the base. A guess, not measured


def round_trip_cost(spread_points, point: float, slippage_points: float = SLIPPAGE_POINTS,
                    commission: float = COMMISSION, exit_slippage_points: float = SLIPPAGE_EXIT_POINTS):
    """Cost of a round trip in price units (dollars per ounce): one spread plus entry and exit slippage."""
    return spread_points * point + (slippage_points + exit_slippage_points) * point + commission


def adaptive_slippage(rv: pd.Series, base_points: float = SLIPPAGE_POINTS) -> pd.Series:
    """Slippage for one side in points (pass the exit base for the exit side). Base in a calm market, up to
    SLIPPAGE_CAP_MULTIPLE times base when the last 15 minutes are more volatile than the recent norm (fast
    markets fill worse). A blank volatility gives the cap, so missing data is treated as the worst case. The
    bases come from real fills, the widening shape is still an assumption (p90 fills sit near the cap)."""
    baseline = rv.rolling(BASELINE_BARS, min_periods=BASELINE_MIN_BARS).median().shift(1)
    multiple = (rv / baseline).clip(lower=1.0, upper=SLIPPAGE_CAP_MULTIPLE).fillna(SLIPPAGE_CAP_MULTIPLE)
    return base_points * multiple


def spread_state(spread_points: pd.Series) -> pd.Series:
    """normal, wide, abnormal or unknown, against the median of the earlier bars (this bar not included)."""
    quoted = spread_points.where(spread_points > 0)
    baseline = quoted.rolling(BASELINE_BARS, min_periods=BASELINE_MIN_BARS).median().shift(1)
    above = spread_points - baseline
    state = np.select([above > ABNORMAL_BAND_POINTS, above > NORMAL_BAND_POINTS, above <= NORMAL_BAND_POINTS],
                      ["abnormal", "wide", "normal"], default="unknown")
    return pd.Series(np.where(spread_points > 0, state, "unknown"), index=spread_points.index)


def spread_gate(bars: pd.DataFrame, point: float, hold_minutes: int, *, flat_spread_points: float | None = None,
                min_ratio: float = MIN_RATIO, adaptive: bool = False) -> pd.DataFrame:
    """Columns: cost, expected_move, ratio, spread_state, allow. adaptive=True makes slippage rise with volatility.

    expected_move is one standard deviation of a hold_minutes move, from the last 60 one-minute returns
    scaled by the square root of time (a random walk shortcut). flat_spread_points replaces the bar's own
    spread to ask what a day at that spread would look like.
    """
    features = bar_features(bars, point)
    spread = features["spread_points"] if flat_spread_points is None else pd.Series(
        flat_spread_points, index=bars.index).where(bars["spread"] > 0)
    out = pd.DataFrame(index=bars.index)
    entry_slip, exit_slip = ((adaptive_slippage(features["rv_15"]), adaptive_slippage(features["rv_15"], SLIPPAGE_EXIT_POINTS))
                             if adaptive else (SLIPPAGE_POINTS, SLIPPAGE_EXIT_POINTS))
    out["cost"] = round_trip_cost(spread, point, entry_slip, exit_slippage_points=exit_slip)
    out["expected_move"] = features["rv_60"] * bars["close"] * np.sqrt(hold_minutes)
    out["ratio"] = out["expected_move"] / out["cost"]
    out["spread_state"] = spread_state(features["spread_points"])
    out["allow"] = (out["spread_state"] == "normal") & (out["ratio"] >= min_ratio)   # NaN ratio gives False
    return out
