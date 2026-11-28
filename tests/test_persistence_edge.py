import pandas as pd

from zxcv.research.persistence_edge import summarize, trend_trades


def bars(opens, closes, minutes=5, skip_after=None):
    times = pd.date_range("2026-03-02 10:00", periods=len(opens), freq=f"{minutes}min", tz="UTC")
    if skip_after is not None:   # push later bars one bar further out, making a gap
        times = times[:skip_after].append(times[skip_after:] + pd.Timedelta(minutes=minutes))
    return pd.DataFrame({"open": opens, "close": closes, "no_trade": False, "session": "london"}, index=times)


def test_trend_pnl_follows_the_last_move():
    # bar 0 up 1, bar 1 up 2 (trend wins +2). bar 1 up 2, bar 2 down 3 (trend loses 3)
    t = trend_trades(bars([10, 11, 13], [11, 13, 10]), 5, big_only=False)
    assert list(t["gross"]) == [2.0, -3.0]


def test_no_trade_across_a_gap():
    t = trend_trades(bars([10, 11, 13], [11, 13, 10], skip_after=1), 5, big_only=False)
    assert list(t["gross"]) == [-3.0]   # only the pair after the gap is adjacent


def test_reversal_is_minus_trend_and_cost_is_charged():
    idx = pd.date_range("2026-03-02", periods=4, freq="D", tz="UTC")
    gross = pd.Series([1.0, 1.0, -1.0, -1.0], index=idx)
    trend = summarize(gross, 0.5, idx[2])
    rev = summarize(-gross, 0.5, idx[2])
    assert trend["gross"] == 0 and trend["net"] == -0.5 and rev["net"] == -0.5
    assert trend["net_first_half"] == 0.5 and rev["net_first_half"] == -1.5
