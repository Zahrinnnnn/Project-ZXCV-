"""S003 step 0: after a large 5-minute move, does the move continue? No cost in the measure.

Signal at the close of bar T: the 5-minute move divided by what a 5-minute move usually is (one-minute
volatility of the 60 bars before T, scaled by the square root of 5). Large means |z| of at least 2.
Continuation is the price change after entry, signed with the move. Enter at the open of bar T+1, leave
H minutes later. The trade picking, the placebos and the day-level t come from breakout.py.
See docs/strategies/S003_session_momentum.md. The labels use the future by design. Never a feature.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import contiguous

MOVE_MINUTES = 5
Z_BAR = 2.0
HOLDS = (3, 5, 10)
T_BAR = 2.8
MIN_TRADES = 1_000
SESSION_MIN_TRADES = 200
VOL_BARS = 60


def move_z(bars: pd.DataFrame) -> pd.Series:
    """The 5-minute move in units of its usual size. Blank when a closure sits inside the window or the
    volatility is unknown or zero. The volatility uses only bars before T."""
    close = bars["close"]
    one_bar = np.log(close).diff().where(contiguous(bars.index, 1))
    vol = one_bar.rolling(VOL_BARS, min_periods=VOL_BARS).std().shift(1)
    move = (close - close.shift(MOVE_MINUTES)).where(contiguous(bars.index, MOVE_MINUTES))
    usual = vol * close.shift(MOVE_MINUTES) * np.sqrt(MOVE_MINUTES)
    return (move / usual).replace([np.inf, -np.inf], np.nan)


def signal(bars: pd.DataFrame) -> pd.Series:
    """+1 buy after a large rise, -1 sell after a large fall, 0 nothing. Uses only bars up to and including bar T."""
    z = move_z(bars)
    return pd.Series(np.where(z >= Z_BAR, 1, np.where(z <= -Z_BAR, -1, 0)), index=bars.index)   # NaN gives 0
