"""S016: signals and exits for the intraday search (1-hour hold or 1:1.5). See docs/strategies/S016_intraday_search.md.

Signals return a Series of sides (+1 long, -1 short) indexed by the entry time, which is always the open of an M1 bar
after the signal bar closed. Pure functions: bars in, entries or trades out.
"""

import numpy as np
import pandas as pd

from zxcv.research.horizons import resample_bars

HOLD_MIN = 60       # spec: 60-minute hold or cap
MIN_BARS = 45       # spec: skip a window with fewer M1 bars than this
ATR_BARS = 20       # spec: ATR over the last 20 complete M15 bars
STOP_ATR = 1.0      # spec exit B: stop 1 ATR
SWEEP_BARS = 15     # spec F4: a sweep must close back inside within 15 M1 bars
BROKER_TZ = "Europe/Athens"
WEEKDAYS = 5


def m15_atr(m1: pd.DataFrame) -> pd.Series:
    """Mean M15 range of the last 20 complete M15 bars, indexed by the time the last of them closed."""
    m15 = resample_bars(m1, 15)
    atr = (m15["high"] - m15["low"]).rolling(ATR_BARS).mean().dropna()
    atr.index = atr.index + pd.Timedelta(minutes=15)
    return atr


def simulate(m1: pd.DataFrame, entries: pd.Series, rr: float | None, atr: pd.Series) -> pd.DataFrame:
    """Trades for the given entries. rr None is exit A (hold 60 minutes), otherwise exit B (stop 1 ATR, target rr ATR,
    60-minute cap, stop first when both fall in one bar). Entries without a clean 60-minute window are dropped."""
    entries = entries[~entries.index.duplicated()].sort_index()
    idx, n = m1.index, len(m1)
    i = idx.searchsorted(entries.index)
    j = idx.searchsorted(entries.index + pd.Timedelta(minutes=HOLD_MIN))
    a_pos = atr.index.searchsorted(entries.index, side="right") - 1
    blocked = np.concatenate([[0], np.cumsum(m1["no_trade"].to_numpy())])
    ok = (i < n) & (j - i >= MIN_BARS) & (a_pos >= 0)
    ok[ok] &= idx[i[ok]] == entries.index[ok]
    ok[ok] &= blocked[j[ok]] == blocked[i[ok]]
    i, j, side = i[ok], j[ok], entries.to_numpy()[ok].astype(float)
    open_, high, low, close = (m1[c].to_numpy() for c in ("open", "high", "low", "close"))
    entry = open_[i]
    gross = side * (close[j - 1] - entry)
    reason = np.full(len(i), "time", dtype=object)
    if rr is not None and len(i):
        a = atr.to_numpy()[a_pos[ok]] * STOP_ATR
        win = i[:, None] + np.arange(HOLD_MIN)
        inside = win < j[:, None]
        win = np.minimum(win, n - 1)
        stop_px, target_px = entry - side * a, entry + side * rr * a
        long = side[:, None] > 0
        hit_stop = inside & np.where(long, low[win] <= stop_px[:, None], high[win] >= stop_px[:, None])
        hit_target = inside & np.where(long, high[win] >= target_px[:, None], low[win] <= target_px[:, None])
        never = HOLD_MIN + 1
        first_stop = np.where(hit_stop.any(1), hit_stop.argmax(1), never)
        first_target = np.where(hit_target.any(1), hit_target.argmax(1), never)
        stopped = (first_stop < never) & (first_stop <= first_target)   # same bar: stop first
        targeted = (first_target < never) & ~stopped
        gross = np.where(stopped, -a, np.where(targeted, rr * a, gross))
        reason = np.where(stopped, "stop", np.where(targeted, "target", reason))
    return pd.DataFrame({"side": side, "gross": gross, "reason": reason}, index=entries.index[ok])


def _local(index: pd.DatetimeIndex, tz: str):
    local = index.tz_convert(tz)
    return pd.Index(local.date), (local.hour * 60 + local.minute).to_numpy(), local.day_of_week.to_numpy()


def _next_bar(m1: pd.DataFrame, signal_times: pd.DatetimeIndex, sides: np.ndarray) -> pd.Series:
    """Entry at the open of the bar after each signal bar, only if it comes within 5 minutes."""
    pos = m1.index.searchsorted(signal_times, side="right")
    keep = pos < len(m1)
    entry = m1.index[pos[keep]]
    near = (entry - signal_times[keep]) <= pd.Timedelta(minutes=5)
    return pd.Series(sides[keep][near], index=entry[near])


def hour_entries(m1: pd.DataFrame) -> pd.Series:
    """F1: every bar at minute 0 of a broker-clock hour. Values are the broker hour (the side is set later)."""
    _, minutes, _ = _local(m1.index, BROKER_TZ)
    at_hour = (minutes % 60 == 0) & ~m1["no_trade"].to_numpy()
    return pd.Series(minutes[at_hour] // 60, index=m1.index[at_hour])


def range_breaks(m1: pd.DataFrame, range_spec: tuple[str, int, int], window_spec: tuple[str, int, int]) -> pd.Series:
    """F2 and F3: side of the first M1 close outside a range, entered at the next bar (the follow side).
    Each spec is (time zone, start minute after local midnight, length in minutes). Range and window share a local date."""
    tz, start, length = range_spec
    day, minutes, weekday = _local(m1.index, tz)
    in_range = (minutes >= start) & (minutes < start + length) & (weekday < WEEKDAYS)
    grouped = m1[in_range].groupby(day[in_range])
    full = grouped.size() >= length // 2
    top, bottom = grouped["high"].max()[full], grouped["low"].min()[full]

    tz, start, length = window_spec
    day, minutes, weekday = _local(m1.index, tz)
    in_window = (minutes >= start) & (minutes < start + length) & (weekday < WEEKDAYS) & ~m1["no_trade"].to_numpy()
    w = m1[in_window]
    wday = pd.Series(day[in_window], index=w.index)
    hi, lo = wday.map(top).to_numpy(dtype=float), wday.map(bottom).to_numpy(dtype=float)
    side = np.where(w["close"].to_numpy() > hi, 1, np.where(w["close"].to_numpy() < lo, -1, 0))
    breaks = pd.DataFrame({"day": wday.to_numpy(), "side": side}, index=w.index)
    first = breaks[breaks["side"] != 0].groupby("day").head(1)
    return _next_bar(m1, first.index, first["side"].to_numpy())


def prior_day_signals(m1: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """F4: (break, sweep) entries against the previous broker-clock day's high and low. First event of the day only.
    Break follows the first close outside. Sweep fades a poke outside that closes back inside within 15 bars."""
    day, _, _ = _local(m1.index, BROKER_TZ)
    daily = m1.groupby(day).agg(high=("high", "max"), low=("low", "min"))
    prior = daily.shift(1)
    days = pd.Series(day, index=m1.index)
    pdh, pdl = days.map(prior["high"]).to_numpy(dtype=float), days.map(prior["low"]).to_numpy(dtype=float)
    tradable = ~m1["no_trade"].to_numpy() & ~np.isnan(pdh)
    high, low, close = (m1[c].to_numpy() for c in ("high", "low", "close"))

    side = np.where(close > pdh, 1, np.where(close < pdl, -1, 0)) * tradable
    breaks = pd.DataFrame({"day": days.to_numpy(), "side": side}, index=m1.index)
    first = breaks[breaks["side"] != 0].groupby("day").head(1)
    break_entries = _next_bar(m1, first.index, first["side"].to_numpy())

    poke = np.where(high > pdh, 1, np.where(low < pdl, -1, 0)) * tradable
    pokes = pd.DataFrame({"day": days.to_numpy(), "side": poke}, index=m1.index)
    first = pokes[pokes["side"] != 0].groupby("day").head(1)
    times, sides = [], []
    for t, row in first.iterrows():
        k = m1.index.get_loc(t)
        stop = min(k + SWEEP_BARS + 1, len(m1))            # the poke bar itself counts
        level = pdh[k] if row["side"] > 0 else pdl[k]
        back = close[k:stop] < level if row["side"] > 0 else close[k:stop] > level
        same_day = days.to_numpy()[k:stop] == row["day"]
        hit = np.flatnonzero(back & same_day & tradable[k:stop])
        if len(hit):
            times.append(m1.index[k + hit[0]])
            sides.append(-row["side"])
    sweep_entries = _next_bar(m1, pd.DatetimeIndex(times, tz="UTC"), np.array(sides, dtype=int))
    return break_entries, sweep_entries
