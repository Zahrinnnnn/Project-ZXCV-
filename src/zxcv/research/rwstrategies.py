"""S007: random-walk strategies on M1 bars. Research code, no orders are ever sent.

Market entry at the close of the decision bar, target and stop both one forecast move D away, time exit 11 bars later.
Bars are bid prices. The ask is the bid plus the bar spread. Two same-bar rules, as in volstructures.py: "conservative"
(stop first when a bar touches both levels) and "optimistic" (target first). See docs/strategies/S007_random_walk_strategies.md.
"""

import numpy as np
import pandas as pd

from zxcv.research.volstructures import DECISION_MINUTES, SLIP_IN, SLIP_OUT

HOLD_BARS = 10                # target and stop are checked on bars T+1 to T+10, time exit at the open of bar T+11
VR_BARS = 360                 # M1 bars in the variance ratio window
VR_LOW, VR_HIGH = 0.80, 1.20
MOVE_BARS = 10                # the last move that R2 fades or follows


def variance_ratio(bars: pd.DataFrame) -> pd.Series:
    """Variance of overlapping 5-minute changes over 5 times the variance of 1-minute changes, on the last 360 bars up to
    and including T. Blank if a closure sits inside the window."""
    close = bars["close"]
    r1, r5 = close.diff(), close.diff(5)
    ratio = r5.rolling(VR_BARS).var() / (5 * r1.rolling(VR_BARS).var())
    span = bars.index.to_series().diff(VR_BARS - 1) == pd.Timedelta(minutes=VR_BARS - 1)
    return ratio.where(span.to_numpy()).replace([np.inf, -np.inf], np.nan)


def r2_sides(bars: pd.DataFrame) -> pd.Series:
    """+1 buy, -1 sell, 0 nothing. Fade the last 10-minute move when VR < 0.80, follow it when VR > 1.20."""
    vr = variance_ratio(bars)
    move = bars["close"].diff(MOVE_BARS)
    move = move.where((bars.index.to_series().diff(MOVE_BARS) == pd.Timedelta(minutes=MOVE_BARS)).to_numpy())
    sign = np.sign(move)
    side = np.where(vr < VR_LOW, -sign, np.where(vr > VR_HIGH, sign, 0.0))
    return pd.Series(np.nan_to_num(side), index=bars.index).astype(int)


def simulate_market(rule: str, side: int, t: int, d: float, o: np.ndarray, h: np.ndarray, l: np.ndarray, sp: np.ndarray, c: np.ndarray
                    ) -> tuple[float, int, str]:
    """One trade decided at bar t. Returns (pnl in dollars per ounce, index of the first bar free again, how it ended)."""
    cons = rule == "conservative"
    entry = c[t] + sp[t] + SLIP_IN if side == 1 else c[t] - SLIP_IN
    tp, sl = entry + side * d, entry - side * d
    for k in range(t + 1, t + 1 + HOLD_BARS):
        if side == 1:
            hit_tp, hit_sl = h[k] >= tp, l[k] <= sl
        else:
            hit_tp, hit_sl = l[k] + sp[k] <= tp, h[k] + sp[k] >= sl
        if hit_sl and (cons or not hit_tp):
            return -d, k + 1, "sl"
        if hit_tp:
            return d, k + 1, "tp"
    k = t + HOLD_BARS + 1
    exit_price = o[k] - SLIP_OUT if side == 1 else o[k] + sp[k] + SLIP_OUT
    return (exit_price - entry) * side, k + 1, "time"


def run_market(bars: pd.DataFrame, point: float, d: pd.Series, ok: pd.Series, sides: pd.Series, rule: str) -> pd.DataFrame:
    """Walk the decision times in order, one position at a time. One row per trade: time, pnl, side, how it ended, day."""
    o, h, l, c = (bars[x].to_numpy() for x in ("open", "high", "low", "close"))
    sp = bars["spread"].to_numpy() * point
    idx = bars.index
    span = HOLD_BARS + 1
    span_ok = np.zeros(len(bars), dtype=bool)
    span_ok[:-span] = (idx[span:] - idx[:-span]) == pd.Timedelta(minutes=span)
    decide = (idx.minute.to_numpy() % DECISION_MINUTES == 0) & span_ok & ok.to_numpy() & d.notna().to_numpy() & (sides.to_numpy() != 0)
    dist, side = d.to_numpy(), sides.to_numpy()
    rows, free = [], 0
    for t in np.flatnonzero(decide):
        if t < free:
            continue
        pnl, free, how = simulate_market(rule, int(side[t]), int(t), dist[t], o, h, l, sp, c)
        rows.append((idx[t], pnl, int(side[t]), how))
    frame = pd.DataFrame(rows, columns=["time", "pnl", "side", "how"])
    frame["time"] = pd.DatetimeIndex(frame["time"], tz="UTC") if frame.empty else frame["time"]
    frame = frame.set_index("time")
    frame["day"] = frame.index.floor("D")
    return frame
