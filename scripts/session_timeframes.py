"""Gold by market session on M5, M15 and M30 bars built from M1. 2026 only (M1 exists for 2026 only).

Same measures as session_behavior.py. Adds the variance ratio of 1-minute moves at that bar size, so a
session that trends or reverts shows up. Research and validation periods only, no locked data."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from session_behavior import ORDER, by_session  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.horizons import resample_bars  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

SIZES = (5, 15, 30)


def variance_ratio(bars: pd.DataFrame, m1_close: pd.Series, minutes: int) -> pd.Series:
    """Per session: variance of bar moves over (minutes times variance of 1-minute moves). 1 is a random walk."""
    one = m1_close.diff()
    var1 = one.groupby(label_sessions(one.index)["session"].to_numpy()).var()
    var_n = bars["ret"].groupby(bars["session"]).var()
    return (var_n / (minutes * var1)).reindex(ORDER)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        m1 = load_bars(store, meta["id"], cfg, periods=("research", "validation"))
    results = {}
    pd.set_option("display.width", 200)
    for minutes in SIZES:
        bars = resample_bars(m1, minutes).join(label_sessions(resample_bars(m1, minutes).index))
        bars = bars[~bars["no_trade"]].copy()
        bars["range"] = bars["high"] - bars["low"]
        bars["ret"] = bars["close"] - bars["open"]
        bars["absret"] = bars["ret"].abs()
        table = by_session(bars.assign(spread=bars["spread"].round()))
        table["variance_ratio"] = variance_ratio(bars, m1["close"], minutes)
        results[f"M{minutes}"] = table.to_dict("index")
        print(f"\nM{minutes}: {len(bars)} bars, {bars.index[0]:%Y-%m-%d} to {bars.index[-1]:%Y-%m-%d}")
        print(table[["hours", "share_of_movement", "range_usd", "abs_move_usd", "t_drift", "lag1_autocorr",
                     "variance_ratio", "range_per_spread"]].rename(columns={"hours": "bars"})
              .to_string(float_format=lambda v: f"{v:.3f}"))
    path = record("session_timeframes", frames={"m1": m1}, params={"sizes": list(SIZES), "periods": "research+validation"},
                  results=results)
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
