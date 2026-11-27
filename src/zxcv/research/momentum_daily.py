"""S008: daily time-series momentum with volatility targeting. Research code, no orders are ever sent.

Direction at the close of day T is the sign of the N-day return up to T. Size is the target volatility over a forecast
of daily volatility known at T. The position is held to the close of T+1. See docs/strategies/S008_daily_momentum.md.
"""

import numpy as np
import pandas as pd

LOOKBACKS = (20, 60, 120)
TARGET_VOL = 0.10            # annual
SIZE_CAP = 3.0               # times equity
EWMA_LAMBDA = 0.94
VOL_MIN_DAYS = 30
TRADING_DAYS = 252
COST_DOLLARS = 0.47          # per unit of position change: spread 34 points plus 5 and 8 points slippage
SHIFT_MIN_DAYS = 250
PLACEBO_DRAWS = 1_000
PLACEBO_SEED = 8


def direction(close: pd.Series, n: int) -> pd.Series:
    """+1 if the n-day return up to and including today is above zero, -1 if below, 0 if unknown or zero."""
    return np.sign(close / close.shift(n) - 1).fillna(0.0)


def size(close: pd.Series) -> pd.Series:
    """Target volatility over the forecast daily volatility (exponentially weighted, known at today's close), capped."""
    ret = close.pct_change()
    vol = np.sqrt((ret ** 2).ewm(alpha=1 - EWMA_LAMBDA, adjust=False, min_periods=VOL_MIN_DAYS).mean())
    return (TARGET_VOL / (vol * np.sqrt(TRADING_DAYS))).clip(upper=SIZE_CAP).fillna(0.0)


def net_returns(close: pd.Series, position: pd.Series, cost_dollars: float = COST_DOLLARS, swap_per_year: float = 0.0) -> pd.Series:
    """Daily return of holding yesterday's position through today, minus the cost of the trade made at yesterday's close
    (as a share of price) and, if given, a swap charge on the size held."""
    held = position.shift(1).fillna(0.0)
    before = position.shift(2).fillna(0.0)
    trade_cost = (held - before).abs() * cost_dollars / close.shift(1)
    swap = held.abs() * swap_per_year / TRADING_DAYS
    return (held * close.pct_change() - trade_cost - swap).fillna(0.0)


def stats(returns: pd.Series, position: pd.Series | None = None) -> dict:
    """Monthly mean and t (positions last weeks, so days are not independent), annual Sharpe, total return, worst drawdown."""
    monthly = returns.groupby([returns.index.year, returns.index.month]).sum()
    t = float(monthly.mean() / (monthly.std(ddof=1) / np.sqrt(len(monthly)))) if len(monthly) > 2 and monthly.std(ddof=1) > 0 else float("nan")
    equity = (1 + returns).cumprod()
    out = {"months": len(monthly), "monthly_mean": float(monthly.mean()), "monthly_t": t,
           "sharpe": float(returns.mean() / returns.std(ddof=1) * np.sqrt(TRADING_DAYS)) if returns.std(ddof=1) > 0 else float("nan"),
           "total_return": float(equity.iloc[-1] - 1), "max_drawdown": float(((equity.cummax() - equity) / equity.cummax()).max())}
    if position is not None:
        sign = np.sign(position)
        out["sign_changes"] = int((sign.diff().abs() > 0).sum())
        out["days_in_market"] = float((position.abs() > 0).mean())
    return out


def placebo_p(close: pd.Series, dir_: pd.Series, size_: pd.Series, window: slice, observed_sharpe: float,
              draws: int = PLACEBO_DRAWS, seed: int = PLACEBO_SEED) -> float:
    """Share of circular shifts of the direction series (by 250 days or more) whose net Sharpe is at least the observed one.
    Same trend persistence, long-short mix and trade count, no link to the future. Size stays on its own days."""
    rng = np.random.default_rng(seed)
    d = dir_.to_numpy()
    n = len(d)
    hits = 0
    for _ in range(draws):
        k = int(rng.integers(SHIFT_MIN_DAYS, n - SHIFT_MIN_DAYS))
        shifted = pd.Series(np.roll(d, k), index=dir_.index)
        r = net_returns(close, shifted * size_)[window]
        sd = r.std(ddof=1)
        if sd > 0 and r.mean() / sd * np.sqrt(TRADING_DAYS) >= observed_sharpe:
            hits += 1
    return (hits + 1) / (draws + 1)
