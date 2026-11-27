"""S001 step 0 on the RESEARCH period only: reversal after a big 1-minute move, before any cost.

Validation and the locked 2026 period are not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.shape import (  # noqa: E402
    BUCKETS, HOLDS, MAX_SPREAD_TO_ATR, T_BAR, eligible, move_z, passes_gate, research_edges, shape_table)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]

    cuts = [len(bars) // 3, 2 * len(bars) // 3]
    leaks = find_lookahead(lambda b: move_z(b, point).to_frame("z"), bars, cuts)
    print(f"future-data test on z at cuts {cuts}: {'PASS' if not leaks else leaks}")
    if leaks:
        return 1

    ok, z = eligible(bars, point), move_z(bars, point)
    edges = research_edges(z, ok)
    table = shape_table(bars, point, edges)
    spread_price = float(bars["spread"].median()) * point
    print(f"dataset {meta['id']}, research bars {len(bars)}, eligible {int(ok.sum())} "
          f"({ok.mean():.0%}), spread filter <= {MAX_SPREAD_TO_ATR}, median spread ${spread_price:.2f}")
    print("reversal = average price change signed against the move, in dollars per ounce, before costs\n")
    for hold in HOLDS:
        part = table[table["hold"] == hold]
        print(f"hold {hold} min")
        print(part.drop(columns="hold").to_string(index=False, float_format=lambda v: f"{v:+.3f}"))
        print()
    kept = passes_gate(table, spread_price)
    print(f"gate: a tail bucket must reverse by more than ${spread_price:.2f} with t > {T_BAR}")
    print("PASSED:\n" + kept.to_string(index=False) if len(kept) else "NOT PASSED: S001 is rejected at step 0.")
    path = record("s001_shape_study", frames={"research": bars},
                  params={"dataset_id": meta["id"], "holds": HOLDS, "buckets": BUCKETS,
                          "edges": [float(e) for e in edges], "max_spread_to_atr": MAX_SPREAD_TO_ATR,
                          "t_bar": T_BAR, "spread_price": spread_price},
                  results={"gate_passed": bool(len(kept)), "table": table.to_dict("records")})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
