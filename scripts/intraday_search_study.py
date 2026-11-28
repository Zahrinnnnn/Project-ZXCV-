"""S016: intraday search, 1-hour hold or 1:1.5. Search on 2025, test the picks once on 2026. See docs/strategies/S016."""

import sys
from datetime import date
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_range  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.intraday_search import hour_entries, m15_atr, prior_day_signals, range_breaks, simulate  # noqa: E402
from zxcv.research.persistence_edge import summarize  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

DATASET = 4                                                     # M1 from 2025-01-02, collected 2026-11-28
SEARCH = (date(2025, 1, 1), date(2025, 12, 31))
TEST = (date(2026, 1, 1), date(2026, 11, 27))
EXITS = {"A hold 1h": None, "B 1:1.5": 1.5}
COST, SEEDS = 0.47, 200
SCREEN = {"trades": 150, "t": 3.0, "finalists": 5, "look_only": 3}   # spec S016
TEST_BAR = {"trades": 150, "t": 2.3}


def signals(m1: pd.DataFrame) -> dict[str, pd.Series]:
    """Follow-side entries for every family. F1 values are broker hours, the side is learned on 2025."""
    london = ("Europe/London", 8 * 60, 30)
    new_york = ("America/New_York", 8 * 60 + 20, 30)
    out = {"F2 London open range": range_breaks(m1, london, ("Europe/London", 8 * 60 + 30, 120)),
           "F2 New York open range": range_breaks(m1, new_york, ("America/New_York", 8 * 60 + 50, 120)),
           "F3 Asian range at London": range_breaks(m1, ("Asia/Tokyo", 9 * 60, 360), ("Europe/London", 8 * 60, 240))}
    out = {f"{k} {kind}": v * sign for k, v in out.items() for kind, sign in (("follow", 1), ("fade", -1))}
    breaks, sweeps = prior_day_signals(m1)
    out["F4 prior-day break"], out["F4 prior-day sweep"] = breaks, sweeps
    return out


def score(trades: pd.DataFrame, period: tuple[date, date]) -> dict:
    lo, hi = pd.Timestamp(period[0], tz="UTC"), pd.Timestamp(period[1], tz="UTC") + pd.Timedelta(days=1)
    t = trades[(trades.index >= lo) & (trades.index < hi)]
    if len(t) < 3:
        return {"trades": len(t), "net": float("nan"), "t_day": float("nan")}
    s = summarize(t["gross"], COST, lo + (hi - lo) / 2)
    return {**s, "win_rate": float((t["gross"] > 0).mean()), "exits": t["reason"].value_counts(normalize=True).round(3).to_dict()}


def in_period(series: pd.Series, period: tuple[date, date]) -> pd.Series:
    lo, hi = pd.Timestamp(period[0], tz="UTC"), pd.Timestamp(period[1], tz="UTC") + pd.Timedelta(days=1)
    return series[(series.index >= lo) & (series.index < hi)]


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        m1 = load_range(store, DATASET, cfg, SEARCH[0], TEST[1])
    m1 = m1.join(label_sessions(m1.index))
    atr = m15_atr(m1)
    print(f"M1 bars {len(m1)}, {m1.index[0]:%Y-%m-%d} to {m1.index[-1]:%Y-%m-%d}, cost ${COST}")

    candidates = {}                                   # name -> (entries with sides, exit rr)
    hours = hour_entries(m1)
    for hour in range(24):
        base = pd.Series(1, index=hours.index[hours.to_numpy() == hour])
        mean_long = simulate(m1, in_period(base, SEARCH), None, atr)["gross"].mean()
        side = -1 if mean_long < 0 else 1             # spec: side learned from the 2025 exit-A mean
        for exit_name, rr in EXITS.items():
            candidates[f"F1 hour {hour:02d} {'long' if side > 0 else 'short'} | {exit_name}"] = (base * side, rr)
    for name, entries in signals(m1).items():
        for exit_name, rr in EXITS.items():
            candidates[f"{name} | {exit_name}"] = (entries, rr)
    print(f"tries: {len(candidates)}")

    search = {}
    for name, (entries, rr) in candidates.items():
        search[name] = score(simulate(m1, entries, rr, atr), SEARCH)
    passed = [n for n, s in search.items() if s["trades"] >= SCREEN["trades"] and s["net"] > 0 and s["t_day"] > SCREEN["t"]
              and s["net_first_half"] > 0 and s["net_second_half"] > 0]
    ranked = sorted(search, key=lambda n: -np.nan_to_num(search[n]["t_day"], nan=-99))
    print("\n2025 search, top 12 by t (net per trade after cost):")
    for n in ranked[:12]:
        s = search[n]
        print(f"  {n:<50} trades {s['trades']:>4}  net {s['net']:>6.2f}  t {s['t_day']:>5.2f}  "
              f"halves {s.get('net_first_half', np.nan):>5.2f} / {s.get('net_second_half', np.nan):>5.2f}")
    look_only = not passed
    finalists = sorted(passed, key=lambda n: -search[n]["t_day"])[:SCREEN["finalists"]] or ranked[:SCREEN["look_only"]]
    print(f"\npassed the 2025 screen: {len(passed)}. {'Look only, cannot pass:' if look_only else 'Finalists:'} {finalists}")

    test = {}
    rng_seeds = range(SEEDS)
    for name in finalists:
        entries, rr = candidates[name]
        s = score(simulate(m1, entries, rr, atr), TEST)
        sample = in_period(entries, TEST)
        random_net = [(simulate(m1, pd.Series(np.random.default_rng(seed).choice([-1, 1], len(sample)), index=sample.index),
                                rr, atr)["gross"] - COST).mean() for seed in rng_seeds]
        p95 = float(np.percentile(random_net, 95))
        ok = (not look_only and s["trades"] >= TEST_BAR["trades"] and s["net"] > 0 and s["t_day"] > TEST_BAR["t"]
              and s["net_first_half"] > 0 and s["net_second_half"] > 0 and s["net"] > p95)
        test[name] = {**s, "random_mean": float(np.mean(random_net)), "random_p95": p95, "passes": bool(ok)}
        print(f"\n2026 {name}: trades {s['trades']}  gross {s['gross']:.2f}  net {s['net']:.2f}  t {s['t_day']:.2f}  "
              f"halves {s['net_first_half']:.2f} / {s['net_second_half']:.2f}  wins {s['win_rate']:.0%}  exits {s['exits']}")
        print(f"      random-side mean {np.mean(random_net):.2f}, 95th pct {p95:.2f}  -> {'PASS' if ok else 'no pass'}")

    path = record("intraday_search", frames={"m1": m1},
                  params={"spec": "S016 v0.1", "dataset": DATASET, "search": [str(d) for d in SEARCH], "test": [str(d) for d in TEST],
                          "cost": COST, "seeds": SEEDS, "screen": SCREEN, "test_bar": TEST_BAR, "tries": len(candidates)},
                  results={"search": search, "passed_screen": passed, "look_only": look_only, "test": test})
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
