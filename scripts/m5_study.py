"""S006 step 0 on the RESEARCH period only: continuation and reversal after a large M5 move, holds of 15, 30, 60 minutes.

Pass bar is fixed in docs/strategies/S006_m5_move_followthrough.md section 4. Validation is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.breakout import day_level_t, placebo_random_times  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.m5follow import (  # noqa: E402
    HALF_SPLIT, HOLDS, MIN_TRADES, T_BAR, Z_BAR, build_m5, eligible, forward_change, pick_trades, signal)
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost, spread_state  # noqa: E402


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    m5 = build_m5(m1)
    cuts = [len(m5) // 3, 2 * len(m5) // 3]
    leaks = find_lookahead(lambda b: signal(b).to_frame("s"), m5, cuts)
    print(f"future-data test on the signal at cuts {cuts}: {'PASS' if not leaks else leaks}")
    if leaks:
        return 1

    cost = round_trip_cost(float(m1["spread"].median()), point)
    abnormal = (spread_state(m1["spread"].astype(float)) == "abnormal").resample("5min").max().reindex(m5.index).fillna(True).astype(bool)
    direction = signal(m5)
    session = label_sessions(m5.index)["session"]
    print(f"dataset {meta['id']}, M5 bars {len(m5)} (from {len(m1)} M1), signals {int((direction != 0).sum())}, round-trip cost ${cost:.2f}")
    print(f"bar: net per trade > 0, net day-level t > {T_BAR}, >= {MIN_TRADES} trades, positive in both halves, gross above the "
          f"random-times placebo 95th percentile; a cell also needs the next hold's net > 0 (same direction)")
    results, cells = {}, {}
    for hold in HOLDS:
        ok = eligible(m5, abnormal, hold)
        change = forward_change(m5, hold)
        for name, sign in (("continuation", 1), ("reversal", -1)):
            trades = pick_trades(direction * sign, ok, hold)
            gross = trades.to_numpy() * change.reindex(trades.index).to_numpy()
            frame = pd.DataFrame({"day": trades.index.floor("D"), "signed": gross, "session": session.reindex(trades.index).to_numpy()},
                                 index=trades.index).dropna()
            mean, t, days = day_level_t(frame)
            net, net_t, _ = day_level_t(frame.assign(signed=frame["signed"] - cost))
            halves = {k: float(v["signed"].mean() - cost) if len(v) else float("nan")
                      for k, v in (("jan_mar", frame[frame.index < HALF_SPLIT]), ("apr_jun", frame[frame.index >= HALF_SPLIT]))}
            buy_share = float((trades > 0).mean()) if len(trades) else 0.0
            drift, p95 = placebo_random_times(change, ok, len(frame), buy_share)
            cell = bool(len(frame) >= MIN_TRADES and net > 0 and net_t > T_BAR and all(v > 0 for v in halves.values()) and mean > p95)
            cells[(name, hold)] = {"cell": cell, "net": net}
            print(f"{name:<12} hold {hold * 5:>2} min: trades {len(frame):>5}, days {days}, gross {mean:+.3f} (t {t:+.2f}), "
                  f"net {net:+.3f} (t {net_t:+.2f}), halves {halves['jan_mar']:+.3f} / {halves['apr_jun']:+.3f}, "
                  f"placebo mean {drift:+.3f} p95 {p95:+.3f} -> {'cell pass' if cell else 'fail'}")
            by_session = {k: {"trades": len(v), "gross": float(v["signed"].mean())} for k, v in frame.groupby("session")}
            for k, v in by_session.items():
                print(f"      {k:<18} trades {v['trades']:>4}, gross {v['gross']:+.3f}")
            results[f"{name}_{hold}"] = {"trades": len(frame), "days": days, "gross": mean, "gross_t": t, "net": net, "net_t": net_t,
                                         "halves": halves, "placebo_mean": drift, "placebo_p95": p95, "cell_pass": cell, "by_session": by_session}
    final = False
    for (name, hold), c in cells.items():
        neighbours = [cells[(name, h)]["net"] for h in HOLDS if abs(HOLDS.index(h) - HOLDS.index(hold)) == 1]
        if c["cell"] and any(n > 0 for n in neighbours):
            final = True
            print(f"PASS: {name} at {hold * 5} minutes")
    print()
    print("PASSED at some cell" if final else "NOT PASSED: S006 is rejected at step 0.")
    path = record("s006_m5_followthrough_step0", frames={"research": m1},
                  params={"dataset_id": meta["id"], "z_bar": Z_BAR, "holds_m5_bars": HOLDS, "t_bar": T_BAR, "min_trades": MIN_TRADES, "cost": cost},
                  results={"passed": final, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
