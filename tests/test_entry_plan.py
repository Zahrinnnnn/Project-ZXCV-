import pytest

from zxcv.research.entry_plan import plan_entry

POINT = 0.01


def test_buy_at_34_points_pays_the_spread_in_the_target_and_stop():
    plan = plan_entry("buy", bid=3568.00, ask=3568.34, expected_move=2.00, point=POINT, baseline_spread_points=30)
    assert plan.allow and plan.spread_points == pytest.approx(34)
    assert plan.cost == pytest.approx(0.34 + 0.10)           # spread plus 5 points slippage each side
    assert plan.entry == 3568.34                              # buys fill at the ask
    assert plan.target == pytest.approx(3568.34 + 2.00 + 0.10)
    assert plan.stop == pytest.approx(3568.34 - (2.00 - 0.10))


def test_sell_mirrors_the_buy_and_fills_at_the_bid():
    plan = plan_entry("sell", bid=3568.00, ask=3568.34, expected_move=2.00, point=POINT, baseline_spread_points=30)
    assert plan.entry == 3568.00
    assert plan.target == pytest.approx(3568.00 - 2.10) and plan.stop == pytest.approx(3568.00 + 1.90)


def test_net_aim_stays_the_same_distance_from_the_fill_and_a_move_too_small_for_the_cost_is_skipped():
    narrow = plan_entry("buy", 3568.00, 3568.18, 2.0, POINT, baseline_spread_points=18)
    wide = plan_entry("buy", 3568.00, 3568.40, 2.0, POINT, baseline_spread_points=40)
    assert (wide.target - wide.entry) == pytest.approx(narrow.target - narrow.entry)   # net aim is the same
    assert wide.stop - wide.entry == pytest.approx(narrow.stop - narrow.entry)
    small = plan_entry("buy", 3568.00, 3568.34, 0.8, POINT, baseline_spread_points=34)
    assert not small.allow and "times cost" in small.reason


def test_spread_far_above_its_own_baseline_is_refused():
    wide = plan_entry("buy", 3568.00, 3568.60, 5.0, POINT, baseline_spread_points=30)       # 60 points, twice normal
    abnormal = plan_entry("sell", 3568.00, 3569.00, 50.0, POINT, baseline_spread_points=30)  # 100 points
    assert not wide.allow and "wide" in wide.reason
    assert not abnormal.allow and "abnormal" in abnormal.reason


@pytest.mark.parametrize("kwargs", [
    dict(side="hold", bid=1, ask=2, expected_move=1),
    dict(side="buy", bid=2, ask=1, expected_move=1),              # crossed quote
    dict(side="buy", bid=1, ask=1.2, expected_move=0),
    dict(side="buy", bid=1, ask=1.2, expected_move=1, baseline_spread_points=None),
])
def test_bad_input_fails_closed(kwargs):
    kwargs.setdefault("baseline_spread_points", 20)
    assert not plan_entry(point=POINT, **kwargs).allow
