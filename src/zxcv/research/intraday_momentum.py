"""S014: momentum on H1 bars held at most 4 bars. Side is read from the close, entry at the next open, no stops.

Pnl is a return (fraction of price) scaled by the trade's expected move. Research code, no orders."""

import numpy as np
import pandas as pd

HOLD_BARS, FIRST_BAR, BAR_MINUTES = 4, 24, 60   # fixed in the spec
VOL_ALPHA, VOL_MIN_BARS = 0.06, 48               # volatility forecast, as S008 (lambda 0.94)
COST_BP = 1.2                                    # round trip, basis points of price


def trade_table(bars: pd.DataFrame, hold: int = HOLD_BARS, first: int = FIRST_BAR, step: int = BAR_MINUTES,
                vol_min_bars: int = VOL_MIN_BARS) -> pd.DataFrame:
    """One row per trade, the same for every lookback: signal bar i, entry time, long return r, expected move vol, bars held."""
    o, c = bars["open"].to_numpy(), bars["close"].to_numpy()
    no_trade = bars["no_trade"].to_numpy()
    minutes = ((bars.index - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(minutes=1)).to_numpy()
    n = len(bars)
    step_ok = np.zeros(n, dtype=bool)                # step_ok[i]: bar i+1 follows bar i with no gap
    step_ok[:-1] = np.diff(minutes) == step
    r1 = (bars["close"] / bars["close"].shift(1) - 1).where(pd.Series(np.r_[False, step_ok[:-1]], index=bars.index))
    forecast = r1.ewm(alpha=VOL_ALPHA, min_periods=vol_min_bars, ignore_na=True).std().to_numpy()
    rows, i = [], first
    while i < n - 1:
        if not (step_ok[i] and not no_trade[i] and not no_trade[i + 1] and forecast[i] > 0):
            i += 1
            continue
        j = i + 1
        while j < i + hold and j + 1 < n and step_ok[j] and not no_trade[j + 1]:
            j += 1
        rows.append((i, bars.index[i + 1], c[j] / o[i + 1] - 1, forecast[i] * np.sqrt(j - i), j - i))
        i = j
    return pd.DataFrame(rows, columns=["signal", "time", "r", "vol", "held"]).set_index("time")


def sides(bars: pd.DataFrame, table: pd.DataFrame, lookback: int) -> np.ndarray:
    """+1 if the close rose over the last `lookback` bars at the signal, else -1 (an exact tie counts as -1)."""
    c = bars["close"].to_numpy()
    i = table["signal"].to_numpy()
    return np.where(c[i] > c[i - lookback], 1.0, -1.0)


def net_units(table: pd.DataFrame, side: np.ndarray, cost_bp: float = COST_BP) -> pd.Series:
    """Net result per trade in units of the expected move: side times return, minus the cost, over the expected move."""
    return pd.Series((side * table["r"].to_numpy() - cost_bp * 1e-4) / table["vol"].to_numpy(), index=table.index)
