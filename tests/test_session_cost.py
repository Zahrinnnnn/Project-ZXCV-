import numpy as np
import pandas as pd

from zxcv.research.session_cost import breakdown, tag


def day_bars(day, hour_start=13, hours=6, spread=20, wide=1.0):
    index = pd.date_range(f"{day} {hour_start}:00", periods=hours * 60, freq="1min", tz="UTC")
    close = 2000.0 + np.sin(np.arange(len(index)) / 30) * wide
    return pd.DataFrame({"open": close, "high": close + wide, "low": close - wide, "close": close,
                         "tick_volume": 10, "spread": spread, "real_volume": 0}, index=index)


def test_big_day_is_the_widest_day_and_zero_spread_bars_are_dropped():
    days = [day_bars(f"2025-03-{d:02d}", wide=1.0) for d in (3, 4, 5, 6)]
    days.append(day_bars("2025-03-07", wide=20.0))
    bars = pd.concat(days)
    bars.iloc[5, bars.columns.get_loc("spread")] = 0
    tagged = tag(bars)
    assert len(tagged) == len(bars) - 1
    assert set(tagged.index[tagged["big_day"]].strftime("%Y-%m-%d")) == {"2025-03-07"}


def test_first_friday_data_window_and_cost_percent():
    friday, other = day_bars("2025-03-07", hour_start=12, hours=3), day_bars("2025-03-12", hour_start=12, hours=3)
    tagged = tag(pd.concat([friday, other]))
    window = tagged[tagged["data_window"]].loc[friday.index[0]:friday.index[-1]]   # 7 March is before US summer time
    assert set(window.index.strftime("%H:%M")) == {f"13:{m:02d}" for m in range(30, 60)} | {f"14:{m:02d}" for m in range(0, 30)}
    assert tagged["first_friday"][friday.index].all() and not tagged["first_friday"][other.index].any()
    table = breakdown(pd.concat([friday, other]), point=0.01)["by_session"]
    assert (table["spread_median_points"] == 20).all()
    assert np.allclose(table["spread_pct_of_range"], 100 * 0.20 / table["m1_range_median"])
