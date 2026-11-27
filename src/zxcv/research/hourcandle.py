"""S010 step 0: does the first 5-minute candle of the hour continue? Research code, no orders are ever sent.

The signal is the sign of the :00 candle when its body is large against the previous 288 candles. The trade starts at the
open of the :05 bar and ends HOLD minutes later. The change measured is price only, the cost is taken off by the caller.
See docs/strategies/S010_hourly_first_candle.md. The labels use the future by design. Never a feature.
"""

import numpy as np
import pandas as pd

from zxcv.research.horizons import resample_bars
from zxcv.research.sessions import label_sessions
from zxcv.research.spread_gate import spread_state

Z_LEVELS = {"medium": 1.0, "big": 2.0}
HOLDS = (5, 10, 15)
VOL_CANDLES = 288
MIN_CANDLES = 144
CANDLE_MINUTES = 5
PLACEBO_DRAWS = 1_000
PLACEBO_SEED = 10
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")


def candle_table(m1: pd.DataFrame) -> pd.DataFrame:
    """Five-minute candles with body and its size z against the 288 candles before. z uses only earlier candles."""
    m5 = resample_bars(m1, CANDLE_MINUTES)
    body = m5["close"] - m5["open"]
    sigma = body.rolling(VOL_CANDLES, min_periods=MIN_CANDLES).std().shift(1)
    return pd.DataFrame({"body": body, "z": (body / sigma).replace([np.inf, -np.inf], np.nan)})


def hour_trades(m1: pd.DataFrame, level: float, hold: int) -> pd.DataFrame:
    """One row per hour whose first candle has |z| of at least level: time of the candle, side, gross change from the :05 open
    to the open `hold` minutes later, in dollars per ounce on the side's direction. Blank trades are dropped."""
    candles = candle_table(m1)
    first = candles[(candles.index.minute == 0) & (candles["z"].abs() >= level) & (candles["body"] != 0)]
    side = np.sign(first["body"]).astype(int)
    entry_t = first.index + pd.Timedelta(minutes=CANDLE_MINUTES)
    exit_t = entry_t + pd.Timedelta(minutes=hold)
    pos_c, pos_in, pos_out = (m1.index.get_indexer(t) for t in (first.index, entry_t, exit_t))
    found = (pos_c >= 0) & (pos_in >= 0) & (pos_out >= 0)
    # a missing bar or a closure inside the span makes the bar count differ from the hold
    clean = found & ((pos_out - pos_in) == hold) & ((pos_in - pos_c) == CANDLE_MINUTES)
    quiet = (~label_sessions(m1.index)["no_trade"]).to_numpy()
    abnormal = (spread_state(m1["spread"].astype(float)) == "abnormal").to_numpy()
    pc, pi, po = (np.where(clean, p, 0) for p in (pos_c, pos_in, pos_out))   # 0 is a safe placeholder, masked below
    keep = clean & quiet[pc] & quiet[pi] & quiet[po] & ~abnormal[pi]
    opens = m1["open"].to_numpy()
    idx = first.index[keep]
    gross = side.to_numpy()[keep] * (opens[po[keep]] - opens[pi[keep]])
    frame = pd.DataFrame({"side": side.to_numpy()[keep], "z": first["z"].to_numpy()[keep], "gross": gross}, index=idx)
    frame["day"] = frame.index.floor("D")
    frame["hour"] = frame.index.hour
    return frame


def day_level_t(frame: pd.DataFrame, column: str) -> tuple[float, float, int]:
    """Mean of a column, its t from day-level means, and the number of days."""
    daily = frame.groupby("day")[column].mean()
    if len(daily) < 3 or daily.std(ddof=1) == 0:
        return float(frame[column].mean()), float("nan"), len(daily)
    return float(frame[column].mean()), float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily)))), len(daily)


def placebo_p95(frame: pd.DataFrame, draws: int = PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> float:
    """95th percentile of the mean gross when the same trades get a random side."""
    moves = frame["gross"].abs().to_numpy()
    rng = np.random.default_rng(seed)
    means = (rng.choice([-1.0, 1.0], size=(draws, len(moves))) * moves).mean(axis=1)
    return float(np.quantile(means, 0.95))
