"""S014: intraday momentum on H1 bars, 4-hour hold. Research period; validation only for a passer. See docs/strategies/S014."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from session_behavior import load_h1  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.intraday_momentum import COST_BP, net_units, sides, trade_table  # noqa: E402
from zxcv.research.persistence_edge import summarize  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

LOOKBACKS = (4, 12, 24)
RESEARCH = ("2018-04-02", "2022-12-31")      # periods as S008
VALIDATION = ("2023-01-01", "2025-12-31")
SECOND_LOOK = ("2026-01-01", "2026-11-26")
YEAR_2025 = ("2025-01-01", "2025-12-31")   # inside validation, looked at on the user's request, reported only
SEEDS, MIN_TRADES, T_BAR = 200, 1000, 2.4


def in_period(frame, period):
    start, end = (pd.Timestamp(d, tz="UTC") for d in period)
    return frame[(frame.index >= start) & (frame.index < end + pd.Timedelta(days=1))]


def evaluate(bars, table, period, lookback, always_long=False):
    """Net result per trade in units, plus gross and net in basis points, for the trades of one period."""
    part = in_period(table, period)
    side = np.ones(len(part)) if always_long else sides(bars, part, lookback)
    net = net_units(part, side)
    gross_bp = float((side * part["r"]).mean() * 1e4)
    split = part.index[0] + (part.index[-1] - part.index[0]) / 2
    return {**summarize(net, 0.0, split), "gross_bp": gross_bp, "net_bp": gross_bp - COST_BP}, part, side


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        bars = load_h1(store, cfg.broker_timezone)
    bars = bars.join(label_sessions(bars.index))
    table = trade_table(bars)
    print(f"H1 bars {len(bars)}, trades over all years {len(table)}, cost {COST_BP} bp round trip")
    results, passed = {}, []
    long_stats, _, _ = evaluate(bars, table, RESEARCH, 0, always_long=True)
    print(f"research {RESEARCH[0]} to {RESEARCH[1]}. always long: {long_stats['trades']} trades, gross {long_stats['gross_bp']:.2f} bp, "
          f"net {long_stats['net_bp']:.2f} bp, net {long_stats['net']:.4f} units")
    for lookback in LOOKBACKS:
        s, part, side = evaluate(bars, table, RESEARCH, lookback)
        rng = np.random.default_rng(0)
        placebo = [net_units(part, rng.choice((-1.0, 1.0), len(part))).mean() for _ in range(SEEDS)]
        p95 = float(np.percentile(placebo, 95))
        ok = (s["trades"] >= MIN_TRADES and s["net"] > 0 and s["t_day"] > T_BAR and s["net_first_half"] > 0
              and s["net_second_half"] > 0 and s["net"] > long_stats["net"] and s["net"] > p95)
        by_year = {int(y): float(net_units(g, sides(bars, g, lookback), COST_BP).mean())
                   for y, g in part.groupby(part.index.year)}
        print(f"\nL={lookback:>2}  trades {s['trades']}  gross {s['gross_bp']:.2f} bp  net {s['net_bp']:.2f} bp  net units {s['net']:.4f}  "
              f"t(day) {s['t_day']:.2f}  halves {s['net_first_half']:.4f} / {s['net_second_half']:.4f}")
        print(f"       placebo 95th {p95:.4f}, always-long {long_stats['net']:.4f} -> {'PASS' if ok else 'fail'}")
        print("       by year (net units): " + ", ".join(f"{y} {v:.3f}" for y, v in by_year.items()))
        results[f"L{lookback}"] = {**s, "placebo_p95": p95, "passes": bool(ok), "by_year": by_year}
        if ok:
            passed.append(lookback)
    print(f"\nlookbacks passed on research: {passed if passed else 'none'}")
    if passed:
        for lookback in passed:
            v, _, _ = evaluate(bars, table, VALIDATION, lookback)
            vl, _, _ = evaluate(bars, table, VALIDATION, 0, always_long=True)
            print(f"validation L={lookback}: trades {v['trades']} net {v['net_bp']:.2f} bp (always long {vl['net_bp']:.2f}), "
                  f"halves {v['net_first_half']:.4f} / {v['net_second_half']:.4f}")
            results[f"L{lookback}_validation"] = v
    for label, period in (("2025", YEAR_2025), ("2026", SECOND_LOOK)):
        print(f"\n{label} only ({period[0]} to {period[1]}), reported only, not a pass test. Cost {COST_BP} bp")
        base, _, _ = evaluate(bars, table, period, 0, always_long=True)
        print(f"always long: {base['trades']} trades, gross {base['gross_bp']:.2f} bp, net {base['net_bp']:.2f} bp")
        results[f"always_long_{label}"] = base
        for lookback in LOOKBACKS:
            r, part, side = evaluate(bars, table, period, lookback)
            rng = np.random.default_rng(0)
            p95 = float(np.percentile([net_units(part, rng.choice((-1.0, 1.0), len(part))).mean() for _ in range(SEEDS)], 95))
            print(f"L={lookback:>2}  trades {r['trades']}  gross {r['gross_bp']:.2f} bp  net {r['net_bp']:.2f} bp  "
                  f"t(day) {r['t_day']:.2f}  halves {r['net_first_half']:.4f} / {r['net_second_half']:.4f}  "
                  f"net units {r['net']:.4f} (placebo 95th {p95:.4f})")
            results[f"L{lookback}_{label}"] = {**r, "placebo_p95": p95}
    path = record("intraday_momentum", frames={"h1": bars[["open", "high", "low", "close"]]},
                  params={"lookbacks": list(LOOKBACKS), "cost_bp": COST_BP, "seeds": SEEDS, "spec": "S014 v0.1",
                          "research": RESEARCH, "validation": VALIDATION}, results={**results, "always_long": long_stats})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
