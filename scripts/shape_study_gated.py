"""S001 v0.3 step 0 on the RESEARCH period only: reversal after a big 1-minute move, spread gate on.

Pass bar is fixed in docs/strategies/S001_short_term_reversal.md section 13. Validation and the locked
2026 period are not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.shape import HOLDS, T_BAR, gated_shape_table, passes_gate  # noqa: E402
from zxcv.research.spread_gate import SLIPPAGE_EXIT_POINTS, SLIPPAGE_POINTS  # noqa: E402

FLAT_POINTS = 41.0


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    own_cost = float(bars["spread"].median()) * point + (SLIPPAGE_POINTS + SLIPPAGE_EXIT_POINTS) * point
    flat_cost = FLAT_POINTS * point + (SLIPPAGE_POINTS + SLIPPAGE_EXIT_POINTS) * point
    results = {}
    for case, flat, cost in (("own spread", None, own_cost), ("flat 41 points", FLAT_POINTS, flat_cost)):
        table, _ = gated_shape_table(bars, point, flat_spread_points=flat)
        kept = passes_gate(table, cost)
        print()
        print(f"=== {case}: a tail bucket must reverse by more than ${cost:.2f} with t > {T_BAR} ===")
        for hold in HOLDS:
            part = table[table["hold"] == hold]
            print(f"hold {hold} min")
            print(part.drop(columns="hold").to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
        print("PASSED:")
        print(kept.to_string(index=False) if len(kept) else "NOT PASSED")
        results[case] = {"cost": cost, "passed": bool(len(kept)), "table": table.to_dict("records")}
    path = record("s001_v03_gated_shape", frames={"research": bars},
                  params={"dataset_id": meta["id"], "holds": HOLDS, "t_bar": T_BAR, "slippage_points": SLIPPAGE_POINTS},
                  results=results, notes="Pass bar is the first case only. The flat case is sensitivity.")
    print()
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
