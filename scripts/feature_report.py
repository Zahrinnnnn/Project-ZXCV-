"""Build bar features on the real research and validation data, prove they use no future data,
and print a summary per period. The final-test period is never loaded."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import ROOT, load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.features import bar_features  # noqa: E402
from zxcv.research.leakage import find_lookahead  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research", "validation"))
    point = meta["point"]
    print(f"{len(bars)} M1 bars, {bars.index[0]:%Y-%m-%d} to {bars.index[-1]:%Y-%m-%d} UTC")

    def compute(frame):
        return bar_features(frame, point)

    features = compute(bars)
    cuts = [len(bars) // 5, len(bars) // 2, len(bars) * 9 // 10]
    problems = find_lookahead(compute, bars, cuts)
    print(f"future-data test at cuts {cuts}: {'PASS' if not problems else f'FAIL {problems}'}")

    research_end = pd.Timestamp(cfg.research_end, tz="UTC") + pd.Timedelta(days=1)
    parts = {"research": features[features.index < research_end], "validation": features[features.index >= research_end]}
    pd.set_option("display.width", 200)
    for name, part in parts.items():
        summary = pd.DataFrame({
            "blank_%": 100 * part.isna().mean(), "p1": part.quantile(0.01),
            "median": part.median(), "p99": part.quantile(0.99),
        })
        print(f"\n{name}: {len(part)} rows")
        print(summary.round(6).to_string())

    drift = (parts["validation"].median() - parts["research"].median()) / parts["research"].median().abs()
    print("\nmedian change, validation vs research (%):")
    print((100 * drift).round(1).to_string())
    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
