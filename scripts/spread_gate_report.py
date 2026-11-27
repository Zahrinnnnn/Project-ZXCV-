"""How often does the spread gate open? Research and validation periods only. No strategy, no profit claim.

Gate settings are fixed in research/spread_gate.py. Two cost cases: the bar's own spread, and a flat 41 points
(the November 2026 level)."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.spread_gate import MIN_RATIO, SLIPPAGE_CAP_MULTIPLE, SLIPPAGE_EXIT_POINTS, SLIPPAGE_POINTS, round_trip_cost, spread_gate  # noqa: E402

HOLDS = (3, 5, 10)
FLAT_POINTS = 41.0


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = {p: load_bars(store, meta["id"], cfg, (p,)) for p in ("research", "validation")}
    point = meta["point"]
    pd.set_option("display.width", 200)
    print(f"gate: expected move >= {MIN_RATIO} x round-trip cost, spread state normal. "
          f"Slippage {SLIPPAGE_POINTS} points in, {SLIPPAGE_EXIT_POINTS} points out.")
    print("\nMove needed to open the gate (dollars per ounce):")
    for points in (18, 26, 41, 43):
        print(f"  spread {points} points: cost {round_trip_cost(points, point):.2f}, "
              f"move needed {MIN_RATIO * round_trip_cost(points, point):.2f}")
    results = {}
    for period, bars in m1.items():
        session = pd.Series(label_sessions(bars.index)["session"].to_numpy(), index=bars.index)
        rows = []
        for hold in HOLDS:
            for case, flat, adaptive in (("own spread", None, False), (f"flat {FLAT_POINTS:.0f}", FLAT_POINTS, False),
                                         ("own, adaptive slip", None, True), (f"flat {FLAT_POINTS:.0f}, adaptive slip", FLAT_POINTS, True)):
                gate = spread_gate(bars, point, hold, flat_spread_points=flat, adaptive=adaptive)
                valid = gate["ratio"].notna()
                share = gate["allow"].groupby(session).mean() * 100
                rows.append({"hold_min": hold, "case": case, "open_pct": 100 * gate["allow"].sum() / max(valid.sum(), 1),
                             **{f"open_pct_{s}": v for s, v in share.round(1).items()}})
        table = pd.DataFrame(rows).round(1)
        results[period] = table.to_dict("records")
        print(f"\n{period}: share of bars where the gate is open (%)\n{table.to_string(index=False)}")
    path = record("spread_gate", frames=m1, results=results,
                  params={"dataset_id": meta["id"], "min_ratio": MIN_RATIO, "slippage_points": SLIPPAGE_POINTS, "exit_slippage_points": SLIPPAGE_EXIT_POINTS,
                          "flat_points": FLAT_POINTS, "holds": HOLDS, "slippage_cap_multiple": SLIPPAGE_CAP_MULTIPLE},
                  notes="Gate open share only. Says nothing about profit. Slippage is a guess. Expected move is one sd, root-time scaled.")
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
