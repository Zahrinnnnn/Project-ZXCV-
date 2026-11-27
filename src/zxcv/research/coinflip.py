"""S009: volatility coin flip. Pieces shared by the study script. Research code, no orders are ever sent.

The V001 forecast is refitted each month on earlier bars only. Random sides come from fixed seeds.
See docs/strategies/S009_vol_coin_flip.md.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import bar_features
from zxcv.research.regimes import classify
from zxcv.research.rwstrategies import run_market
from zxcv.research.sessions import label_sessions
from zxcv.research.spread_gate import round_trip_cost, spread_state
from zxcv.research.volforecast import features, fit, predict, target
from zxcv.research.volstructures import DECISION_MINUTES

SEEDS = range(1, 21)
MIN_RATIO = 2.0
FORECAST_HORIZON = 10
MONTH_STARTS = pd.to_datetime(["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"], utc=True)
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")


def walk_forward_forecast(bars: pd.DataFrame, starts=MONTH_STARTS) -> pd.Series:
    """Per-minute volatility forecast for the next 10 bars. Each month uses a model fitted on bars before that month. Blank before the first."""
    feat = features(bars)
    out = pd.Series(np.nan, index=bars.index)
    ends = list(starts[1:]) + [bars.index.max() + pd.Timedelta(minutes=1)]
    for start, end in zip(starts, ends):
        train = bars[bars.index < start]
        model = fit(features(train), target(train, FORECAST_HORIZON))
        rows = (bars.index >= start) & (bars.index < end)
        out.loc[rows] = np.exp(predict(model, feat[rows])["model"])
    return out


def decision_inputs(bars: pd.DataFrame, point: float, forecast: pd.Series, starts=MONTH_STARTS) -> tuple[pd.Series, pd.Series, pd.Series]:
    """D (dollars), the eligibility mask and the session label for each bar."""
    feat = bar_features(bars, point)
    sess = label_sessions(bars.index)
    vol = classify(feat)["vol_state"]
    cost = round_trip_cost(bars["spread"].astype(float), point)
    d = forecast * np.sqrt(DECISION_MINUTES)
    ok = ((spread_state(feat["spread_points"]) == "normal") & ~sess["no_trade"] & vol.isin(["low", "normal", "high"])
          & (bars.index >= starts[0]) & (d >= MIN_RATIO * cost))
    return d, ok, sess["session"]


def coin_flip_trades(bars: pd.DataFrame, point: float, d: pd.Series, ok: pd.Series, rule: str, seeds=SEEDS) -> list[pd.DataFrame]:
    """One trade list per seed. The side of every decision is a fair coin."""
    return [run_market(bars, point, d, ok, pd.Series(np.random.default_rng(s).choice([-1, 1], size=len(bars)), index=bars.index), rule)
            for s in seeds]


def averaged(frames: list[pd.DataFrame], session: pd.Series) -> dict:
    """Net per trade as the mean over seeds, with a day-level t from the seed-averaged daily means, halves, session split and tails."""
    nets = np.array([f["pnl"].mean() for f in frames])
    daily = pd.concat([f.groupby("day")["pnl"].mean() for f in frames], axis=1).mean(axis=1)
    se = daily.std(ddof=1) / np.sqrt(len(daily))
    halves = {name: float(np.mean([f.loc[sel(f.index), "pnl"].mean() for f in frames]))
              for name, sel in (("feb_mar", lambda i: i < HALF_SPLIT), ("apr_jun", lambda i: i >= HALF_SPLIT))}
    wins = [f.loc[f["pnl"] > 0, "pnl"].mean() for f in frames]
    drawdown = [float((f["pnl"].cumsum().cummax() - f["pnl"].cumsum()).max()) for f in frames]
    by_session = {}
    for name in session.unique():
        vals = [f.loc[session.reindex(f.index).to_numpy() == name, "pnl"] for f in frames]
        by_session[name] = {"trades": float(np.mean([len(v) for v in vals])), "net": float(np.mean([v.mean() for v in vals]))}
    done = [f[f["how"] != "time"] for f in frames]
    return {"trades": float(np.mean([len(f) for f in frames])), "net": float(nets.mean()), "seed_min": float(nets.min()), "seed_max": float(nets.max()),
            "t": float(daily.mean() / se) if se > 0 else float("nan"), "ci95": [float(daily.mean() - 1.96 * se), float(daily.mean() + 1.96 * se)],
            "days": int(len(daily)), "halves": halves, "avg_win": float(np.mean(wins)), "drawdown": float(np.mean(drawdown)),
            "worst": float(np.mean([f["pnl"].min() for f in frames])),
            "target_before_stop": float(np.mean([(x["how"] == "tp").mean() for x in done])), "by_session": by_session}


def passes(res: dict, t_bar: float = 3.0, min_trades: int = 1_000, dd_limit: float = 20.0, worst_limit: float = 15.0) -> dict:
    """The S004 bar, item by item. All must be True."""
    return {"net_above_zero": res["net"] > 0, "t_above_bar": res["t"] > t_bar, "enough_trades": res["trades"] >= min_trades,
            "both_halves_positive": all(v > 0 for v in res["halves"].values()), "ci_excludes_zero": res["ci95"][0] > 0,
            "tails_ok": res["drawdown"] <= dd_limit * res["avg_win"] and -res["worst"] <= worst_limit * res["avg_win"]}
