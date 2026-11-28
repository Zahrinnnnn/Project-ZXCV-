"""S012: trade the next bar with or against the last bar. Gross pnl in dollars per 1 ounce, before cost.

Trend pnl = sign(last move) * (next close - next open). Reversal is the exact negative. No stops, no tuning."""

import numpy as np
import pandas as pd

BIG_WINDOW, BIG_QUANTILE = 200, 0.80  # trailing bars and share, fixed in the spec


def trend_trades(bars: pd.DataFrame, bar_minutes: int, big_only: bool) -> pd.DataFrame:
    """One row per signal bar with the trade on the next bar. Columns: gross (trend direction), session."""
    move = bars["close"] - bars["open"]
    nxt = bars["close"].shift(-1) - bars["open"].shift(-1)
    gap = pd.Series(bars.index, index=bars.index).shift(-1) - bars.index
    ok = (gap == pd.Timedelta(minutes=bar_minutes)) & (move != 0)
    ok &= ~bars["no_trade"] & ~bars["no_trade"].shift(-1, fill_value=True)
    if big_only:
        threshold = move.abs().rolling(BIG_WINDOW, min_periods=BIG_WINDOW).quantile(BIG_QUANTILE).shift(1)
        ok &= move.abs() >= threshold
    gross = np.sign(move) * nxt
    return pd.DataFrame({"gross": gross[ok], "session": bars["session"][ok]})


def summarize(gross: pd.Series, cost: float, split: pd.Timestamp) -> dict:
    """Mean net pnl, day-level t (days are the independent unit), and net mean in each half."""
    net = gross - cost
    daily = net.groupby(net.index.tz_convert("UTC").normalize()).sum()
    se = daily.std(ddof=1) / np.sqrt(len(daily)) if len(daily) > 2 else np.nan
    t = float(daily.mean() / se) if se and se > 0 else float("nan")
    return {"trades": int(len(net)), "gross": float(gross.mean()), "net": float(net.mean()), "t_day": t,
            "net_first_half": float(net[net.index < split].mean()), "net_second_half": float(net[net.index >= split].mean())}
