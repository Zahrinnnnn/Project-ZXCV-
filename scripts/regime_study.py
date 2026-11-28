"""S017: intraday regime detectors (HMM and slope test), fit on 2025, tested on 2026. See docs/strategies/S017."""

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
from zxcv.research.horizons import resample_bars  # noqa: E402
from zxcv.research.persistence_edge import summarize  # noqa: E402
from zxcv.research.regime_models import (fit_hmm, fit_markov_switching, hourly_outcomes, label_hmm,  # noqa: E402
                                         label_markov_switching, label_slope, mean_run_bars, standardized_returns)

DATASET = 4
PERIODS = {"2025": (date(2025, 1, 1), date(2025, 12, 31)), "2026": (date(2026, 1, 1), date(2026, 11, 27))}
MIN_SAMPLES, T_BAR, MIN_RUN = 300, 2.3, 4          # spec S017


def day_t(values: pd.Series) -> float:
    daily = values.groupby(values.index.tz_convert("UTC").normalize()).sum()   # day total, as in the other studies
    return float(daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily)))) if len(daily) > 2 else float("nan")


def judge(rows: pd.DataFrame, labels: pd.Series, period: tuple[date, date]) -> dict:
    lo, hi = pd.Timestamp(period[0], tz="UTC"), pd.Timestamp(period[1], tz="UTC") + pd.Timedelta(days=1)
    split = lo + (hi - lo) / 2
    rows = rows[(rows.index >= lo) & (rows.index < hi)]
    sign = rows["label"].map({"bullish": 1.0, "bearish": -1.0})
    out = {"samples": rows["label"].value_counts().to_dict()}
    for name in ("bullish", "bearish", "ranging"):
        g = rows[rows["label"] == name]
        out[name] = {"n": len(g), "mean_fwd_bp": float(g["fwd_bp"].mean()), "efficiency": float(g["efficiency"].mean())}
        if name != "ranging":
            edge = g["fwd_bp"] * sign[g.index]
            out[name].update(edge_bp=float(edge.mean()), t_day=day_t(edge),
                             first_half=float(edge[edge.index < split].mean()), second_half=float(edge[edge.index >= split].mean()))
    directional = rows[rows["label"] != "ranging"]
    edge = directional["fwd_bp"] * sign[directional.index]
    out["pooled"] = {"edge_bp": float(edge.mean()), "t_day": day_t(edge)} if len(edge) else {}
    eff_day = rows.assign(kind=np.where(rows["label"] == "ranging", "ranging", "directional"), day=rows.index.normalize()) \
        .groupby(["day", "kind"])["efficiency"].mean().unstack()
    diff = (eff_day["directional"] - eff_day["ranging"]).dropna()
    out["ranging_less_efficient"] = {"diff": float(diff.mean()), "t_day": float(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))))}
    runs = mean_run_bars(labels[(labels.index >= lo) & (labels.index < hi)])
    out["mean_run_bars"] = {k: float(v) for k, v in runs.items()}
    ok = (all(out[n]["n"] >= MIN_SAMPLES for n in ("bullish", "bearish", "ranging")) and out["pooled"].get("edge_bp", -1) > 0
          and out["pooled"].get("t_day", 0) > T_BAR
          and all(out[n]["first_half"] > 0 and out[n]["second_half"] > 0 for n in ("bullish", "bearish"))
          and out["ranging_less_efficient"]["diff"] > 0 and out["ranging_less_efficient"]["t_day"] > T_BAR
          and all(v >= MIN_RUN for v in runs.values()))
    out["passes_bars_1_to_5"] = bool(ok)
    return out


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        m1 = load_range(store, DATASET, cfg, PERIODS["2025"][0], PERIODS["2026"][1])
    close = resample_bars(m1, 15)["close"]
    fit_part = close[close.index < pd.Timestamp("2026-01-01", tz="UTC")]
    z = standardized_returns(fit_part).dropna().to_numpy()
    params = fit_hmm(z)
    print(f"M15 bars {len(close)}. HMM fit on {len(z)} standardised 2025 returns")
    for i, name in enumerate(("bearish", "ranging", "bullish")):
        print(f"  {name:<8} mean {params['mean'][i]:+.3f}  sd {np.sqrt(params['var'][i]):.3f}  stay {params['trans'][i, i]:.3f}")

    ms_params = fit_markov_switching(pd.Series(z))
    print("statsmodels Markov switching fit:", {k: round(float(v), 3) for k, v in ms_params.items() if k.startswith(("const", "sigma2"))})
    models = {"H hidden Markov": label_hmm(close, params), "T slope test": label_slope(close),
              "S statsmodels Markov switching": label_markov_switching(close, ms_params)}
    redo = {"H": lambda c: label_hmm(c, params), "T": label_slope, "S": lambda c: label_markov_switching(c, ms_params)}
    cut = close.index[len(close) * 3 // 4]
    results = {}
    for name, labels in models.items():
        prefix_same = labels[labels.index <= cut].fillna("-").equals(
            redo[name[0]](close[close.index <= cut]).fillna("-"))
        rows = hourly_outcomes(close, labels)
        results[name] = {"no_lookahead": bool(prefix_same)}
        print(f"\n=== Model {name}  (future-data check: {'ok' if prefix_same else 'FAILED'})")
        for period, dates in PERIODS.items():
            r = judge(rows, labels, dates)
            decides = not (not name.startswith("T") and period == "2025")
            r["decides"] = decides
            results[name][period] = r
            print(f"  {period}{'' if decides else ' (in-sample, not decisive)'}: samples {r['samples']}")
            for n in ("bullish", "bearish"):
                x = r[n]
                print(f"    {n:<8} fwd {x['mean_fwd_bp']:+6.2f} bp  edge {x['edge_bp']:+5.2f} bp  t {x['t_day']:+5.2f}  "
                      f"halves {x['first_half']:+5.2f} / {x['second_half']:+5.2f}")
            print(f"    ranging  fwd {r['ranging']['mean_fwd_bp']:+6.2f} bp  efficiency {r['ranging']['efficiency']:.3f} vs "
                  f"bull {r['bullish']['efficiency']:.3f} bear {r['bearish']['efficiency']:.3f}  "
                  f"(directional minus ranging {r['ranging_less_efficient']['diff']:+.3f}, t {r['ranging_less_efficient']['t_day']:+.2f})")
            print(f"    pooled edge {r['pooled'].get('edge_bp', float('nan')):+5.2f} bp, t {r['pooled'].get('t_day', float('nan')):+5.2f}; "
                  f"mean run (bars) { {k: round(v, 1) for k, v in r['mean_run_bars'].items()} }  "
                  f"-> {'meets bars 1 to 5' if r['passes_bars_1_to_5'] else 'fails'}")
        overall = (results[name]["no_lookahead"] and results[name]["2026"]["passes_bars_1_to_5"]
                   and (not name.startswith("T") or results[name]["2025"]["passes_bars_1_to_5"]))
        results[name]["passes"] = bool(overall)
        print(f"  -> {'PASS' if overall else 'REJECTED'}")
    path = record("regime_models", frames={"m1": m1}, params={"spec": "S017 v0.1", "dataset": DATASET, "hmm": {
        "mean": params["mean"].tolist(), "var": params["var"].tolist(), "trans": params["trans"].tolist()},
        "min_samples": MIN_SAMPLES, "t_bar": T_BAR, "min_run": MIN_RUN}, results=results)
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
