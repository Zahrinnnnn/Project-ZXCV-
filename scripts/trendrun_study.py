"""S011 step 0 (A: ride, B: straddle) on the RESEARCH period only (2026-01-01 to 2026-06-30). Bar: docs/strategies/S011_trend_run.md section 4.
Validation is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost  # noqa: E402
from zxcv.research.trendrun import HALF_SPLIT, day_level_t, placebo_p95_a, run_a, run_b, triggers_a, walk_forward_d  # noqa: E402

MIN_TRADES, T_BAR = 300, 3.0


def summarise(name: str, f, extra_checks: dict) -> tuple[dict, bool]:
    net, t, days = day_level_t(f)
    h1, h2 = f.loc[f.index < HALF_SPLIT, "net"].mean(), f.loc[f.index >= HALF_SPLIT, "net"].mean()
    ends = f["how"].value_counts(normalize=True).to_dict()
    wins = f["net"] > 0
    checks = {"net_above_zero": net > 0, "t_above_bar": t > T_BAR, "enough_trades": len(f) >= MIN_TRADES,
              "both_halves_positive": bool(h1 > 0 and h2 > 0), **extra_checks(net)}
    top5 = f["net"].nlargest(5).sum() / max(f["net"].abs().sum(), 1e-9)
    print(f"{name}: trades {len(f)}, net {net:+.3f}, t {t:+.2f} over {days} days, halves {h1:+.3f}/{h2:+.3f}, wins {wins.mean():.0%}, "
          f"avg win {f.loc[wins, 'net'].mean():+.2f}, avg loss {f.loc[~wins, 'net'].mean():+.2f}, top 5 trades {top5:.0%} of all |net|, "
          f"ends {', '.join(f'{k} {v:.0%}' for k, v in ends.items())}")
    return {"trades": len(f), "net": net, "t": t, "days": days, "half1": float(h1), "half2": float(h2), "win_rate": float(wins.mean()),
            "ends": ends, "checks": {k: bool(v) for k, v in checks.items()}}, all(checks.values())


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    cost = float(round_trip_cost(float(bars["spread"].median()), point))
    print(f"dataset {meta['id']}, {bars.index.min():%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, cost ${cost:.2f}")
    results, passed = {}, {}

    trig = triggers_a(bars)
    fa = run_a(bars, point, cost, trig)
    p95 = placebo_p95_a(bars, point, cost, trig)
    results["A"], passed["A"] = summarise("A ride", fa, lambda net: {"above_placebo_p95": net > p95})
    results["A"]["placebo_p95"] = p95
    print(f"  triggers {len(trig)}, placebo p95 {p95:+.3f}")
    rev = run_a(bars, point, cost, trig, -trig["side"].to_numpy())
    print(f"  reversed side (printed only): net {rev['net'].mean():+.3f}")

    d = walk_forward_d(bars)
    fb, both = run_b(bars, point, cost, d)
    results["B"], passed["B"] = summarise("B straddle", fb, lambda net: {})
    results["B"]["both_touched"] = both
    fc, _ = run_b(bars, point, cost, d, constant_d=float(np.nanmedian(d)))
    results["B"]["constant_d_net"] = float(fc["net"].mean())
    print(f"  median D ${np.nanmedian(d):.2f}, both levels in one bar {both}, same structure with constant D (printed only): "
          f"{len(fc)} trades, net {fc['net'].mean():+.3f}")

    verdict = "PASSED step 0" if any(passed.values()) else "REJECTED at step 0"
    print(f"\n{verdict}  (A {'pass' if passed['A'] else 'reject'}, B {'pass' if passed['B'] else 'reject'})")
    path = record("s011_trend_run_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "cost": cost}, results={"verdict": verdict, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
