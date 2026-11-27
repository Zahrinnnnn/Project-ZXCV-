"""S011: catch the run. A rides a move that is underway, B places a straddle sized by the V001 forecast. Research code, no orders are sent.

Both use one trailing-stop exit. Bars are bid prices, the ask is bid plus the bar's spread. See docs/strategies/S011_trend_run.md.
"""

import numpy as np
import pandas as pd

from zxcv.research.horizons import resample_bars
from zxcv.research.sessions import label_sessions
from zxcv.research.spread_gate import spread_state
from zxcv.research.volforecast import features, fit, predict, target
from zxcv.research.volstructures import SLIP_IN, SLIP_OUT

MAX_HOLD = 120                 # minutes after the entry bar
TRIGGER_Z = 2.5
MOVE_CANDLES = 3               # 15 minutes
VOL_STEPS = 288
MIN_STEPS = 144
MIN_RATIO = 2.0                # B: D must be at least this many round-trip costs
DECISION_STEP = 30             # B: a decision every 30 minutes
ORDER_BARS = 30                # B: pending orders live for the next 30 bars
FORECAST_HORIZON = 30
B_STARTS = pd.to_datetime(["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"], utc=True)
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")
PLACEBO_DRAWS = 200
PLACEBO_SEED = 11


def simulate_trail(side: int, k0: int, entry: float, r: float, o, h, l, sp) -> tuple[int, float, str]:
    """A trade that starts at M1 bar k0 at price `entry`. Returns (index of the exit bar, net pnl per ounce, how it ended)."""
    best, stop = entry, entry - side * r
    for k in range(k0, k0 + MAX_HOLD):
        if side == 1 and l[k] <= stop:
            return k, min(stop, o[k]) - entry, "stop"                  # a gap past the stop fills at the open
        if side == -1 and h[k] + sp[k] >= stop:
            return k, entry - max(stop, o[k] + sp[k]), "stop"
        best = max(best, h[k]) if side == 1 else min(best, l[k] + sp[k])
        stop = best - r if side == 1 else best + r              # moves after the bar, never against the trade
    k = k0 + MAX_HOLD
    exit_price = o[k] - SLIP_OUT if side == 1 else o[k] + sp[k] + SLIP_OUT
    return k, (exit_price - entry) * side, "time"


def _arrays(m1: pd.DataFrame, point: float):
    o, h, l = (m1[x].to_numpy() for x in ("open", "high", "low"))
    ok = ((~label_sessions(m1.index)["no_trade"]).to_numpy() & (spread_state(m1["spread"].astype(float)) != "abnormal").to_numpy())
    span = np.zeros(len(m1), dtype=bool)
    span[:-MAX_HOLD] = (m1.index[MAX_HOLD:] - m1.index[:-MAX_HOLD]) == pd.Timedelta(minutes=MAX_HOLD)
    return o, h, l, m1["spread"].to_numpy() * point, ok & span


def triggers_a(m1: pd.DataFrame) -> pd.DataFrame:
    """One row per 5-minute candle close where the last 15 minutes moved at least TRIGGER_Z times normal: M1 position of the next
    bar (the entry bar), side and R. Uses earlier data only for the normal size."""
    m5 = resample_bars(m1, 5)
    span = pd.Timedelta(minutes=5 * (MOVE_CANDLES - 1))
    move = (m5["close"] - m5["open"].shift(MOVE_CANDLES - 1)).where((m5.index.to_series().diff(MOVE_CANDLES - 1) == span).to_numpy())
    z = move / move.rolling(VOL_STEPS, min_periods=MIN_STEPS).std().shift(1)
    hit = (z.abs() >= TRIGGER_Z).to_numpy()
    entry_t = m5.index[hit] + pd.Timedelta(minutes=5)
    frame = pd.DataFrame({"pos": m1.index.get_indexer(entry_t), "side": np.sign(move[hit]).astype(int).to_numpy(),
                          "r": 0.5 * move[hit].abs().to_numpy()})
    return frame[frame["pos"] >= 0].reset_index(drop=True)


def run_a(m1: pd.DataFrame, point: float, cost: float, trig: pd.DataFrame, sides: np.ndarray | None = None) -> pd.DataFrame:
    """Walk the triggers in order, one position at a time. `sides` replaces the move's direction (placebo)."""
    o, h, l, sp, ok = _arrays(m1, point)
    use = trig["side"].to_numpy() if sides is None else sides
    rows, free = [], 0
    for j, (i, r) in enumerate(zip(trig["pos"].to_numpy(), trig["r"].to_numpy())):
        if i < free or not ok[i] or r < cost:
            continue
        s = int(use[j])
        entry = o[i] + sp[i] + SLIP_IN if s == 1 else o[i] - SLIP_IN
        k, pnl, how = simulate_trail(s, i, entry, r, o, h, l, sp)
        rows.append((m1.index[i], pnl, how))
        free = k + 1
    return _frame(rows)


def walk_forward_d(m1: pd.DataFrame, starts=B_STARTS) -> pd.Series:
    """V001 expected move D over the next 30 minutes (dollars). Each month uses a model fitted on bars before that month."""
    feat = features(m1)
    out = pd.Series(np.nan, index=m1.index)
    ends = list(starts[1:]) + [m1.index.max() + pd.Timedelta(minutes=1)]
    for start, end in zip(starts, ends):
        train = m1[m1.index < start]
        model = fit(features(train), target(train, FORECAST_HORIZON))
        rows = (m1.index >= start) & (m1.index < end)
        out.loc[rows] = np.exp(predict(model, feat[rows])["model"]) * np.sqrt(FORECAST_HORIZON)
    return out


def run_b(m1: pd.DataFrame, point: float, cost: float, d: pd.Series, constant_d: float | None = None, starts=B_STARTS) -> tuple[pd.DataFrame, int]:
    """Straddle every 30 minutes. Returns the trades and how many decisions touched both levels in one bar."""
    o, h, l, sp, ok = _arrays(m1, point)
    c = m1["close"].to_numpy()
    dist = d.to_numpy() if constant_d is None else np.full(len(m1), constant_d)
    idx = m1.index
    pend = np.zeros(len(m1), dtype=bool)
    pend[:-ORDER_BARS] = (idx[ORDER_BARS:] - idx[:-ORDER_BARS]) == pd.Timedelta(minutes=ORDER_BARS)
    decide = ((idx.minute.to_numpy() % DECISION_STEP == 0) & (idx >= starts[0]) & ok & pend
              & np.isfinite(d.to_numpy()) & (dist >= MIN_RATIO * cost))
    rows, both, free = [], 0, 0
    for t in np.flatnonzero(decide):
        if t < free:
            continue
        up, down, dd = c[t] + dist[t], c[t] - dist[t], dist[t]
        for j in range(t + 1, t + 1 + ORDER_BARS):
            hit_up, hit_down = h[j] + sp[j] >= up, l[j] <= down
            if not (hit_up or hit_down):
                continue
            if hit_up and hit_down:
                both += 1
                rows.append((idx[j], -dd, "both"))
                free = j + 1
                break
            s = 1 if hit_up else -1
            entry = max(up, o[j] + sp[j]) + SLIP_IN if s == 1 else min(down, o[j]) - SLIP_IN
            if j + MAX_HOLD >= len(m1) or idx[j + MAX_HOLD] - idx[j] != pd.Timedelta(minutes=MAX_HOLD):
                break                                           # a closure inside the hold: not traded
            k, pnl, how = simulate_trail(s, j, entry, dd, o, h, l, sp)
            rows.append((idx[j], pnl, how))
            free = k + 1
            break
    return _frame(rows), both


def _frame(rows: list) -> pd.DataFrame:
    frame = pd.DataFrame(rows, columns=["time", "net", "how"])
    frame["time"] = pd.DatetimeIndex(frame["time"], tz="UTC") if frame.empty else frame["time"]
    frame = frame.set_index("time")
    frame["day"] = frame.index.floor("D")
    return frame


def day_level_t(frame: pd.DataFrame) -> tuple[float, float, int]:
    """Mean net, its t from day-level means, and the number of days."""
    daily = frame.groupby("day")["net"].mean()
    if len(daily) < 3 or daily.std(ddof=1) == 0:
        return float(frame["net"].mean()), float("nan"), len(daily)
    return float(frame["net"].mean()), float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily)))), len(daily)


def placebo_p95_a(m1: pd.DataFrame, point: float, cost: float, trig: pd.DataFrame, draws: int = PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> float:
    """95th percentile of the mean net when the same triggers get a random side, re-simulated each draw."""
    rng = np.random.default_rng(seed)
    means = [run_a(m1, point, cost, trig, rng.choice([-1, 1], size=len(trig)))["net"].mean() for _ in range(draws)]
    return float(np.quantile(means, 0.95))
