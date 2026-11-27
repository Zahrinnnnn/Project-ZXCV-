import numpy as np
import pandas as pd

from zxcv.research.shape import BUCKETS, forward_change, passes_gate, research_edges


def bars(n=30):
    index = pd.date_range("2025-03-03 08:00", periods=n, freq="1min", tz="UTC")
    return pd.DataFrame({"open": np.arange(n) * 1.0 + 2000}, index=index)


def test_forward_change_is_open_to_open_after_the_signal_bar():
    b = bars()
    out = forward_change(b, 3)
    assert out.iloc[0] == 3.0                      # open(T+4) - open(T+1)
    assert out.iloc[-4:].isna().all()              # not enough bars after the last ones


def test_forward_change_is_blank_when_a_minute_is_missing():
    b = bars().drop(bars().index[5])
    out = forward_change(b, 3)
    assert np.isnan(out.loc["2025-03-03 08:01"])   # entry at 08:02, exit at 08:05 is missing
    assert out.loc["2025-03-03 08:08"] == 3.0


def test_edges_split_eligible_bars_into_equal_buckets():
    z = pd.Series(np.arange(1000, dtype=float))
    ok = pd.Series(True, index=z.index)
    edges = research_edges(z, ok)
    assert len(edges) == BUCKETS - 1
    counts = np.bincount(np.searchsorted(edges, z.to_numpy()))
    assert counts.min() >= 99 and counts.max() <= 101


def test_gate_needs_the_reversal_to_beat_the_spread_in_a_tail_bucket_with_a_high_t():
    table = pd.DataFrame({"hold": [3, 3, 3, 3], "bucket": [0, 5, 9, 9],
                          "reversal": [0.30, 0.50, 0.10, 0.25], "t": [3.5, 9.0, 4.0, 2.0]})
    kept = passes_gate(table, spread_price=0.19)
    assert list(kept["bucket"]) == [0]              # middle bucket ignored, weak and low-t tails rejected


def test_gated_table_is_empty_when_the_spread_is_far_too_wide():
    from zxcv.research.shape import gated_shape_table
    rng = np.random.default_rng(1)
    n = 6000
    close = 2000 + rng.normal(0, 0.5, n).cumsum()
    index = pd.date_range("2025-03-03 08:00", periods=n, freq="1min", tz="UTC")
    b = pd.DataFrame({"open": close, "high": close + 0.2, "low": close - 0.2, "close": close,
                      "tick_volume": 10, "spread": 20, "real_volume": 0}, index=index)
    table, _ = gated_shape_table(b, 0.01, flat_spread_points=100_000)
    assert table.empty
