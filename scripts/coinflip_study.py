"""S009 step 0 on the RESEARCH period only (2026-02-01 to 2026-06-30). Bar: docs/strategies/S009_vol_coin_flip.md section 4.
Validation is not loaded. It is for the user to ask for if this passes."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.coinflip import MONTH_STARTS, SEEDS, averaged, coin_flip_trades, decision_inputs, passes, walk_forward_forecast  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.spread_gate import round_trip_cost  # noqa: E402

SESSIONS = ["tokyo", "london", "london_ny_overlap", "new_york", "off_hours"]


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    cost = float(round_trip_cost(float(bars["spread"].median()), point))
    d, ok, session = decision_inputs(bars, point, walk_forward_forecast(bars))
    print(f"dataset {meta['id']}, test span {MONTH_STARTS[0]:%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, cost ${cost:.2f}, {len(list(SEEDS))} seeds, "
          f"eligible decision bars {int((ok & (bars.index.minute % 10 == 0)).sum())}, median D ${d[ok].median():.2f}")
    results = {}
    for rule in ("conservative", "optimistic"):
        res = averaged(coin_flip_trades(bars, point, d, ok, rule), session)
        results[rule] = res
        print(f"\n{rule}: trades {res['trades']:.0f}, net {res['net']:+.3f} per trade (seeds {res['seed_min']:+.3f} to {res['seed_max']:+.3f}), "
              f"t {res['t']:+.2f} over {res['days']} days, 95% CI {res['ci95'][0]:+.3f} to {res['ci95'][1]:+.3f}")
        print(f"  halves Feb-Mar {res['halves']['feb_mar']:+.3f} / Apr-Jun {res['halves']['apr_jun']:+.3f}, avg win {res['avg_win']:.2f}, "
              f"drawdown {res['drawdown']:.0f}, worst {res['worst']:.1f}, target before stop {100 * res['target_before_stop']:.1f}%")
        for name in SESSIONS:
            row = res["by_session"].get(name)
            if row:
                print(f"    {name:<18} trades {row['trades']:>6.0f}, net {row['net']:+.3f}")
    checks = passes(results["conservative"])
    print(f"\nbar (conservative): {checks}")
    verdict = "PASSED step 0" if all(checks.values()) else "REJECTED at step 0"
    print(verdict)
    path = record("s009_vol_coin_flip_step0", frames={"research": bars},
                  params={"dataset_id": meta["id"], "seeds": len(list(SEEDS)), "cost": cost, "test_start": str(MONTH_STARTS[0].date())},
                  results={"verdict": verdict, "checks": {k: bool(v) for k, v in checks.items()}, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
