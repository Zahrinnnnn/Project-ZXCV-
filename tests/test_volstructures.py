import numpy as np
import pandas as pd
import pytest

from zxcv.research.volstructures import SLIP_IN, SLIP_OUT, run, simulate_one

N, T = 40, 5
REF, D = 2000.0, 2.0
SP = 0.34


def flat(n=N):
    price = np.full(n, REF)
    return price.copy(), price + 0.05, price - 0.05, np.full(n, SP)


def sim(structure, rule, o, h, l, sp):
    return simulate_one(structure, rule, T, REF, D, o, h, l, sp)


def breakout_bar(o, h, l, j):
    """A bar that gaps up through the buy stop and stays above the stop-loss level, so the fill bar itself is not stopped."""
    o[j], h[j], l[j] = REF + D + 0.2, REF + D + 0.5, REF + D + 0.1
    return max(REF + D, o[j] + SP) + SLIP_IN        # the fill price


def stay_near(o, h, l, start, level):
    """From this bar on, price sits just above the fill: no target, no stop."""
    o[start:], h[start:], l[start:] = level, level + 0.05, level - 0.05


def test_no_fill_when_price_stays_inside_the_levels():
    o, h, l, sp = flat()
    assert sim("A", "conservative", o, h, l, sp) is None and sim("B", "conservative", o, h, l, sp) is None


def test_breakout_that_keeps_going_hits_the_target_for_plus_d():
    o, h, l, sp = flat()
    price = breakout_bar(o, h, l, 7)
    stay_near(o, h, l, 8, price + 0.5)
    h[8] = price + D + 0.1            # the bid reaches the target (fill plus D)
    pnl, free = sim("A", "conservative", o, h, l, sp)
    assert pnl == pytest.approx(D) and free == 9


def test_breakout_that_whips_back_loses_d_and_a_fade_that_returns_wins_d():
    o, h, l, sp = flat()
    breakout_bar(o, h, l, 7)
    l[8] = REF - 1.0                  # back through the stop (fill minus D)
    assert sim("A", "conservative", o, h, l, sp)[0] == pytest.approx(-D)
    o, h, l, sp = flat()
    l[7] = REF - D - 0.5              # buy limit fills at ref minus D
    h[8] = REF + 0.5                  # the bid gets back to the reference: take profit
    assert sim("B", "conservative", o, h, l, sp)[0] == pytest.approx(D)


def test_a_bar_touching_both_levels_is_a_loss_when_conservative_and_not_when_optimistic():
    o, h, l, sp = flat()
    h[7], l[7] = REF + D + 1, REF - D - 1
    cons = sim("A", "conservative", o, h, l, sp)
    assert cons[0] == pytest.approx(-D - SP - SLIP_IN)
    opt = sim("A", "optimistic", o, h, l, sp)
    assert opt is not None and opt[0] != cons[0]


def test_time_exit_pays_the_exit_slippage():
    o, h, l, sp = flat()
    price = breakout_bar(o, h, l, 7)  # fills, then never reaches the target or the stop
    stay_near(o, h, l, 8, price + 0.5)
    pnl, free = sim("A", "conservative", o, h, l, sp)
    assert pnl == pytest.approx(price + 0.5 - SLIP_OUT - price) and free == 7 + 10 + 1


def test_a_stop_inside_the_fill_bar_counts_against_the_strategy_when_conservative():
    o, h, l, sp = flat()
    h[7] = REF + D + 0.5              # fills, and this bar's low is also below the stop: order unknown
    stay_near(o, h, l, 8, REF + D + 0.5)
    assert sim("A", "conservative", o, h, l, sp)[0] == pytest.approx(-D)
    assert sim("A", "optimistic", o, h, l, sp)[0] != pytest.approx(-D)


def test_run_places_one_decision_at_a_time_and_skips_closures():
    n = 120
    index = pd.date_range("2026-03-03 08:00", periods=n, freq="1min", tz="UTC")
    price = np.full(n, REF)
    bars = pd.DataFrame({"open": price, "high": price + 0.05, "low": price - 0.05, "close": price,
                         "spread": 34, "tick_volume": 1, "real_volume": 0}, index=index)
    bars.iloc[13, bars.columns.get_loc("high")] = REF + D + 1     # a breakout inside the first order window
    d = pd.Series(D, index=index)
    ok = pd.Series(True, index=index)
    trades = run(bars, 0.01, d, ok, "A", "conservative")
    assert len(trades) == 1 and trades.attrs["placed"] >= 2
    gapped = bars.drop(index[30:33])
    assert run(gapped, 0.01, d.reindex(gapped.index), ok.reindex(gapped.index), "A", "conservative").attrs["placed"] < trades.attrs["placed"]
