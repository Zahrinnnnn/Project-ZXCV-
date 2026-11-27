"""S002 step 0 on the RESEARCH period only: continuation after a break out of a quiet range, before cost.

Pass bar is fixed in docs/strategies/S002_compression_breakout.md section 11. Validation and the locked
2026 period are not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.breakout import (  # noqa: E402
    COMPRESSION_QUANTILE, HOLDS, LOOKBACK, MIN_TRADES, T_BAR, continuation, day_level_t, eligible,
    pick_trades, placebo_random_direction, placebo_random_times, signal)
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.shape import forward_change  # noqa: E402
from zxcv.research.spread_gate import SLIPPAGE_EXIT_POINTS, SLIPPAGE_POINTS  # noqa: E402


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    cuts = [len(bars) // 3, 2 * len(bars) // 3]
    leaks = find_lookahead(lambda b: signal(b).to_frame("s"), bars, cuts)
    print(f"future-data test on the signal at cuts {cuts}: {'PASS' if not leaks else leaks}")
    if leaks:
        return 1

    cost = float(bars["spread"].median()) * point + (SLIPPAGE_POINTS + SLIPPAGE_EXIT_POINTS) * point
    direction = signal(bars)
    print(f"dataset {meta['id']}, research bars {len(bars)}, breakout signals {int((direction != 0).sum())}")
    print(f"bar: continuation above ${cost:.2f} with t > {T_BAR} and at least {MIN_TRADES} trades, "
          f"and above both placebos (95th percentile)")
    print()
    results, passed = {}, []
    for hold in HOLDS:
        ok = eligible(bars, point, hold)
        trades = pick_trades(direction, ok, hold)
        frame = continuation(bars, trades, hold)
        mean, t, days = day_level_t(frame)
        _, p_dir = placebo_random_direction(frame)
        buy_share = float((trades > 0).mean()) if len(trades) else 0.0
        _, p_time = placebo_random_times(forward_change(bars, hold), ok, len(frame), buy_share)
        ok_pass = (len(frame) >= MIN_TRADES and mean > cost and t > T_BAR and mean > p_dir and mean > p_time)
        passed.append(ok_pass)
        print(f"hold {hold:>2} min: trades {len(frame):>6}, days {days}, continuation {mean:+.3f}, t {t:+.2f}, "
              f"placebo95 direction {p_dir:+.3f}, random times {p_time:+.3f} -> {'PASS' if ok_pass else 'fail'}")
        results[f"hold_{hold}"] = {"trades": len(frame), "days": days, "continuation": mean, "t": t,
                                   "placebo95_random_direction": p_dir, "placebo95_random_times": p_time,
                                   "passed": ok_pass}
    verdict = "PASSED at some hold" if any(passed) else "NOT PASSED: S002 is rejected at step 0."
    print()
    print(verdict)
    path = record("s002_breakout_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "holds": HOLDS, "lookback": LOOKBACK,
                          "compression_quantile": COMPRESSION_QUANTILE, "t_bar": T_BAR, "min_trades": MIN_TRADES,
                          "cost_bar": cost, "slippage_points": SLIPPAGE_POINTS},
                  results={"passed": any(passed), **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
