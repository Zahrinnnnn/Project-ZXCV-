"""S010 step 0 on the RESEARCH period only (2026-01-01 to 2026-06-30). Bar: docs/strategies/S010_hourly_first_candle.md section 5.
Validation is not loaded. It is for the user to ask for if this passes."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.hourcandle import HALF_SPLIT, HOLDS, Z_LEVELS, day_level_t, hour_trades, placebo_p95  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost  # noqa: E402

MIN_TRADES, T_BAR = 1_000, 3.0


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    cost = float(round_trip_cost(float(bars["spread"].median()), meta["point"]))
    print(f"dataset {meta['id']}, {bars.index.min():%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, cost ${cost:.2f}")
    cells, verdicts = {}, {}
    for name, level in Z_LEVELS.items():
        for hold in HOLDS:
            f = hour_trades(bars, level, hold)
            if f.empty:
                print(f"{name} hold {hold}: no trades")
                verdicts[f"{name}_{hold}"] = False
                continue
            f["net"] = f["gross"] - cost
            gross, _, _ = day_level_t(f, "gross")
            net, t, days = day_level_t(f, "net")
            h1, h2 = f.loc[f.index < HALF_SPLIT, "net"].mean(), f.loc[f.index >= HALF_SPLIT, "net"].mean()
            p95 = placebo_p95(f)
            checks = {"net_above_zero": net > 0, "t_above_bar": t > T_BAR, "enough_trades": len(f) >= MIN_TRADES,
                      "both_halves_positive": bool(h1 > 0 and h2 > 0), "above_placebo_p95": gross > p95}
            verdicts[f"{name}_{hold}"] = all(checks.values())
            cells[f"{name}_{hold}"] = {"trades": len(f), "gross": gross, "net": net, "t": t, "days": days, "half1": float(h1), "half2": float(h2),
                                       "placebo_p95": p95, "reversal_net": -gross - cost, "checks": {k: bool(v) for k, v in checks.items()}}
            print(f"{name:<6} hold {hold:>2}: trades {len(f):>5}, gross {gross:+.3f}, net {net:+.3f}, t {t:+.2f}, halves {h1:+.3f}/{h2:+.3f}, "
                  f"placebo p95 {p95:+.3f}, reversal net {-gross - cost:+.3f}, pass {verdicts[f'{name}_{hold}']}")
    # report only, never selected: hours and sessions for medium, hold 10
    f = hour_trades(bars, Z_LEVELS["medium"], 10)
    f["net"] = f["gross"] - cost
    print("\nmedium, hold 10, by UTC hour (report only):")
    by_hour = f.groupby("hour")["net"].agg(["count", "mean"])
    print(by_hour.round(3).to_string())
    f["session"] = label_sessions(bars.index)["session"].reindex(f.index).to_numpy()
    by_sess = f.groupby("session")["net"].agg(["count", "mean"])
    print("\nby session:\n" + by_sess.round(3).to_string())
    verdict = "PASSED step 0" if any(verdicts.values()) else "REJECTED at step 0"
    print(f"\n{verdict}")
    path = record("s010_hourly_first_candle_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "cost": cost, "levels": Z_LEVELS, "holds": list(HOLDS)},
                  results={"verdict": verdict, "cells": cells, "by_hour": by_hour["mean"].round(4).to_dict(),
                           "by_session": by_sess["mean"].round(4).to_dict()})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
