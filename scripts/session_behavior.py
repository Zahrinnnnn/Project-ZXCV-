"""How gold behaves by market session, 2024 to 2026, from stored H1 bars. Descriptive only, no strategy.

Sessions come from the bar's open time (research/sessions.py). H1 bars are used because M1 exists for 2026 only.
Flat or no-trade bars (daily break, Friday close, Sunday open) are left out. Spread is the stored bar spread
(0 means not recorded and is left out)."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from zxcv.core.clock import server_epoch_to_utc  # noqa: E402
from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

START, END = "2024-01-01", "2026-11-27"
ORDER = ["tokyo", "london", "london_ny_overlap", "new_york", "off_hours"]
BAR_HOURS = 1


def load_h1(store: Storage, broker_tz: str) -> pd.DataFrame:
    meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "H1"][-1]
    rows = store.load_bars(meta["id"])
    index = pd.DatetimeIndex([server_epoch_to_utc(r[0], broker_tz) for r in rows])
    frame = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close", "vol", "spread", "rv"], index=index)
    return frame[["open", "high", "low", "close", "vol", "spread"]]


def t_stat(x: pd.Series) -> float:
    x = x.dropna()
    return float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))) if len(x) > 2 and x.std() > 0 else float("nan")


def by_session(frame: pd.DataFrame) -> pd.DataFrame:
    g = frame.groupby("session")
    total_move = frame["absret"].sum()
    out = pd.DataFrame({
        "hours": g.size(),
        "share_of_hours": g.size() / len(frame),
        "share_of_movement": g["absret"].sum() / total_move,
        "range_usd": g["range"].mean(),
        "median_range": g["range"].median(),
        "abs_move_usd": g["absret"].mean(),
        "mean_move_usd": g["ret"].mean(),
        "t_drift": g["ret"].apply(t_stat),
        "up_share": g["ret"].apply(lambda r: (r > 0).mean()),
        "lag1_autocorr": g.apply(lambda d: d["ret"].autocorr(1)),
        "spread_pts": g["spread"].apply(lambda s: s[s > 0].median()),
    })
    out["range_per_spread"] = out["range_usd"] / (out["spread_pts"] * 0.01)
    return out.reindex(ORDER)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        h1 = load_h1(store, cfg.broker_timezone)
    h1 = h1[(h1.index >= pd.Timestamp(START, tz="UTC")) & (h1.index < pd.Timestamp(END, tz="UTC"))]
    labels = label_sessions(h1.index)
    h1 = h1.join(labels)
    h1 = h1[~h1["no_trade"]].copy()
    h1["range"] = h1["high"] - h1["low"]
    h1["ret"] = h1["close"] - h1["open"]
    h1["absret"] = h1["ret"].abs()
    print(f"{len(h1)} H1 bars {h1.index[0]:%Y-%m-%d} to {h1.index[-1]:%Y-%m-%d}, no-trade hours removed")
    pd.set_option("display.width", 200)
    fmt = lambda v: f"{v:.3f}"  # noqa: E731
    overall = by_session(h1)
    print("\nWhole period (2024 to 2026)")
    print(overall.to_string(float_format=fmt))
    years = {}
    for year, part in h1.groupby(h1.index.year):
        years[int(year)] = by_session(part)
        print(f"\n{year}")
        print(years[int(year)][["hours", "share_of_movement", "range_usd", "abs_move_usd", "t_drift",
                                "lag1_autocorr", "spread_pts", "range_per_spread"]].to_string(float_format=fmt))
    hour = h1.groupby(h1.index.hour)["range"].mean()
    print("\nMean H1 range by UTC hour ($)")
    print(hour.round(2).to_string())
    path = record("session_behavior", frames={}, params={"start": START, "end": END, "bars": "H1, no-trade removed"},
                  results={"overall": overall.to_dict("index"),
                           "by_year": {str(y): d.to_dict("index") for y, d in years.items()},
                           "range_by_utc_hour": {str(k): float(v) for k, v in hour.items()}})
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
