"""S001 step 0: after a big 1-minute move, which way does price go next? No thresholds, no costs.

Each eligible bar falls in one of 10 buckets of z, the bar's 1-minute move divided by the
volatility of the 60 bars before it. For each bucket: the average price change from the next
bar's open to the open H minutes later. Reversal is that change signed against the move, so
positive means price came back. Bucket edges come from the research period only.
See docs/strategies/S001_short_term_reversal.md. Labels use the future by design. Never a feature.
"""

import numpy as np
import pandas as pd

from zxcv.research.features import bar_features
from zxcv.research.regimes import classify
from zxcv.research.sessions import label_sessions
from zxcv.research.spread_gate import spread_gate

HOLDS = (3, 5, 10)
BUCKETS = 10
T_BAR = 2.8              # six combinations are planned in S001, so stricter than 2
MAX_SPREAD_TO_ATR = 0.25  # S001 cost filter
ELIGIBLE_VOL = ("normal", "high")


def move_z(bars: pd.DataFrame, point: float) -> pd.Series:
    """1-minute log return divided by the std of the previous 60 one-minute returns."""
    feats = bar_features(bars, point)
    return feats["ret_1"] / feats["rv_60"].shift(1)


def eligible(bars: pd.DataFrame, point: float) -> pd.Series:
    feats = bar_features(bars, point)
    regime = classify(feats)
    ok = (regime["vol_state"].isin(ELIGIBLE_VOL)
          & ~label_sessions(bars.index)["no_trade"].to_numpy()
          & (feats["spread_to_atr"] <= MAX_SPREAD_TO_ATR))
    return ok.fillna(False)


def forward_change(bars: pd.DataFrame, hold: int) -> pd.Series:
    """open(T+1+hold) minus open(T+1). Blank unless both bars exist at those exact minutes."""
    opens = bars["open"]
    entry = opens.reindex(bars.index + pd.Timedelta(minutes=1)).to_numpy()
    exit_ = opens.reindex(bars.index + pd.Timedelta(minutes=1 + hold)).to_numpy()
    return pd.Series(exit_ - entry, index=bars.index)


def research_edges(z: pd.Series, ok: pd.Series) -> np.ndarray:
    """Interior bucket edges (the 9 inner deciles) from eligible bars."""
    return np.nanquantile(z[ok].to_numpy(), np.linspace(0, 1, BUCKETS + 1)[1:-1])


def _bucket_rows(bucket: pd.Series, z: pd.Series, bars: pd.DataFrame, hold: int) -> list[dict]:
    """One row per bucket for one hold: bars, mean z, mean reversal in price units, day-level t."""
    frame = pd.DataFrame({"bucket": bucket, "z": z, "change": forward_change(bars, hold),
                          "day": bars.index.floor("D")}).dropna()
    rows = []
    for b, group in frame.groupby("bucket"):
        sign = -np.sign(group["z"].mean())
        daily = (sign * group["change"]).groupby(group["day"]).mean()
        t = daily.mean() / (daily.std(ddof=1) / np.sqrt(len(daily))) if len(daily) > 2 else np.nan
        rows.append({"hold": hold, "bucket": int(b), "bars": len(group), "mean_z": group["z"].mean(),
                     "reversal": sign * group["change"].mean(), "days": len(daily), "t": t})
    return rows


def shape_table(bars: pd.DataFrame, point: float, edges: np.ndarray) -> pd.DataFrame:
    """One row per bucket and hold (v0.2, no gate)."""
    z, ok = move_z(bars, point), eligible(bars, point)
    bucket = pd.Series(np.searchsorted(edges, z.to_numpy()), index=bars.index).where(ok & z.notna())
    return pd.DataFrame([r for hold in HOLDS for r in _bucket_rows(bucket, z, bars, hold)])


def gated_shape_table(bars: pd.DataFrame, point: float, edges: dict[int, np.ndarray] | None = None,
                      flat_spread_points: float | None = None) -> tuple[pd.DataFrame, dict[int, np.ndarray]]:
    """S001 v0.3: v0.2 eligibility plus an open spread gate for each hold. Edges come from these bars
    when not given, so pass the research edges when looking at another period or cost case."""
    z, base = move_z(bars, point), eligible(bars, point)
    rows, used = [], {}
    for hold in HOLDS:
        ok = base & spread_gate(bars, point, hold, flat_spread_points=flat_spread_points)["allow"]
        if not (ok & z.notna()).any():
            continue   # gate closed everywhere: no rows, nothing to measure
        used[hold] = edges[hold] if edges else research_edges(z, ok)
        bucket = pd.Series(np.searchsorted(used[hold], z.to_numpy()), index=bars.index).where(ok & z.notna())
        rows += _bucket_rows(bucket, z, bars, hold)
    return pd.DataFrame(rows), used


def passes_gate(table: pd.DataFrame, spread_price: float) -> pd.DataFrame:
    """Tail buckets whose reversal beats the spread with t above the bar. Empty means S001 stops here."""
    tails = table[table["bucket"].isin([0, BUCKETS - 1])]
    return tails[(tails["reversal"] > spread_price) & (tails["t"] > T_BAR)]
