"""V001: forecast how big the next few minutes of movement will be (not the direction).

Features use bars up to and including bar T. The target uses the next H bars, by design, and is never a
feature. Model: least squares on log realized volatility over several windows plus a time-of-day term
taken from the training bars only. See docs/strategies/V001_volatility_forecast.md.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import contiguous

WINDOWS = (5, 15, 60, 240, 1_440)
HORIZONS = (5, 10, 30)
MIN_SHARE = 0.9          # a window needs 90% of its bars (a weekend closure inside a long window is skipped over)
T_BAR = 2.8
R2_BAR = 0.25
TOP_TO_BOTTOM = 3.0
GROUPS = 10


def _squared(bars: pd.DataFrame) -> pd.Series:
    return (bars["close"].diff().where(contiguous(bars.index, 1))) ** 2


def _log_vol(squared_mean: pd.Series) -> pd.Series:
    return np.log(np.sqrt(squared_mean)).replace([np.inf, -np.inf], np.nan)


def features(bars: pd.DataFrame) -> pd.DataFrame:
    """Log realized volatility over each window, and the half hour of the UTC day. Past and present bars only."""
    sq = _squared(bars)
    out = pd.DataFrame(index=bars.index)
    for w in WINDOWS:
        out[f"lv_{w}"] = _log_vol(sq.rolling(w, min_periods=int(MIN_SHARE * w)).mean())
    out["bucket"] = bars.index.hour * 2 + bars.index.minute // 30
    return out


def target(bars: pd.DataFrame, horizon: int) -> pd.Series:
    """Log realized volatility of the next `horizon` bars. Blank when a closure sits inside them. Uses the future."""
    sq = _squared(bars)
    return _log_vol(sq.rolling(horizon, min_periods=horizon).mean().shift(-horizon))


def forward_abs(bars: pd.DataFrame, horizon: int) -> pd.Series:
    """Mean absolute one-minute change over the next `horizon` bars, in dollars. Uses the future. Read-out only."""
    ab = bars["close"].diff().where(contiguous(bars.index, 1)).abs()
    return ab.rolling(horizon, min_periods=horizon).mean().shift(-horizon)


def season_table(bucket: pd.Series, y: pd.Series) -> pd.Series:
    """Average target per half hour of the day, from the training rows only."""
    return y.groupby(bucket).mean()


def design(feat: pd.DataFrame, season: pd.Series) -> pd.DataFrame:
    x = feat[[f"lv_{w}" for w in WINDOWS]].copy()
    x["season"] = feat["bucket"].map(season)
    x["const"] = 1.0
    return x


def fit(feat: pd.DataFrame, y: pd.Series) -> dict:
    """Fit on the rows where everything is known. Returns the seasonal table and the coefficients."""
    season = season_table(feat["bucket"], y)
    x = design(feat, season)
    ok = x.notna().all(axis=1) & y.notna()
    coef, *_ = np.linalg.lstsq(x[ok].to_numpy(), y[ok].to_numpy(), rcond=None)
    offset = float((y[ok] - feat.loc[ok, "lv_15"]).mean()), float((y[ok] - feat.loc[ok, "lv_60"]).mean())
    return {"season": season, "coef": pd.Series(coef, index=x.columns), "offset_15": offset[0], "offset_60": offset[1]}


def predict(model: dict, feat: pd.DataFrame) -> pd.DataFrame:
    """Columns: model, base15, base60. Blank where an input is blank."""
    x = design(feat, model["season"])
    return pd.DataFrame({"model": (x * model["coef"]).sum(axis=1, skipna=False).where(x.notna().all(axis=1)),
                         "base15": feat["lv_15"] + model["offset_15"], "base60": feat["lv_60"] + model["offset_60"]})


def day_level_t(diff: pd.Series) -> float:
    daily = diff.groupby(diff.index.floor("D")).mean().dropna()
    if len(daily) < 3 or daily.std(ddof=1) == 0:
        return float("nan")
    return float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily))))


def score(pred: pd.DataFrame, y: pd.Series, realized_abs: pd.Series) -> dict:
    """The three tests of the pass bar, on rows where everything is known."""
    ok = pred.notna().all(axis=1) & y.notna() & realized_abs.notna()
    p, y, ra = pred[ok], y[ok], realized_abs[ok]
    mse = {c: float(((y - p[c]) ** 2).mean()) for c in p}
    best = min(("base15", "base60"), key=mse.get)
    diff = ((y - p[best]) ** 2) - ((y - p["model"]) ** 2)       # positive: the model is closer
    r2 = 1 - mse["model"] / float(((y - y.mean()) ** 2).mean())
    groups = pd.qcut(p["model"], GROUPS, labels=False, duplicates="drop")
    means = ra.groupby(groups).mean()
    ratio = float(means.iloc[-1] / means.iloc[0])
    reversals = int((means.diff().dropna() < 0).sum())
    return {"rows": int(ok.sum()), "mse": mse, "best_baseline": best, "t_vs_baseline": day_level_t(diff), "r2": r2,
            "top_to_bottom": ratio, "reversals": reversals, "group_means": means.round(3).tolist(),
            "passed": bool(mse["model"] < mse[best] and day_level_t(diff) > T_BAR and r2 > R2_BAR
                           and ratio >= TOP_TO_BOTTOM and reversals <= 1)}
