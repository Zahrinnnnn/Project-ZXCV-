"""Entry plan that adapts to the spread of the moment.

Given a signal (direction and expected move) and the live quote, work out what the trade costs, whether it is
still worth taking, and where the entry, stop and target must sit so the spread is paid for and not hidden.
A buy fills at the ask and exits at the bid. A sell fills at the bid and exits at the ask. So at a wider spread
the target moves further away and the stop moves further out, and a spread too wide for the expected move means skip.

Pure function: no broker, no orders, no clock. Sizing is Phase 4. The numbers are placeholders fixed in advance,
no strategy has been shown to profit with them.
"""

from dataclasses import dataclass

from zxcv.research.spread_gate import (
    ABNORMAL_BAND_POINTS, COMMISSION, MIN_RATIO, NORMAL_BAND_POINTS, SLIPPAGE_EXIT_POINTS, SLIPPAGE_POINTS,
    round_trip_cost)

STOP_MULTIPLE = 1.0  # net loss at the stop equals one expected move, so net reward to risk is 1 to 1


@dataclass(frozen=True)
class EntryPlan:
    allow: bool
    reason: str
    side: str
    entry: float | None = None
    stop: float | None = None
    target: float | None = None
    spread_points: float | None = None
    cost: float | None = None          # round trip, price units
    cost_vs_move: float | None = None  # expected move divided by cost


def _skip(reason: str, side: str, spread_points: float | None = None, cost: float | None = None,
          ratio: float | None = None) -> EntryPlan:
    return EntryPlan(False, reason, side, spread_points=spread_points, cost=cost, cost_vs_move=ratio)


def plan_entry(side: str, bid: float, ask: float, expected_move: float, point: float,
               baseline_spread_points: float | None = None, *, min_ratio: float = MIN_RATIO,
               slippage_points: float = SLIPPAGE_POINTS, exit_slippage_points: float = SLIPPAGE_EXIT_POINTS,
               commission: float = COMMISSION) -> EntryPlan:
    """side is "buy" or "sell". expected_move is the net move in price units the strategy is aiming for.
    baseline_spread_points is the recent normal spread. Without it the plan is refused (fail closed)."""
    if side not in ("buy", "sell"):
        return _skip("side must be buy or sell", side)
    if not (bid > 0 and ask > bid and expected_move > 0 and point > 0):
        return _skip("bad quote or expected move", side)
    if baseline_spread_points is None or baseline_spread_points <= 0:
        return _skip("no baseline spread", side)

    spread_points = round((ask - bid) / point, 6)
    cost = round_trip_cost(spread_points, point, slippage_points, commission, exit_slippage_points)
    ratio = expected_move / cost
    above = spread_points - baseline_spread_points
    if above > ABNORMAL_BAND_POINTS:
        return _skip("spread abnormal against its recent level", side, spread_points, cost, ratio)
    if above > NORMAL_BAND_POINTS:
        return _skip("spread wide against its recent level", side, spread_points, cost, ratio)
    if ratio < min_ratio:
        return _skip(f"expected move is only {ratio:.1f} times cost, needs {min_ratio:g}", side, spread_points, cost, ratio)

    extra = (slippage_points + exit_slippage_points) * point + commission   # costs other than the spread, which the quote already holds
    stop_room = STOP_MULTIPLE * expected_move - extra
    if stop_room <= 0:
        return _skip("stop room is eaten by slippage and commission", side, spread_points, cost, ratio)
    if side == "buy":
        entry, target, stop = ask, ask + expected_move + extra, ask - stop_room
    else:
        entry, target, stop = bid, bid - expected_move - extra, bid + stop_room
    return EntryPlan(True, "ok", side, round(entry, 5), round(stop, 5), round(target, 5), spread_points, cost, ratio)
