"""S003 step 0 on the RESEARCH period only: continuation after a large 5-minute move, all sessions.

Pass bar is fixed in docs/strategies/S003_session_momentum.md section 11. Validation (2026-07-01 onward)
is not loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.breakout import (  # noqa: E402
    day_level_t, eligible, pick_trades, placebo_random_direction, placebo_random_times)
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.momentum import (  # noqa: E402
    HOLDS, MIN_TRADES, MOVE_MINUTES, SESSION_MIN_TRADES, T_BAR, Z_BAR, signal)
from zxcv.research.sessions import label_sessions  # noqa: E402
from zxcv.research.shape import forward_change  # noqa: E402
from zxcv.research.spread_gate import SLIPPAGE_EXIT_POINTS, SLIPPAGE_POINTS, round_trip_cost, spread_gate  # noqa: E402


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

    cost_bar = round_trip_cost(float(bars["spread"].median()), point)
    direction = signal(bars)
    session = label_sessions(bars.index)["session"]
    print(f"dataset {meta['id']}, research bars {len(bars)}, signals {int((direction != 0).sum())}")
    print(f"bar: continuation above ${cost_bar:.2f} with t > {T_BAR}, net of adaptive cost above 0, "
          f"at least {MIN_TRADES} trades, above both placebos (95th percentile)")
    results, passed = {}, []
    for hold in HOLDS:
        ok = eligible(bars, point, hold, adaptive=True)
        cost = spread_gate(bars, point, hold, adaptive=True)["cost"]
        trades = pick_trades(direction, ok, hold)
        change = forward_change(bars, hold).reindex(trades.index)
        frame = pd.DataFrame({"day": trades.index.floor("D"), "signed": trades.to_numpy() * change.to_numpy(),
                              "cost": cost.reindex(trades.index).to_numpy(),
                              "session": session.reindex(trades.index).to_numpy()}, index=trades.index).dropna()
        mean, t, days = day_level_t(frame)
        avg_cost = float(frame["cost"].mean())
        net_mean, net_t, _ = day_level_t(frame.assign(signed=frame["signed"] - frame["cost"]))
        _, p_dir = placebo_random_direction(frame)
        buy_share = float((trades > 0).mean()) if len(trades) else 0.0
        _, p_time = placebo_random_times(forward_change(bars, hold), ok, len(frame), buy_share)
        ok_pass = (len(frame) >= MIN_TRADES and mean > cost_bar and t > T_BAR and net_mean > 0
                   and mean > p_dir and mean > p_time)
        passed.append(ok_pass)
        print(f"hold {hold:>2} min: trades {len(frame):>6}, days {days}, continuation {mean:+.3f}, t {t:+.2f}, "
              f"avg adaptive cost {avg_cost:.3f}, net {net_mean:+.3f} (t {net_t:+.2f}), "
              f"placebo95 direction {p_dir:+.3f}, random times {p_time:+.3f} -> {'PASS' if ok_pass else 'fail'}")
        by_session = {}
        for name, part in frame.groupby("session"):
            row = {"trades": len(part), "continuation": float(part["signed"].mean()), "cost": float(part["cost"].mean())}
            row["below_own_cost"] = bool(row["trades"] >= SESSION_MIN_TRADES and row["continuation"] < row["cost"])
            by_session[name] = row
            print(f"      {name:<18} trades {row['trades']:>5}, continuation {row['continuation']:+.3f}, "
                  f"cost {row['cost']:.3f}{'  <- below own cost' if row['below_own_cost'] else ''}")
        results[f"hold_{hold}"] = {"trades": len(frame), "days": days, "continuation": mean, "t": t,
                                   "avg_cost": avg_cost, "net": net_mean, "net_t": net_t,
                                   "placebo95_random_direction": p_dir, "placebo95_random_times": p_time,
                                   "passed": ok_pass, "by_session": by_session}
    verdict = "PASSED at some hold" if any(passed) else "NOT PASSED: S003 is rejected at step 0."
    print()
    print(verdict)
    path = record("s003_momentum_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "holds": HOLDS, "move_minutes": MOVE_MINUTES, "z_bar": Z_BAR,
                          "t_bar": T_BAR, "min_trades": MIN_TRADES, "cost_bar": cost_bar,
                          "slippage_points": SLIPPAGE_POINTS, "exit_slippage_points": SLIPPAGE_EXIT_POINTS},
                  results={"passed": any(passed), **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
