"""Spread by New York hour for the research and validation periods. Writes CSV to reports/."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.config import ROOT, load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.costs import profile_stability, spread_profile  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        research = load_bars(store, meta["id"], cfg, ("research",))
        validation = load_bars(store, meta["id"], cfg, ("validation",))
    point = meta["point"]
    profiles = {"research": spread_profile(research, point), "validation": spread_profile(validation, point)}

    reports = ROOT / "reports"
    reports.mkdir(exist_ok=True)
    for name, profile in profiles.items():
        profile.round(2).to_csv(reports / f"cost_profile_{name}.csv")
        zero = int((({"research": research, "validation": validation}[name])["spread"] == 0).sum())
        print(f"{name}: {int(profile['bars'].sum())} quoted M1 bars, {zero} bars with spread 0 left out")

    pd.set_option("display.width", 200)
    print("\nResearch period, spread in points (1 point = $0.01 on this symbol), M5 range in dollars:")
    shown = profiles["research"].drop(columns=["spread_mean"]).round(1)
    print(shown.to_string())
    gap, hour = profile_stability(profiles["research"], profiles["validation"])
    print(f"\nMedian spread differs between research and validation by at most {gap:.1f} points (New York hour {hour}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
