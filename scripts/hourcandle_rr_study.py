"""S010 v0.2 (1:2 risk to reward) step 0 on the RESEARCH period only (2026-01-01 to 2026-06-30). Bar: docs/strategies/S010_hourly_first_candle.md section 8.
Validation is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.hourcandle import HALF_SPLIT, MAX_HOLD, RR, Z_LEVELS, day_level_t, rr_placebo_p95, rr_trades  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost  # noqa: E402

MIN_TRADES, T_BAR = 1_000, 3.0


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    cost = float(round_trip_cost(float(bars["spread"].median()), point))
    print(f"dataset {meta['id']}, {bars.index.min():%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, cost ${cost:.2f}, RR 1:{RR:g}, max hold {MAX_HOLD} min")
    cells, passed = {}, {}
    for name, level in Z_LEVELS.items():
        f = rr_trades(bars, level, point, cost, "conservative")
        opt = rr_trades(bars, level, point, cost, "optimistic")
        if f.empty:
            print(f"{name}: no trades")
            passed[name] = False
            continue
        net, t, days = day_level_t(f, "net")
        h1, h2 = f.loc[f.index < HALF_SPLIT, "net"].mean(), f.loc[f.index >= HALF_SPLIT, "net"].mean()
        p95 = rr_placebo_p95(bars, level, point, cost)
        how = f["how"].value_counts(normalize=True).to_dict()
        checks = {"net_above_zero": net > 0, "t_above_bar": t > T_BAR, "enough_trades": len(f) >= MIN_TRADES,
                  "both_halves_positive": bool(h1 > 0 and h2 > 0), "above_placebo_p95": net > p95}
        passed[name] = all(checks.values())
        cells[name] = {"trades": len(f), "net": net, "t": t, "days": days, "half1": float(h1), "half2": float(h2), "placebo_p95": p95,
                       "optimistic_net": float(opt["net"].mean()), "ends": how, "checks": {k: bool(v) for k, v in checks.items()}}
        print(f"{name:<6}: trades {len(f)}, net {net:+.3f} (optimistic {opt['net'].mean():+.3f}), t {t:+.2f}, halves {h1:+.3f}/{h2:+.3f}, "
              f"placebo p95 {p95:+.3f}, ends tp {how.get('tp', 0):.0%} sl {how.get('sl', 0):.0%} time {how.get('time', 0):.0%}, pass {passed[name]}")
    verdict = "PASSED step 0" if any(passed.values()) else "REJECTED at step 0"
    print(f"\n{verdict}")
    path = record("s010_v02_rr_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "cost": cost, "levels": Z_LEVELS, "rr": RR, "max_hold": MAX_HOLD},
                  results={"verdict": verdict, "cells": cells})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
