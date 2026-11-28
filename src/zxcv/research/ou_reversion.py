"""S015: Ornstein-Uhlenbeck mean reversion. Signal on M15 bars, entry on M5 bars. Pnl in dollars per ounce, before cost.

Research code, no orders."""

import numpy as np
import pandas as pd

WINDOW, Z_MIN, HALF_LIFE_MIN, HALF_LIFE_MAX = 64, 2.0, 2.0, 16.0   # fixed in the spec
CONFIRM_BARS, HOLD_BARS, ATR_WINDOW, STOP_ATR = 3, 12, 20, 1.0
M15, M5 = 15, 5


def _minutes(index: pd.DatetimeIndex) -> np.ndarray:
    return ((index - pd.Timestamp(0, tz="UTC")) // pd.Timedelta(minutes=1)).to_numpy()


def ou_fit(close: pd.Series, window: int = WINDOW) -> pd.DataFrame:
    """Rolling OU fit on log price. Columns: z (stretch from the centre) and half_life (bars). Blank where b is not in (-1, 0)."""
    x = np.log(close)
    dx, lag = x.diff(), x.shift(1)
    roll = lambda s: s.rolling(window, min_periods=window)  # noqa: E731
    cov = roll(dx).cov(lag)
    b = cov / roll(lag).var()
    a = roll(dx).mean() - b * roll(lag).mean()
    resid_var = (roll(dx).var() - b * cov).clip(lower=0)
    valid = (b < 0) & (b > -1)
    b = b.where(valid)
    spread = np.sqrt(resid_var / (1 - (1 + b) ** 2))
    z = (x - (-a / b)) / spread
    half_life = np.log(2) / -np.log(1 + b)
    return pd.DataFrame({"z": z.where(spread > 0), "half_life": half_life})


def simulate(m15: pd.DataFrame, m5: pd.DataFrame, rr: float | None, rng: np.random.Generator | None = None,
             fit: pd.DataFrame | None = None, *, hold: int = HOLD_BARS, confirm: int = CONFIRM_BARS, window: int = WINDOW,
             z_min: float = Z_MIN) -> pd.DataFrame:
    """Trades as rows (index = entry time): gross pnl, exit reason, session. rr None = hold `hold` M5 bars,
    else stop at STOP_ATR times the M15 ATR and target at rr times the stop. rng given: random side, same entries."""
    fit = ou_fit(m15["close"], window) if fit is None else fit
    atr = (m15["high"] - m15["low"]).rolling(ATR_WINDOW, min_periods=ATR_WINDOW).mean().to_numpy()
    t15, t5 = _minutes(m15.index), _minutes(m5.index)
    o5, h5, l5, c5 = (m5[k].to_numpy() for k in ("open", "high", "low", "close"))
    nt15, nt5 = m15["no_trade"].to_numpy(), m5["no_trade"].to_numpy()
    n5 = len(m5)
    z, half = fit["z"].to_numpy(), fit["half_life"].to_numpy()
    span_ok = np.zeros(len(m15), dtype=bool)               # window of WINDOW bars holds at most one daily break
    span_ok[window:] = (t15[window:] - t15[:-window]) <= window * M15 + 90
    signal = (np.abs(z) >= z_min) & (half >= HALF_LIFE_MIN) & (half <= HALF_LIFE_MAX) & span_ok & ~nt15 & (atr > 0)
    rows, free_from = [], -1
    for i in np.flatnonzero(signal):
        start = t15[i] + M15                                # M15 bar closes here
        if start < free_from:
            continue
        side = -1.0 if z[i] > 0 else 1.0                    # fade the stretch
        p = np.searchsorted(t5, start)
        entry = None
        for k in range(confirm):
            q = p + k
            if q + 1 >= n5 or t5[q] != start + M5 * k or t5[q + 1] != t5[q] + M5 or nt5[q] or nt5[q + 1]:
                break
            if (c5[q] - o5[q]) * side > 0:                  # this M5 bar closed back toward the centre
                entry = q + 1
                break
        if entry is None:
            continue
        if rng is not None:                                 # random side, entry timing kept
            side = float(rng.choice((-1.0, 1.0)))
        price = o5[entry]
        stop_gap = STOP_ATR * atr[i]
        stop, target = price - side * stop_gap, price + side * (rr or 0) * stop_gap
        j, exit_price, reason = entry, None, "time"
        for j in range(entry, min(entry + hold, n5)):
            if rr is not None:
                if (l5[j] <= stop) if side > 0 else (h5[j] >= stop):
                    exit_price, reason = stop, "stop"
                    break
                if (h5[j] >= target) if side > 0 else (l5[j] <= target):
                    exit_price, reason = target, "target"
                    break
            if j + 1 >= n5 or t5[j + 1] != t5[j] + M5 or nt5[j + 1]:
                reason = "gap"
                break
        if exit_price is None:
            exit_price = c5[j]
        rows.append((m5.index[entry], side * (exit_price - price), reason, m5["session"].iloc[entry]))
        free_from = t5[j] + M5
    return pd.DataFrame(rows, columns=["time", "gross", "reason", "session"]).set_index("time")
