"""S013: volatility-scaled momentum on M15 with 1:1.5 and 1:2. Research period only. See docs/strategies/S013."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.horizons import resample_bars  # noqa: E402
from zxcv.research.momentum_rr import BAR_MINUTES, simulate  # noqa: E402
from zxcv.research.persistence_edge import summarize  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

RATIOS = (1.5, 2.0)
COST, SEEDS = 0.47, 200      # $ round trip, spec S013
MIN_TRADES, T_BAR = 300, 2.4


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = load_bars(store, meta["id"], cfg, periods=("research",))
    bars = resample_bars(m1, BAR_MINUTES)
    bars = bars.join(label_sessions(bars.index))
    split = bars.index[0] + (bars.index[-1] - bars.index[0]) / 2
    print(f"M15 bars {len(bars)}, research {bars.index[0]:%Y-%m-%d} to {bars.index[-1]:%Y-%m-%d}, cost ${COST}")
    results = {}
    for rr in RATIOS:
        trades = simulate(bars, rr)
        s = summarize(trades["gross"], COST, split)
        random_net = [(simulate(bars, rr, np.random.default_rng(seed))["gross"] - COST).mean() for seed in range(SEEDS)]
        bar95 = float(np.percentile(random_net, 95))
        wins = float((trades["gross"] > 0).mean())
        reasons = trades["reason"].value_counts(normalize=True).to_dict()
        ok = (s["trades"] >= MIN_TRADES and s["net"] > 0 and s["t_day"] > T_BAR and s["net_first_half"] > 0
              and s["net_second_half"] > 0 and s["net"] > bar95)
        print(f"\n1:{rr}  trades {s['trades']}  gross {s['gross']:.3f}  net {s['net']:.3f}  t(day) {s['t_day']:.2f}  "
              f"halves {s['net_first_half']:.3f} / {s['net_second_half']:.3f}")
        print(f"      wins {wins:.0%}  exits { {k: f'{v:.0%}' for k, v in reasons.items()} }  "
              f"random-side net mean {np.mean(random_net):.3f}, 95th pct {bar95:.3f}  -> {'PASS' if ok else 'fail'}")
        per_session = {}
        for name, g in trades.groupby("session"):
            per_session[name] = {"trades": len(g), "gross": float(g["gross"].mean()), "net": float(g["gross"].mean() - COST)}
            print(f"      {name:<20}{len(g):>5} trades  gross {per_session[name]['gross']:>7.3f}  net {per_session[name]['net']:>7.3f}")
        results[f"1:{rr}"] = {**s, "win_rate": wins, "exits": reasons, "random_mean": float(np.mean(random_net)),
                              "random_p95": bar95, "passes": bool(ok), "per_session": per_session}
    path = record("momentum_rr", frames={"m1": m1}, params={"cost": COST, "seeds": SEEDS, "ratios": list(RATIOS),
                  "spec": "S013 v0.1"}, results=results)
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
