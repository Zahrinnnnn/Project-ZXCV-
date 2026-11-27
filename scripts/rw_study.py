"""S007 on the RESEARCH period only: R1 random-side benchmark, R2 variance-ratio trader, R3 break-even accuracy.

Pass bar is fixed in docs/strategies/S007_random_walk_strategies.md section 6. Validation is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from structure_study import MIN_RATIO, MONTH_STARTS, T_BAR, summarize, walk_forward_forecast  # noqa: E402
from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.features import bar_features  # noqa: E402
from zxcv.research.regimes import classify  # noqa: E402
from zxcv.research.rwstrategies import VR_HIGH, VR_LOW, r2_sides, run_market, variance_ratio  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost, spread_state  # noqa: E402
from zxcv.research.volstructures import DECISION_MINUTES  # noqa: E402

SEEDS = range(1, 21)
MIN_TRADES = 1_000


def hit_rate(trades: pd.DataFrame) -> float:
    """Share of trades that reached the target before the stop, among those that reached either."""
    done = trades[trades["how"] != "time"]
    return float((done["how"] == "tp").mean()) if len(done) else float("nan")


def line(name: str, res: dict, trades: pd.DataFrame) -> None:
    print(f"{name}: trades {res['trades']}, net {res['net']:+.3f} (t {res['t']:+.2f}), win {100 * res['win_rate']:.0f}%, "
          f"target-before-stop {100 * hit_rate(trades):.1f}%, halves {res['halves']['feb_mar']:+.3f} / {res['halves']['apr_jun']:+.3f}")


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
    cost = round_trip_cost(bars["spread"].astype(float), point)
    d = forecast["model"] * np.sqrt(DECISION_MINUTES)
    ok = ((spread_state(feat["spread_points"]) == "normal") & ~sess["no_trade"] & vol.isin(["low", "normal", "high"])
          & (bars.index >= MONTH_STARTS[0]) & (d >= MIN_RATIO * cost))
    session = sess["session"]
    avg_cost = float(round_trip_cost(float(bars["spread"].median()), point))
    print(f"dataset {meta['id']}, research bars {len(bars)}, test span {MONTH_STARTS[0]:%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, cost ${avg_cost:.2f}")
    results = {}

    print("\nR1 benchmark: random side at every eligible decision, 20 seeds")
    rng_time = np.random.default_rng(0)
    for rule in ("conservative", "optimistic"):
        nets, trades_n, hits = [], [], []
        for seed in SEEDS:
            sides = pd.Series(np.random.default_rng(seed).choice([-1, 1], size=len(bars)), index=bars.index)
            tr = run_market(bars, point, d, ok, sides, rule)
            nets.append(float(tr["pnl"].mean())); trades_n.append(len(tr)); hits.append(hit_rate(tr))
        nets = np.array(nets)
        results[f"R1_{rule}"] = {"mean_net": float(nets.mean()), "p95_net": float(np.quantile(nets, 0.95)), "min_net": float(nets.min()),
                                 "max_net": float(nets.max()), "trades_per_seed": float(np.mean(trades_n)), "hit_rate": float(np.nanmean(hits))}
        r = results[f"R1_{rule}"]
        print(f"  {rule}: net per trade mean {r['mean_net']:+.3f}, 95th percentile {r['p95_net']:+.3f}, range {r['min_net']:+.3f} to {r['max_net']:+.3f}, "
              f"about {r['trades_per_seed']:.0f} trades, target-before-stop {100 * r['hit_rate']:.1f}%")

    print(f"\nR2 deviation trader: VR below {VR_LOW} fade, above {VR_HIGH} follow (variance ratio at 5 minutes, 360 bars)")
    sides = r2_sides(bars)
    vr = variance_ratio(bars)
    share = vr[ok].dropna()
    print(f"  at eligible decisions VR below {VR_LOW}: {100 * (share < VR_LOW).mean():.0f}%, above {VR_HIGH}: {100 * (share > VR_HIGH).mean():.0f}%")
    verdict_trades = {}
    for rule in ("conservative", "optimistic"):
        for name, mask in (("all", sides != 0), ("fade", vr < VR_LOW), ("follow", vr > VR_HIGH)):
            tr = run_market(bars, point, d, ok, sides.where(mask, 0), rule)
            res = summarize(tr.assign(), session)
            res["placed"] = len(tr)
            results[f"R2_{name}_{rule}"] = res
            verdict_trades[(name, rule)] = tr
            line(f"  {name:<6} {rule:<12}", res, tr)
    # diagnostic added after the first run: random side at the same times R2 trades (R1 uses all eligible times, a different mix)
    active = sides != 0
    matched = np.array([float(run_market(bars, point, d, ok, pd.Series(np.where(active, np.random.default_rng(s).choice([-1, 1], size=len(bars)), 0), index=bars.index),
                                         "conservative")["pnl"].mean()) for s in SEEDS])
    results["R2_matched_placebo"] = {"mean_net": float(matched.mean()), "p95_net": float(np.quantile(matched, 0.95)), "min_net": float(matched.min()), "max_net": float(matched.max())}
    print(f"  matched placebo (random side at R2's decision times, 20 seeds): mean {matched.mean():+.3f}, 95th percentile {np.quantile(matched, 0.95):+.3f}, range {matched.min():+.3f} to {matched.max():+.3f}")
    res = results["R2_all_conservative"]
    r1_p95 = results["R1_conservative"]["p95_net"]
    checks = {"net_above_zero": res["net"] > 0, "t_above_bar": res["t"] > T_BAR, "enough_trades": res["trades"] >= MIN_TRADES,
              "both_halves_positive": all(v > 0 for v in res["halves"].values()), "above_R1_p95": res["net"] > r1_p95}
    passed = all(checks.values())
    print(f"\nR2 pass bar (all, conservative): {checks}")
    print(f"R2 -> {'PASSED step 0' if passed else 'REJECTED at step 0'}")
    for name in ("fade", "follow"):
        r = results[f"R2_{name}_conservative"]
        print(f"  by session ({name}, conservative):", {k: (v["trades"], round(v["net"], 3)) for k, v in r["by_session"].items()})

    print("\nR3 break-even hit rate (target = stop = D, cost $%.2f): rows are tenths of the forecast D at eligible decisions" % avg_cost)
    dec = d[ok & (bars.index.minute % DECISION_MINUTES == 0)].dropna()
    groups = pd.qcut(dec, 10, labels=False, duplicates="drop")
    table = []
    for g, part in dec.groupby(groups):
        need = 0.5 + avg_cost / (2 * part.mean())
        table.append({"decile": int(g) + 1, "mean_D": float(part.mean()), "needed_hit_rate": float(need)})
        print(f"  tenth {int(g) + 1:>2}: D ${part.mean():.2f}, needs {100 * need:.1f}% of calls right")
    results["R3"] = table
    r2 = verdict_trades[("all", "conservative")]
    print(f"  realized target-before-stop: R1 {100 * results['R1_conservative']['hit_rate']:.1f}%, R2 {100 * hit_rate(r2):.1f}%")

    path = record("s007_random_walk_strategies", frames={"research": bars},
                  params={"dataset_id": meta["id"], "vr_low": VR_LOW, "vr_high": VR_HIGH, "seeds": len(list(SEEDS)), "t_bar": T_BAR, "min_trades": MIN_TRADES},
                  results={"R2_passed": passed, "R2_checks": {k: bool(v) for k, v in checks.items()}, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
