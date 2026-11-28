"""Broker spread by year and quarter, from the stored H1 bars (back to 2017) and by month from M1 (2026).

The bar spread field is the spread when the bar was recorded, in points. Zero means not recorded
(the broker stored 0 in early years and at closures), so zeros are counted and left out of the medians."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from zxcv.core.clock import server_epoch_to_utc  # noqa: E402
from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402

FROM_YEAR = 2020


def load_spread(store: Storage, timeframe: str, broker_tz: str) -> pd.Series:
    meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == timeframe][-1]
    rows = store.load_bars(meta["id"])
    index = pd.DatetimeIndex([server_epoch_to_utc(r[0], broker_tz) for r in rows])
    return pd.Series([r[6] for r in rows], index=index, name="spread")


def summarize(spread: pd.Series, freq: str) -> pd.DataFrame:
    quoted = spread[spread > 0]
    grouped = quoted.groupby(quoted.index.tz_localize(None).to_period(freq))
    out = pd.DataFrame({"bars": grouped.size(), "median": grouped.median(), "p10": grouped.quantile(0.10),
                        "p90": grouped.quantile(0.90), "p99": grouped.quantile(0.99), "max": grouped.max()})
    out["zero_share"] = (spread == 0).groupby(spread.index.tz_localize(None).to_period(freq)).mean()
    return out


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        h1 = load_spread(store, "H1", cfg.broker_timezone)
        m1 = load_spread(store, "M1", cfg.broker_timezone)
    h1 = h1[h1.index.year >= FROM_YEAR]
    pd.set_option("display.width", 140)
    print("H1 bars, by quarter (points, 1 point = $0.01). Zeros are not recorded and left out.")
    quarterly = summarize(h1, "Q")
    print(quarterly.to_string(float_format=lambda v: f"{v:.2f}"))
    print("\nM1 bars, by month, 2026")
    monthly = summarize(m1, "M")
    print(monthly.to_string(float_format=lambda v: f"{v:.2f}"))
    path = record("spread_history", frames={}, params={"from_year": FROM_YEAR, "source": "stored H1 and M1 bar spread"},
                  results={"h1_by_quarter": {str(k): v for k, v in quarterly.to_dict("index").items()},
                           "m1_by_month": {str(k): v for k, v in monthly.to_dict("index").items()}})
    print(f"\nrecord: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
