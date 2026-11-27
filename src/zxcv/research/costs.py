"""Trading cost profile: how wide the spread is by hour, compared with how far price moves.

Hours are New York local time, so the rollover (17:00) and the US session stay in the
same row all year. The Malaysia hour for US winter and summer is shown beside each row.
Spread is the broker's per-bar spread field in points. Commission and swap are not
included because they are not known yet.
"""

import pandas as pd

NEW_YORK = "America/New_York"


def _m5_ranges(bars: pd.DataFrame) -> pd.Series:
    """High minus low for each complete 5-minute window, indexed by window start (UTC)."""
    windows = bars.resample("5min").agg({"high": "max", "low": "min", "open": "count"})
    windows = windows[windows["open"] == 5]
    return windows["high"] - windows["low"]


def spread_profile(bars: pd.DataFrame, point: float) -> pd.DataFrame:
    """One row per New York hour. A spread of 0 means no quote and is left out."""
    quoted = bars[bars["spread"] > 0]
    hour = quoted.index.tz_convert(NEW_YORK).hour.to_numpy()
    by_hour = quoted["spread"].groupby(hour)
    profile = pd.DataFrame({
        "bars": by_hour.size(),
        "spread_median": by_hour.median(),
        "spread_mean": by_hour.mean(),
        "spread_p90": by_hour.quantile(0.90),
        "spread_p99": by_hour.quantile(0.99),
    })
    ranges = _m5_ranges(bars)
    range_hour = ranges.index.tz_convert(NEW_YORK).hour.to_numpy()
    profile["m5_range_median"] = ranges.groupby(range_hour).median()
    # Round-trip cost is about one spread: buy at the ask, sell at the bid.
    profile["spread_pct_of_m5_range"] = 100 * profile["spread_median"] * point / profile["m5_range_median"]
    profile["myt_us_winter"] = [(h + 13) % 24 for h in profile.index]  # New York UTC-5, Malaysia UTC+8
    profile["myt_us_summer"] = [(h + 12) % 24 for h in profile.index]  # New York UTC-4
    profile.index.name = "ny_hour"
    return profile


def profile_stability(first: pd.DataFrame, second: pd.DataFrame) -> tuple[float, int]:
    """Largest difference in median spread (points) between two periods, and its New York hour."""
    diff = (first["spread_median"] - second["spread_median"]).abs().dropna()
    return float(diff.max()), int(diff.idxmax())
