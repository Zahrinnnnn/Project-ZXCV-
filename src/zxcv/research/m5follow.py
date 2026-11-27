"""S006 step 0: what happens after a large M5 move? Research code, no orders are ever sent.

M5 bars are built from the stored M1 bars (complete bars only). Signal at the close of M5 bar T: its close-to-close
change in units of the usual M5 change (standard deviation of the 60 changes before T). Large means |z| of at least 2.
Entry at the open of bar T+1, exit at the open of bar T+1+H. The change measured is price only, cost is taken off later.
See docs/strategies/S006_m5_move_followthrough.md. The labels use the future by design. Never a feature.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import contiguous
from zxcv.research.horizons import resample_bars
from zxcv.research.sessions import label_sessions

BAR_MINUTES = 5
Z_BAR = 2.0
VOL_BARS = 60
HOLDS = (3, 6, 12)           # M5 bars: 15, 30, 60 minutes
T_BAR = 3.0
MIN_TRADES = 1_000
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")


def build_m5(m1: pd.DataFrame) -> pd.DataFrame:
    return resample_bars(m1, BAR_MINUTES)


def move_z(m5: pd.DataFrame) -> pd.Series:
    """Close-to-close change of bar T in units of its usual size. Blank across a closure or when volatility is unknown or zero.
    The volatility uses only bars before T."""
    change = m5["close"].diff().where(contiguous(m5.index, 1, BAR_MINUTES))
    vol = change.rolling(VOL_BARS, min_periods=VOL_BARS).std().shift(1)
    return (change / vol).replace([np.inf, -np.inf], np.nan)


def signal(m5: pd.DataFrame) -> pd.Series:
    """+1 after a large rise, -1 after a large fall, 0 nothing. Uses only bars up to and including bar T."""
    z = move_z(m5)
    return pd.Series(np.where(z >= Z_BAR, 1, np.where(z <= -Z_BAR, -1, 0)), index=m5.index)


def _ahead(values: pd.Series, bars: int, fill) -> pd.Series:
    return values.shift(-bars, fill_value=fill)


def eligible(m5: pd.DataFrame, abnormal: pd.Series, hold: int) -> pd.Series:
    """No closure from T to the exit, not a no-trade window at T, entry or exit, spread not abnormal at T or entry."""
    idx = m5.index
    span = (hold + 1) * BAR_MINUTES
    no_closure = ((idx.to_series().shift(-(hold + 1)) - idx.to_series()) == pd.Timedelta(minutes=span)).to_numpy()
    quiet = ~label_sessions(idx)["no_trade"]
    quiet_all = quiet & _ahead(quiet, 1, False) & _ahead(quiet, hold + 1, False)
    calm = ~abnormal & ~_ahead(abnormal, 1, True)
    return pd.Series(no_closure, index=idx) & quiet_all & calm


def forward_change(m5: pd.DataFrame, hold: int) -> pd.Series:
    """Open of bar T+1+hold minus open of bar T+1, blank when a closure sits in between. Dollars per ounce."""
    opens = m5["open"]
    exit_price, entry = opens.shift(-(hold + 1)), opens.shift(-1)
    ok = (m5.index.to_series().shift(-(hold + 1)) - m5.index.to_series().shift(-1)) == pd.Timedelta(minutes=hold * BAR_MINUTES)
    return (exit_price - entry).where(ok.to_numpy())


def pick_trades(direction: pd.Series, ok: pd.Series, hold: int) -> pd.Series:
    """Signals to take, one position at a time. A trade from bar T is closed at T + (hold+1) bars, a new signal is decided
    at the close of its own bar, so it may come from bar T + hold on."""
    candidates = direction[(direction != 0) & ok]
    taken, free_at = [], None
    for time in candidates.index:
        if free_at is None or time >= free_at:
            taken.append(time)
            free_at = time + pd.Timedelta(minutes=hold * BAR_MINUTES)
    return candidates.loc[taken]
