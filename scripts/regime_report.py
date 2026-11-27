"""Sessions and baseline regimes on the real research and validation data.

Checks that regime labels use no future data, that a label means something (what the NEXT
60 bars did, per label, in both periods), and how long labels last. The final-test period
is never loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import ROOT, load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.features import bar_features  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.regimes import average_run_minutes, classify, forward_outcomes  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

VOL_ORDER = ["low", "normal", "high", "abnormal"]
TREND_ORDER = ["ranging", "mixed", "trending"]


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research", "validation"))
    point = meta["point"]
    features = bar_features(bars, point)

    def regimes_from_bars(frame):
        return classify(bar_features(frame, point))

    cuts = [len(bars) // 3, len(bars) * 2 // 3]
    problems = find_lookahead(regimes_from_bars, bars, cuts)
    print(f"regime future-data test at cuts {cuts}: {'PASS' if not problems else f'FAIL {problems}'}")

    labels = classify(features)
    outcomes = forward_outcomes(features)
    sessions = label_sessions(bars.index)
    table = pd.concat([features[["atr_pct_14", "spread_to_atr"]], labels, outcomes, sessions], axis=1)

    research_end = pd.Timestamp(cfg.research_end, tz="UTC") + pd.Timedelta(days=1)
    periods = {"research": table[table.index < research_end], "validation": table[table.index >= research_end]}
    pd.set_option("display.width", 200)

    for name, part in periods.items():
        print(f"\n===== {name}: {len(part)} bars =====")
        print("share of time by regime state (%):")
        print((100 * part["vol_state"].value_counts(normalize=True)).reindex(["unknown", *VOL_ORDER]).round(1).to_string())
        known = part[part["vol_state"] != "unknown"]
        by_vol = known.groupby("vol_state")["next_rv_60"].median().reindex(VOL_ORDER)
        print("\nmedian volatility over the NEXT 60 bars, by vol_state:")
        print((by_vol * 1e4).round(2).to_string(), " (x 0.01%)")
        ordered = by_vol.is_monotonic_increasing
        print(f"-> low < normal < high < abnormal: {'YES' if ordered else 'NO'}")
        by_trend = known.groupby("trend_state")["next_efficiency_60"].median().reindex(TREND_ORDER)
        print("\nmedian efficiency over the NEXT 60 bars, by trend_state (1 = straight line):")
        print(by_trend.round(4).to_string())
        print(f"-> ranging < mixed < trending: {'YES' if by_trend.is_monotonic_increasing else 'NO'}")
        print("\nmean bars a label lasts (minutes):")
        print(pd.concat({"vol": average_run_minutes(part["vol_state"]).reindex(VOL_ORDER),
                         "trend": average_run_minutes(part["trend_state"]).reindex(TREND_ORDER)}).round(1).to_string())
        by_session = part.groupby("session").agg(
            share_pct=("session", lambda s: 100 * len(s) / len(part)),
            median_atr_pct=("atr_pct_14", "median"), median_spread_to_atr=("spread_to_atr", "median"))
        print("\nby session (New York, London, Tokyo hours in local time):")
        print(by_session.round(4).to_string())
        print(f"no-trade windows: {100 * part['no_trade'].mean():.1f}% of bars")

    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
