"""V001 volatility forecast. Step 1: research period, fit to 2026-03-31, score 2026-04-01 to 2026-06-30.
Step 2 (validation) runs only if step 1 passes at every horizon. Pass bar: docs/strategies/V001_volatility_forecast.md."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.volforecast import (  # noqa: E402
    HORIZONS, R2_BAR, T_BAR, TOP_TO_BOTTOM, features, fit, forward_abs, predict, score, target)

TRAIN_END = pd.Timestamp("2026-04-01", tz="UTC")
COST = 0.47


def evaluate(train_bars, test_bars, label):
    """Fit on train_bars, score on test_bars, for every horizon."""
    out = {}
    feat_tr, feat_te = features(train_bars), features(test_bars)
    for h in HORIZONS:
        model = fit(feat_tr, target(train_bars, h))
        pred = predict(model, feat_te)
        res = score(pred, target(test_bars, h), forward_abs(test_bars, h))
        res["coef"] = model["coef"].round(3).to_dict()
        out[f"h{h}"] = res
        mse = res["mse"]
        print(f"{label} H={h:>2}: rows {res['rows']}, mse model {mse['model']:.3f} vs base15 {mse['base15']:.3f} / base60 {mse['base60']:.3f}, "
              f"t vs best baseline {res['t_vs_baseline']:+.2f}, R2 {res['r2']:.3f}, top/bottom group {res['top_to_bottom']:.1f}x, "
              f"reversals {res['reversals']} -> {'PASS' if res['passed'] else 'fail'}")
        print(f"      realized mean absolute 1-minute move by predicted decile ($): {res['group_means']}")
        print(f"      coefficients {res['coef']}")
    return out


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        research = load_bars(store, meta["id"], cfg, ("research",))
    leaks = find_lookahead(lambda b: features(b)[["lv_5", "lv_15", "lv_60", "lv_240"]], research,
                           [len(research) // 3, 2 * len(research) // 3])
    print(f"future-data test on the features: {'PASS' if not leaks else leaks}")
    if leaks:
        return 1
    train, test = research[research.index < TRAIN_END], research[research.index >= TRAIN_END]
    print(f"bar: model beats the better baseline (t > {T_BAR}), R2 > {R2_BAR}, top/bottom decile >= {TOP_TO_BOTTOM}x, at every horizon")
    print(f"train {len(train)} bars to {train.index.max():%Y-%m-%d}, test {len(test)} bars {test.index.min():%Y-%m-%d} to {test.index.max():%Y-%m-%d}")
    step1 = evaluate(train, test, "research test")
    results = {"step1": step1}
    passed1 = all(v["passed"] for v in step1.values())
    if passed1:
        print("\nstep 1 passed at every horizon. Step 2: fit on all research, score once on validation.")
        with Storage(cfg.db_path) as store:
            validation = load_bars(store, meta["id"], cfg, ("validation",))
        step2 = evaluate(research, validation, "validation")
        results["step2"] = step2
    else:
        print("\nstep 1 NOT passed at every horizon: V001 is rejected. Validation was not loaded.")
    path = record("v001_volatility_forecast", frames={"research": research},
                  params={"dataset_id": meta["id"], "horizons": HORIZONS, "train_end": str(TRAIN_END.date()),
                          "t_bar": T_BAR, "r2_bar": R2_BAR, "top_to_bottom": TOP_TO_BOTTOM},
                  results={"step1_passed": passed1, **results})
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
