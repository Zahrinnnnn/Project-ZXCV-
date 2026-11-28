"""S012: does trend or reversal have an edge on M5, M15, M30? Research period only. See docs/strategies/S012."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.horizons import resample_bars  # noqa: E402
from zxcv.research.persistence_edge import summarize, trend_trades  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

SIZES = (5, 15, 30)
SESSIONS = ["tokyo", "london", "london_ny_overlap", "new_york", "off_hours"]
COST = 0.47          # $ round trip, spec S012
MIN_TRADES, T_BAR = 1000, 3.3


def passes(r: dict) -> bool:
    return (r["trades"] >= MIN_TRADES and r["net"] > 0 and r["t_day"] > T_BAR
            and r["net_first_half"] > 0 and r["net_second_half"] > 0)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = load_bars(store, meta["id"], cfg, periods=("research",))
    split = m1.index[0] + (m1.index[-1] - m1.index[0]) / 2
    results, winners = {}, []
    print(f"research {m1.index[0]:%Y-%m-%d} to {m1.index[-1]:%Y-%m-%d}, cost ${COST}. gross = before cost, per trade, trend side")
    for minutes in SIZES:
        bars = resample_bars(m1, minutes)
        bars = bars.join(label_sessions(bars.index))
        for big in (False, True):
            trades = trend_trades(bars, minutes, big)
            print(f"\nM{minutes} {'big moves' if big else 'all bars'}")
            print(f"{'session':<20}{'trades':>7}{'gross':>8}{'trend net':>10}{'t':>7}{'rev net':>9}{'t':>7}")
            for session in SESSIONS:
                g = trades.loc[trades["session"] == session, "gross"]
                if len(g) < 50:
                    continue
                trend = summarize(g, COST, split)
                rev = summarize(-g, COST, split)
                for side, r in (("trend", trend), ("reversal", rev)):
                    key = f"M{minutes}|{'big' if big else 'all'}|{session}|{side}"
                    results[key] = {**r, "passes": passes(r)}
                    if passes(r):
                        winners.append(key)
                print(f"{session:<20}{trend['trades']:>7}{trend['gross']:>8.3f}{trend['net']:>10.3f}{trend['t_day']:>7.2f}"
                      f"{rev['net']:>9.3f}{rev['t_day']:>7.2f}")
    print(f"\ncells tried {len(results)}, passed {len(winners)}: {winners if winners else 'none'}")
    path = record("persistence_edge", frames={"m1": m1}, params={"cost": COST, "sizes": list(SIZES), "t_bar": T_BAR,
                  "min_trades": MIN_TRADES, "spec": "S012 v0.1"}, results={"cells": results, "passed": winners})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
