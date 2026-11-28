"""S013: volatility-scaled momentum on M15 bars with a stop at 1 ATR and a target at R times the stop.

Pnl is in dollars per 1 ounce, before cost. Research code, no orders."""

import numpy as np
import pandas as pd

LOOKBACK, ATR_WINDOW, Z_MIN, HOLD_BARS, BAR_MINUTES = 8, 20, 1.0, 16, 15  # fixed in the spec


def simulate(bars: pd.DataFrame, rr: float, rng: np.random.Generator | None = None, *, lookback: int = LOOKBACK,
             atr_window: int = ATR_WINDOW, z_min: float = Z_MIN, hold: int = HOLD_BARS,
             step: int = BAR_MINUTES) -> pd.DataFrame:
    """Trades as rows (index = entry time) with gross pnl and exit reason. rng given: random side, same entries."""
    o, h, lo, c = (bars[k].to_numpy() for k in ("open", "high", "low", "close"))
    no_trade = bars["no_trade"].to_numpy()
    minutes = ((bars.index - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(minutes=1)).to_numpy()  # unit-safe
    atr = (bars["high"] - bars["low"]).rolling(atr_window, min_periods=atr_window).mean().to_numpy()
    n = len(bars)
    step_ok = np.zeros(n, dtype=bool)                       # step_ok[i]: bar i+1 follows bar i with no gap
    step_ok[:-1] = np.diff(minutes) == step
    rows, i = [], lookback
    while i < n - 1:
        window_ok = minutes[i] - minutes[i - lookback] == lookback * step
        if not (window_ok and step_ok[i] and not no_trade[i] and not no_trade[i + 1] and atr[i] > 0):
            i += 1
            continue
        z = (c[i] - c[i - lookback]) / (atr[i] * np.sqrt(lookback))
        if abs(z) < z_min:
            i += 1
            continue
        side = (1.0 if z > 0 else -1.0) if rng is None else float(rng.choice((-1.0, 1.0)))
        entry, stop_gap = o[i + 1], atr[i]
        stop, target = entry - side * stop_gap, entry + side * rr * stop_gap
        j, exit_price, reason = i + 1, None, "time"
        for j in range(i + 1, min(i + 1 + hold, n)):
            hit_stop = (lo[j] <= stop) if side > 0 else (h[j] >= stop)
            hit_target = (h[j] >= target) if side > 0 else (lo[j] <= target)
            if hit_stop:                                    # stop first when both fall in one bar
                exit_price, reason = stop, "stop"
                break
            if hit_target:
                exit_price, reason = target, "target"
                break
            if j + 1 >= n or not step_ok[j] or no_trade[j + 1]:
                reason = "gap"
                break
        if exit_price is None:
            exit_price = c[j]
        rows.append((bars.index[i + 1], side * (exit_price - entry), reason, bars["session"].iloc[i + 1]))
        i = j
    return pd.DataFrame(rows, columns=["time", "gross", "reason", "session"]).set_index("time")
