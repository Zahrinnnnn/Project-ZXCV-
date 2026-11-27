"""S002 step 0: after a quiet spell, does a break out of the range continue? No cost in the measure.

Range: highest high and lowest low of the 30 bars before bar T. Quiet: that range, as a share of the
price, sits in the lowest 20% of the previous 28,800 bars (thresholds from earlier bars only). Breakout:
the close of bar T is outside the range. Enter at the open of bar T+1, leave H minutes later.
Continuation is the price change signed with the breakout, so positive means it kept going.
See docs/strategies/S002_compression_breakout.md. The labels use the future by design. Never a feature.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import bar_features, contiguous
from zxcv.research.regimes import classify, trailing_quantiles
from zxcv.research.sessions import label_sessions
from zxcv.research.shape import forward_change
from zxcv.research.spread_gate import spread_gate

LOOKBACK = 30
COMPRESSION_QUANTILE = 0.20
HOLDS = (5, 10, 15)
T_BAR = 2.8
MIN_TRADES = 1_000
PLACEBO_DRAWS = 100
PLACEBO_SEED = 7


def range_width(bars: pd.DataFrame) -> pd.DataFrame:
    """Columns hi, lo, width for the LOOKBACK bars before each bar. Blank when a closure sits inside them."""
    ok = contiguous(bars.index, LOOKBACK)
    hi = bars["high"].shift(1).rolling(LOOKBACK).max().where(ok)
    lo = bars["low"].shift(1).rolling(LOOKBACK).min().where(ok)
    return pd.DataFrame({"hi": hi, "lo": lo, "width": (hi - lo) / bars["close"].shift(1)})


def compressed(width: pd.Series) -> pd.Series:
    """True where the width is at or below its trailing 20th percentile. Blank history gives False."""
    limit = trailing_quantiles(width.to_numpy(), (COMPRESSION_QUANTILE,))[:, 0]
    return pd.Series(width.to_numpy() <= limit, index=width.index)   # NaN compares False


def signal(bars: pd.DataFrame) -> pd.Series:
    """+1 buy break, -1 sell break, 0 nothing. Uses only bars up to and including bar T."""
    r = range_width(bars)
    direction = np.where(bars["close"] > r["hi"], 1, np.where(bars["close"] < r["lo"], -1, 0))
    return pd.Series(np.where(compressed(r["width"]), direction, 0), index=bars.index)


def eligible(bars: pd.DataFrame, point: float, hold: int, adaptive: bool = False) -> pd.Series:
    """Open spread gate, not a no-trade window, and a known volatility state that is not abnormal."""
    vol = classify(bar_features(bars, point))["vol_state"]
    base = ~label_sessions(bars.index)["no_trade"].to_numpy() & vol.isin(["low", "normal", "high"]).to_numpy()
    return pd.Series(base, index=bars.index) & spread_gate(bars, point, hold, adaptive=adaptive)["allow"]


def pick_trades(direction: pd.Series, ok: pd.Series, hold: int) -> pd.Series:
    """Signals to take, one position at a time: a new one only once the last has been closed."""
    candidates = direction[(direction != 0) & ok]
    taken, free_at = [], None
    for time in candidates.index:
        if free_at is None or time >= free_at:
            taken.append(time)
            free_at = time + pd.Timedelta(minutes=hold)   # entry at T+1, exit at T+1+hold
    return candidates.loc[taken]


def continuation(bars: pd.DataFrame, trades: pd.Series, hold: int) -> pd.DataFrame:
    """Per trade: the day and the price change signed with the breakout, in price units."""
    change = forward_change(bars, hold).reindex(trades.index)
    return pd.DataFrame({"day": trades.index.floor("D"), "signed": trades.to_numpy() * change.to_numpy()}).dropna()


def day_level_t(frame: pd.DataFrame) -> tuple[float, float, int]:
    """Mean signed change, its t statistic from day-level means, and the number of days."""
    daily = frame.groupby("day")["signed"].mean()
    if len(daily) < 3:
        return float(frame["signed"].mean()), float("nan"), len(daily)
    return float(frame["signed"].mean()), float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily)))), len(daily)


def placebo_random_direction(frame: pd.DataFrame, draws: int = PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> tuple[float, float]:
    """Same trades, random direction. Average and 95th percentile of the mean. A coin flip on the same moves."""
    rng = np.random.default_rng(seed)
    moves = frame["signed"].abs().to_numpy()   # a random sign on the raw change equals a random sign on its size
    means = (rng.choice([-1.0, 1.0], size=(draws, len(moves))) * moves).mean(axis=1)
    return float(means.mean()), float(np.quantile(means, 0.95))


def placebo_random_times(change: pd.Series, ok: pd.Series, trades: int, buy_share: float,
                         draws: int = PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> tuple[float, float]:
    """Same number of trades and same mix of buys and sells, but at random eligible bars. Catches a plain drift in
    gold: if buying and selling at random times does as well, the breakout adds nothing."""
    rng = np.random.default_rng(seed)
    pool = change[ok & change.notna()].to_numpy()
    if len(pool) < trades or trades == 0:
        return float("nan"), float("nan")
    means = np.empty(draws)
    for i in range(draws):
        picked = rng.choice(pool, size=trades, replace=False)
        sides = np.where(rng.random(trades) < buy_share, 1.0, -1.0)
        means[i] = (sides * picked).mean()
    return float(means.mean()), float(np.quantile(means, 0.95))
