"""S015: OU mean reversion, signal on M15, entry on M5, hold 1 hour or 1:1.5. Research period only. See docs/strategies/S015."""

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
from zxcv.research.ou_reversion import ou_fit, simulate  # noqa: E402
from zxcv.research.persistence_edge import summarize  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

VERSIONS = {"A hold 1 hour": None, "B stop 1 ATR, target 1.5 ATR, 1 hour cap": 1.5}
Z_MIN = 1.5                                            # spec S015 v0.2 (v0.1 used 2.0 and gave 65 and 86 trades)
COST, SEEDS, MIN_TRADES, T_BAR = 0.47, 200, 300, 2.5   # spec S015 v0.2


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = load_bars(store, meta["id"], cfg, periods=("research",))
    m15, m5 = resample_bars(m1, 15), resample_bars(m1, 5)
    m15, m5 = (b.join(label_sessions(b.index)) for b in (m15, m5))
    fit = ou_fit(m15["close"])
    split = m15.index[0] + (m15.index[-1] - m15.index[0]) / 2
    stretched = (fit["z"].abs() >= Z_MIN).mean()
    print(f"M15 bars {len(m15)}, M5 bars {len(m5)}, research {m1.index[0]:%Y-%m-%d} to {m1.index[-1]:%Y-%m-%d}, cost ${COST}")
    print(f"OU fit: median half-life {fit['half_life'].median():.1f} bars, |z| of {Z_MIN} or more on {stretched:.1%} of bars")
    results = {}
    for name, rr in VERSIONS.items():
        trades = simulate(m15, m5, rr, fit=fit, z_min=Z_MIN)
        if len(trades) < 3:
            print(f"\n{name}: {len(trades)} trades, not enough")
            results[name] = {"trades": len(trades), "passes": False}
            continue
        s = summarize(trades["gross"], COST, split)
        random_net = [(simulate(m15, m5, rr, np.random.default_rng(seed), fit=fit, z_min=Z_MIN)["gross"] - COST).mean()
                      for seed in range(SEEDS)]
        p95 = float(np.percentile(random_net, 95))
        wins = float((trades["gross"] > 0).mean())
        reasons = trades["reason"].value_counts(normalize=True).to_dict()
        ok = (s["trades"] >= MIN_TRADES and s["net"] > 0 and s["t_day"] > T_BAR and s["net_first_half"] > 0
              and s["net_second_half"] > 0 and s["net"] > p95)
        verdict = "PASS" if ok else ("not enough trades" if s["trades"] < MIN_TRADES else "fail")
        print(f"\n{name}: trades {s['trades']}  gross {s['gross']:.3f}  net {s['net']:.3f}  t(day) {s['t_day']:.2f}  "
              f"halves {s['net_first_half']:.3f} / {s['net_second_half']:.3f}")
        print(f"      wins {wins:.0%}  exits { {k: f'{v:.0%}' for k, v in reasons.items()} }  "
              f"random-side net mean {np.mean(random_net):.3f}, 95th pct {p95:.3f}  -> {verdict}")
        per_session = {}
        for session, g in trades.groupby("session"):
            per_session[session] = {"trades": len(g), "gross": float(g["gross"].mean())}
            print(f"      {session:<20}{len(g):>5} trades  gross {g['gross'].mean():>7.3f}")
        results[name] = {**s, "win_rate": wins, "exits": reasons, "random_mean": float(np.mean(random_net)),
                         "random_p95": p95, "passes": bool(ok), "per_session": per_session}
    path = record("ou_reversion_v02", frames={"m1": m1}, params={"cost": COST, "seeds": SEEDS, "spec": "S015 v0.2", "z_min": Z_MIN, "t_bar": T_BAR},
                  results=results)
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
