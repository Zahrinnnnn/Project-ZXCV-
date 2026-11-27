"""How gold behaves: a descriptive study on the RESEARCH period only (2026-01-01 to 2026-06-30).

No strategy, no pass bar. Anything found here is a hypothesis that needs its own spec and a test on
validation, which this script does not load."""

import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402
from zxcv.research.data import load_bars  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402
from zxcv.research.features import contiguous  # noqa: E402
from zxcv.research.sessions import label_sessions  # noqa: E402

pd.set_option("display.width", 200)


def t_stat(values: pd.Series) -> float:
    values = values.dropna()
    return float(values.mean() / (values.std(ddof=1) / np.sqrt(len(values)))) if len(values) > 2 else float("nan")


def autocorr(close: pd.Series, minutes: int) -> tuple[float, float, int]:
    """Lag-1 autocorrelation of non-overlapping returns of this many minutes, and its t (rho times root n)."""
    ret = close.resample(f"{minutes}min").last().diff()
    pair = pd.concat([ret, ret.shift(1)], axis=1).dropna()
    rho = float(pair.corr().iloc[0, 1])
    return rho, rho * np.sqrt(len(pair)), len(pair)


def main() -> int:
    cfg = load_config()
    with Storage(cfg.db_path) as store:
        meta = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"][-1]
        bars = load_bars(store, meta["id"], cfg, ("research",))
    point = meta["point"]
    close = bars["close"]
    ret = close.diff().where(contiguous(bars.index, 1))          # dollars per ounce, one minute
    day = bars.index.floor("D")
    sess = label_sessions(bars.index)["session"]
    out = {}
    print(f"research bars {len(bars)} from {bars.index.min():%Y-%m-%d} to {bars.index.max():%Y-%m-%d}, "
          f"price {close.min():.0f} to {close.max():.0f}, spread median {bars['spread'].median():.0f} points")

    rng = bars["high"] - bars["low"]
    daily = bars.groupby(day).agg(high=("high", "max"), low=("low", "min"), open=("open", "first"), close=("close", "last"))
    daily_range = daily["high"] - daily["low"]
    print()
    print("1. SIZE")
    print(f"  1-minute bar range: median ${rng.median():.2f}, mean ${rng.mean():.2f}; 1-minute close change: mean absolute ${ret.abs().mean():.2f}")
    print(f"  daily range: median ${daily_range.median():.1f}, mean ${daily_range.mean():.1f}, 10th to 90th percentile "
          f"${daily_range.quantile(.1):.1f} to ${daily_range.quantile(.9):.1f}")
    spread_dollars = bars["spread"].median() * point
    print(f"  the $0.34 spread is {100 * spread_dollars / rng.median():.0f}% of a typical 1-minute range and {100 * spread_dollars / daily_range.median():.2f}% of a typical day")
    out["size"] = {"median_1m_range": float(rng.median()), "median_daily_range": float(daily_range.median())}

    print()
    print("2. WHEN IT MOVES (mean absolute 5-minute move in dollars, by session; 5-min windows do not overlap)")
    five = close.resample("5min").last().diff().abs()
    five_sess = sess.reindex(five.index, method="ffill")
    table = five.groupby(five_sess).agg(["mean", "count"])
    table["share_of_bars_%"] = 100 * table["count"] / table["count"].sum()
    table["move_per_cost"] = table["mean"] / 0.47
    print(table.round(2).to_string())
    out["by_session"] = table["mean"].round(3).to_dict()

    print()
    print("3. HOUR OF DAY (UTC, Malaysia is +8): mean absolute 5-minute move and the average signed 60-minute drift")
    hour = five.index.hour
    vol_by_hour = five.groupby(hour).mean()
    h60 = close.resample("60min").last().diff()
    drift_by_hour = h60.groupby(h60.index.hour)
    drift = pd.DataFrame({"abs5": vol_by_hour,
                          "drift60": drift_by_hour.mean(),
                          "t": drift_by_hour.apply(lambda s: t_stat(s))})
    print(drift.round(2).T.to_string())
    out["hours_with_big_drift_t"] = [int(h) for h in drift.index if abs(drift.loc[h, "t"]) > 2.8]

    print()
    print("4. DOES A MOVE CONTINUE OR REVERSE? lag-1 autocorrelation of non-overlapping returns (t = rho x root n)")
    rows = []
    for m in (1, 3, 5, 10, 15, 30, 60):
        rho, t, n = autocorr(close, m)
        rows.append({"minutes": m, "rho": rho, "t": t, "n": n})
    ac = pd.DataFrame(rows).set_index("minutes")
    print(ac.round(3).T.to_string())
    out["autocorr"] = ac["rho"].round(4).to_dict()
    one = ret.dropna()
    print("  variance ratio (1.0 = random walk, above 1 trends, below 1 reverses):", end=" ")
    vr = {}
    for q in (5, 15, 60):
        rq = close.resample(f"{q}min").last().diff().dropna()
        vr[q] = float(rq.var() / (q * one.var()))
    print(", ".join(f"{q} min {v:.2f}" for q, v in vr.items()))
    out["variance_ratio"] = vr

    print()
    print("5. TAILS AND CLUSTERING")
    kurt = float(one.kurt())
    top = one.abs().sort_values(ascending=False)
    share = float((top.iloc[: len(top) // 100] ** 2).sum() / (top ** 2).sum())
    print(f"  1-minute change kurtosis {kurt:.1f} (normal is 0). The biggest 1% of minutes make {100 * share:.0f}% of all variance")
    a1 = float(one.abs().autocorr(1)); a15 = float(one.abs().autocorr(15)); a60 = float(one.abs().autocorr(60))
    print(f"  volatility memory (autocorrelation of absolute 1-minute change): lag 1 {a1:.2f}, lag 15 {a15:.2f}, lag 60 {a60:.2f}")
    d_corr = float(daily_range.autocorr(1))
    print(f"  today's range vs yesterday's: correlation {d_corr:.2f}")
    nxt = ret.abs().rolling(10).mean().shift(-10)          # label: the following 10 minutes. Description only
    recent = ret.abs().rolling(10).mean()
    hi = recent > recent.quantile(.9)
    print(f"  after the most active 10% of 10-minute spells, the next 10 minutes move {nxt[hi].mean() / nxt.mean():.2f} times the average")
    out["tails"] = {"kurtosis": kurt, "top1pct_variance_share": share, "vol_memory_lag15": a15, "daily_range_corr": d_corr}

    print()
    print("6. WHERE THE DAY'S HIGH AND LOW ARE SET (share of days, UTC hour)")
    hi_hour = bars["high"].groupby(day).idxmax().dt.hour.value_counts(normalize=True).sort_index()
    lo_hour = bars["low"].groupby(day).idxmin().dt.hour.value_counts(normalize=True).sort_index()
    hl = pd.DataFrame({"high_%": 100 * hi_hour, "low_%": 100 * lo_hour}).fillna(0)
    print(hl.round(0).astype(int).T.to_string())

    print()
    print("7. DAY OF WEEK (median daily range, and share of days that closed up)")
    dow = daily.assign(rng=daily_range, up=(daily["close"] > daily["open"]).astype(float)).groupby(daily.index.dayofweek).agg(
        days=("rng", "size"), median_range=("rng", "median"), up_share=("up", "mean"))
    dow.index = [["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i] for i in dow.index]   # UTC date: Sun is the short evening reopen
    print(dow.round(2).T.to_string())

    print()
    print("8. DRIFT: average daily change and share of up days")
    day_change = daily["close"] - daily["open"]
    print(f"  mean daily change ${day_change.mean():+.1f} (t {t_stat(day_change):+.2f}), up days {100 * (day_change > 0).mean():.0f}%")
    out["daily_drift"] = {"mean": float(day_change.mean()), "t": t_stat(day_change)}

    path = record("gold_behavior", frames={"research": bars},
                  params={"dataset_id": meta["id"], "period": "research"}, results=out,
                  notes="Descriptive only. No strategy, no pass bar. Validation was not loaded.")
    print()
    print(f"record: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
