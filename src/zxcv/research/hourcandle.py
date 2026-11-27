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
from zxcv.research.volstructures import SLIP_IN, SLIP_OUT

Z_LEVELS = {"medium": 1.0, "big": 2.0}
HOLDS = (5, 10, 15)
VOL_CANDLES = 288
MIN_CANDLES = 144
CANDLE_MINUTES = 5
PLACEBO_DRAWS = 1_000
PLACEBO_SEED = 10
RR = 2.0                       # target is RR times the stop distance (v0.2)
MAX_HOLD = 60                  # minutes after entry, then time exit (v0.2)
RR_PLACEBO_DRAWS = 500
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")


def candle_table(m1: pd.DataFrame) -> pd.DataFrame:
    """Five-minute candles with body and its size z against the 288 candles before. z uses only earlier candles."""
    m5 = resample_bars(m1, CANDLE_MINUTES)
    body = m5["close"] - m5["open"]
    sigma = body.rolling(VOL_CANDLES, min_periods=MIN_CANDLES).std().shift(1)
    return pd.DataFrame({"body": body, "z": (body / sigma).replace([np.inf, -np.inf], np.nan)})


def _select(m1: pd.DataFrame, level: float, hold: int) -> dict:
    """Hours whose first candle is big enough and whose span is clean: closure-free, quiet, normal spread at entry.
    Returns the kept candles, their sides, and the M1 positions of candle, entry and exit."""
    candles = candle_table(m1)
    first = candles[(candles.index.minute == 0) & (candles["z"].abs() >= level) & (candles["body"] != 0)]
    side = np.sign(first["body"]).astype(int).to_numpy()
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
    return {"first": first[keep], "side": side[keep], "pos_in": pi[keep], "pos_out": po[keep]}


def hour_trades(m1: pd.DataFrame, level: float, hold: int) -> pd.DataFrame:
    """One row per hour whose first candle has |z| of at least level: time of the candle, side, gross change from the :05 open
    to the open `hold` minutes later, in dollars per ounce on the side's direction. Blank trades are dropped."""
    sel = _select(m1, level, hold)
    opens = m1["open"].to_numpy()
    gross = sel["side"] * (opens[sel["pos_out"]] - opens[sel["pos_in"]])
    frame = pd.DataFrame({"side": sel["side"], "z": sel["first"]["z"].to_numpy(), "gross": gross}, index=sel["first"].index)
    frame["day"] = frame.index.floor("D")
    frame["hour"] = frame.index.hour
    return frame


def simulate_rr(rule: str, side: int, i: int, r: float, o, h, l, sp) -> tuple[float, str]:
    """One trade entered at the open of M1 bar i. Stop r away, target 2r away, time exit at the open of bar i + MAX_HOLD.
    Bars are bid prices, the ask is bid plus spread. Returns (net pnl in dollars per ounce, how it ended). The entry price
    already carries spread and slippage, stop and target fill at their level."""
    entry = o[i] + sp[i] + SLIP_IN if side == 1 else o[i] - SLIP_IN
    tp, sl = entry + side * RR * r, entry - side * r
    for k in range(i, i + MAX_HOLD):
        if side == 1:
            hit_tp, hit_sl = h[k] >= tp, l[k] <= sl
        else:
            hit_tp, hit_sl = l[k] + sp[k] <= tp, h[k] + sp[k] >= sl
        if hit_sl and (rule == "conservative" or not hit_tp):
            return -r, "sl"
        if hit_tp:
            return RR * r, "tp"
    k = i + MAX_HOLD
    exit_price = o[k] - SLIP_OUT if side == 1 else o[k] + sp[k] + SLIP_OUT
    return (exit_price - entry) * side, "time"


def rr_trades(m1: pd.DataFrame, level: float, point: float, cost: float, rule: str, sides: np.ndarray | None = None) -> pd.DataFrame:
    """The 1:2 version. R is half the first candle's body, skipped if R is under one round-trip cost. `sides` replaces the
    candle direction (for the placebo). One row per trade: net, how it ended, day, hour."""
    sel = _select(m1, level, MAX_HOLD)
    r = 0.5 * sel["first"]["body"].abs().to_numpy()
    big_enough = r >= cost
    o, h, l = (m1[x].to_numpy() for x in ("open", "high", "low"))
    sp = m1["spread"].to_numpy() * point
    use = sel["side"] if sides is None else sides
    rows = [(*simulate_rr(rule, int(use[j]), int(sel["pos_in"][j]), r[j], o, h, l, sp), j) for j in np.flatnonzero(big_enough)]
    idx = sel["first"].index[[j for *_, j in rows]]
    frame = pd.DataFrame({"net": [x[0] for x in rows], "how": [x[1] for x in rows]}, index=idx)
    frame["day"] = frame.index.floor("D")
    frame["hour"] = frame.index.hour
    return frame


def rr_placebo_p95(m1: pd.DataFrame, level: float, point: float, cost: float, draws: int = RR_PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> float:
    """95th percentile of the mean net when the same hours get a random side, trades re-simulated each draw (conservative rule)."""
    n = len(_select(m1, level, MAX_HOLD)["side"])
    rng = np.random.default_rng(seed)
    means = [rr_trades(m1, level, point, cost, "conservative", rng.choice([-1, 1], size=n))["net"].mean() for _ in range(draws)]
    return float(np.quantile(means, 0.95))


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
