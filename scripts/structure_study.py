"""S004 step 0 on the RESEARCH period only: volatility-driven order structures A (breakout) and B (fade).

Pass bar is fixed in docs/strategies/S004_volatility_structures.md sections 10 and 11. Test span is 2026-02-01 to
2026-06-30. The V001 forecast is refitted at the start of each month on earlier bars only. Validation is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.breakout import day_level_t  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.features import bar_features  # noqa: E402
from zxcv.research.regimes import classify  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost, spread_state  # noqa: E402
from zxcv.research.volforecast import features, fit, predict, target  # noqa: E402
from zxcv.research.volstructures import DECISION_MINUTES, run  # noqa: E402

T_BAR = 3.0
MIN_TRADES = 1_000
MIN_RATIO = 2.0
MONTH_STARTS = pd.to_datetime(["2026-02-01", "2026-03-01", "2026-04-01", "2026-05-01", "2026-06-01"], utc=True)
HALF_SPLIT = pd.Timestamp("2026-04-01", tz="UTC")
DD_LIMIT, WORST_LIMIT = 20.0, 15.0
SESSION_NAMES = ["tokyo", "london", "london_ny_overlap", "new_york", "off_hours"]


def walk_forward_forecast(bars: pd.DataFrame) -> pd.DataFrame:
    """Per-minute volatility forecast for the next 10 bars, from a model refitted each month on earlier bars only.
    Columns: model (V001) and plain (the 60-bar volatility, rescaled by the same earlier fit). Blank before February."""
    feat = features(bars)
    out = pd.DataFrame(index=bars.index, columns=["model", "plain"], dtype=float)
    ends = list(MONTH_STARTS[1:]) + [bars.index.max() + pd.Timedelta(minutes=1)]
    for start, end in zip(MONTH_STARTS, ends):
        train = bars[bars.index < start]                    # target is computed inside the training bars, so it never reaches past them
        model = fit(features(train), target(train, 10))
        rows = (bars.index >= start) & (bars.index < end)
        pred = predict(model, feat[rows])
        out.loc[rows, "model"] = np.exp(pred["model"])
        out.loc[rows, "plain"] = np.exp(pred["base60"])
    return out


def summarize(trades: pd.DataFrame, session: pd.Series) -> dict:
    pnl = trades["pnl"]
    wins, losses = pnl[pnl > 0], pnl[pnl <= 0]
    mean, t, days = day_level_t(trades.rename(columns={"pnl": "signed"}))
    cum = pnl.cumsum()
    drawdown = float((cum.cummax() - cum).max()) if len(pnl) else float("nan")
    halves = {}
    for name, part in (("feb_mar", pnl[pnl.index < HALF_SPLIT]), ("apr_jun", pnl[pnl.index >= HALF_SPLIT])):
        halves[name] = float(part.mean()) if len(part) else float("nan")
    sess = trades.assign(session=session.reindex(trades.index).to_numpy()).groupby("session")["pnl"].agg(["size", "mean"])
    return {"trades": len(pnl), "placed": trades.attrs.get("placed", 0), "win_rate": float((pnl > 0).mean()) if len(pnl) else float("nan"),
            "avg_win": float(wins.mean()) if len(wins) else float("nan"), "avg_loss": float(losses.mean()) if len(losses) else float("nan"),
            "net": mean, "t": t, "days": days, "drawdown": drawdown, "worst": float(pnl.min()) if len(pnl) else float("nan"),
            "halves": halves, "by_session": {k: {"trades": int(v["size"]), "net": float(v["mean"])} for k, v in sess.iterrows()}}


def passes(res: dict) -> bool:
    avg_win = res["avg_win"]
    return bool(res["trades"] >= MIN_TRADES and res["net"] > 0 and res["t"] > T_BAR
                and all(v > 0 for v in res["halves"].values())
                and res["drawdown"] <= DD_LIMIT * avg_win and -res["worst"] <= WORST_LIMIT * avg_win)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    forecast = walk_forward_forecast(bars)
    feat = bar_features(bars, point)
    sess = label_sessions(bars.index)
    vol = classify(feat)["vol_state"]
    base_ok = ((spread_state(feat["spread_points"]) == "normal") & ~sess["no_trade"]
               & vol.isin(["low", "normal", "high"]) & (bars.index >= MONTH_STARTS[0]))
    cost = round_trip_cost(bars["spread"].astype(float), point)
    session = sess["session"]
    print(f"dataset {meta['id']}, research bars {len(bars)}, test span {MONTH_STARTS[0]:%Y-%m-%d} to {bars.index.max():%Y-%m-%d}")
    print(f"bar (conservative rule): net per trade > 0, day-level t > {T_BAR}, >= {MIN_TRADES} trades, positive in both halves, "
          f"drawdown <= {DD_LIMIT:g} x avg win, worst trade <= {WORST_LIMIT:g} x avg win")
    results, verdicts = {}, {}
    for structure, label in (("A", "A breakout straddle"), ("B", "B limit fade")):
        for source in ("model", "plain"):
            d = forecast[source] * np.sqrt(DECISION_MINUTES)
            ok = base_ok & (d >= MIN_RATIO * cost)
            for rule in ("conservative", "optimistic"):
                trades = run(bars, point, d, ok, structure, rule)
                res = summarize(trades, session)
                key = f"{structure}_{source}_{rule}"
                results[key] = res
                print(f"\n{label}, D from {'V001 forecast' if source == 'model' else 'plain 60-min volatility'}, {rule} rule")
                print(f"  placed {res['placed']}, filled {res['trades']} ({100 * res['trades'] / max(res['placed'], 1):.0f}%), win rate {100 * res['win_rate']:.0f}%, "
                      f"avg win {res['avg_win']:+.2f}, avg loss {res['avg_loss']:+.2f}, net per trade {res['net']:+.3f} (t {res['t']:+.2f}, {res['days']} days)")
                print(f"  halves net: Feb-Mar {res['halves']['feb_mar']:+.3f}, Apr-Jun {res['halves']['apr_jun']:+.3f}; "
                      f"max drawdown {res['drawdown']:.1f}, worst trade {res['worst']:.1f}")
                if rule == "conservative" and source == "model":
                    for name in SESSION_NAMES:
                        row = res["by_session"].get(name)
                        if row:
                            print(f"    {name:<18} trades {row['trades']:>5}, net {row['net']:+.3f}")
            verdicts[f"{structure}_{source}"] = {"conservative": passes(results[f"{structure}_{source}_conservative"]),
                                                 "optimistic": passes(results[f"{structure}_{source}_optimistic"])}
    print()
    for structure in ("A", "B"):
        model, plain = results[f"{structure}_model_conservative"], results[f"{structure}_plain_conservative"]
        cons, opt = verdicts[f"{structure}_model"]["conservative"], verdicts[f"{structure}_model"]["optimistic"]
        forecast_adds = model["net"] > plain["net"]
        if cons and forecast_adds:
            verdict = "PASSED step 0"
        elif opt and not cons:
            verdict = "NOT RESOLVED (passes only under the optimistic rule, needs tick data)"
        else:
            verdict = "REJECTED at step 0"
        print(f"{structure}: conservative pass {cons}, optimistic pass {opt}, forecast beats plain {forecast_adds} -> {verdict}")
        results[f"{structure}_verdict"] = verdict
    path = record("s004_volatility_structures_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "t_bar": T_BAR, "min_trades": MIN_TRADES, "min_ratio": MIN_RATIO,
                          "test_start": str(MONTH_STARTS[0].date())},
                  results=results)
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
