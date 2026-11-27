"""Spread against movement by session and by day type, from M1 bars.

Descriptive only, nothing here predicts. There is no news calendar in the data, so "news" has two stand-ins:
big days (the top 5% of days by high to low range, picked after the fact, so not usable as a live rule)
and the first Friday of the month at the US data window (a rough proxy for the jobs report).
Other releases (CPI, FOMC) are not marked.
"""

import pandas as pd

from zxcv.research.sessions import label_sessions

BIG_DAY_QUANTILE = 0.95
NEW_YORK = "America/New_York"
DATA_WINDOW = (8 * 60 + 30, 9 * 60 + 30)  # minutes after midnight New York time, 08:30 to 09:30
FIRST_FRIDAY_LAST_DAY = 7


def tag(bars: pd.DataFrame) -> pd.DataFrame:
    """Quoted bars (spread above 0) with session, no_trade, big_day, first_friday and data_window columns."""
    out = bars[bars["spread"] > 0].copy()
    labels = label_sessions(out.index)
    out["session"], out["no_trade"] = labels["session"].to_numpy(), labels["no_trade"].to_numpy()
    out["range"] = out["high"] - out["low"]
    local = out.index.tz_convert(NEW_YORK)
    day = pd.Series(local.date, index=out.index)
    daily = out.groupby(day).agg(high=("high", "max"), low=("low", "min"))
    span = daily["high"] - daily["low"]
    big = span[span >= span.quantile(BIG_DAY_QUANTILE)].index
    minutes = local.hour * 60 + local.minute
    out["big_day"] = day.isin(big).to_numpy()
    out["first_friday"] = ((local.day_of_week == 4) & (local.day <= FIRST_FRIDAY_LAST_DAY))
    out["data_window"] = (minutes >= DATA_WINDOW[0]) & (minutes < DATA_WINDOW[1]) & (local.day_of_week < 5)
    return out


def _summary(group: pd.DataFrame, point: float) -> pd.Series:
    spread = group["spread"] * point
    move = group["range"].median()
    return pd.Series({"bars": len(group), "spread_median_points": group["spread"].median(),
                      "spread_p90_points": group["spread"].quantile(0.9), "m1_range_median": move,
                      "spread_pct_of_range": 100 * spread.median() / move if move > 0 else float("nan")})


def breakdown(bars: pd.DataFrame, point: float) -> dict[str, pd.DataFrame]:
    """Three tables: by session, by session and big day, and the data window on first Fridays against other days."""
    tagged = tag(bars)
    tradable = tagged[~tagged["no_trade"]]
    def table(frame, keys):
        return frame.groupby(keys).apply(_summary, point=point, include_groups=False)
    return {"by_session": table(tradable, "session"),
            "by_session_and_big_day": table(tradable, ["big_day", "session"]),
            "data_window_first_friday": table(tagged[tagged["data_window"]], "first_friday")}
