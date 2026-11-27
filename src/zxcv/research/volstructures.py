"""S004 step 0: volatility-driven order structures on M1 bars. Research code, no orders are ever sent.

Every decision time places two pending orders at one forecast move D from the reference price. The first fill
cancels the other. A is a breakout (stop orders), B is a fade (limit orders). M1 bars hide the order of events
inside a minute, so every trade is simulated under two rules: "conservative" (the worse outcome for the strategy
whenever a bar touches more than one level) and "optimistic" (the better one). The pass bar uses conservative.
See docs/strategies/S004_volatility_structures.md.

Bars are bid prices (MT5). The ask is the bid plus the bar spread. Buys fill and close at the ask side, sells at the bid side.
"""

import numpy as np
import pandas as pd

ORDER_BARS = 10          # pending orders live for the next 10 bars
HOLD_BARS = 10           # time exit at the open of the bar 10 after the fill bar
DECISION_MINUTES = 10
SLIP_IN = 0.05           # dollars. Stop-entry slippage (5 points), guess from market fills
SLIP_OUT = 0.08          # dollars. Market exit slippage (8 points), measured on real fills
LIMIT_THROUGH = 0.01     # a limit needs price to trade one point through the level
STOP_MULTIPLE = {"A": 1.0, "B": 2.0}
SPAN = ORDER_BARS + HOLD_BARS + 1


def simulate_one(structure: str, rule: str, t: int, ref: float, d: float,
                 o: np.ndarray, h: np.ndarray, l: np.ndarray, sp: np.ndarray) -> tuple[float, int] | None:
    """One decision at bar index t. Returns (pnl in dollars per ounce, index of the first bar free again) or None
    when neither order fills. sp is the bar spread in dollars."""
    cons = rule == "conservative"
    side, fill_bar = 0, -1
    for j in range(t + 1, t + 1 + ORDER_BARS):
        if structure == "A":
            buy, sell = h[j] + sp[j] >= ref + d, l[j] <= ref - d
        else:
            buy, sell = l[j] + sp[j] <= ref - d - LIMIT_THROUGH, h[j] >= ref + d + LIMIT_THROUGH
        if buy or sell:
            fill_bar = j
            if buy and sell:                                        # both levels in one bar: order unknown
                if cons:
                    slip = SLIP_IN if structure == "A" else 0.0
                    return -(STOP_MULTIPLE[structure] * d) - sp[j] - slip, j + 1
                to_buy = (ref + d - (o[j] + sp[j])) if structure == "A" else ((o[j] + sp[j]) - (ref - d))
                to_sell = (o[j] - (ref - d)) if structure == "A" else ((ref + d) - o[j])
                side = 1 if to_buy <= to_sell else -1               # the level nearer the open fills first
            else:
                side = 1 if buy else -1
            break
    if side == 0:
        return None
    j = fill_bar
    if structure == "A":
        price = max(ref + d, o[j] + sp[j]) + SLIP_IN if side == 1 else min(ref - d, o[j]) - SLIP_IN
    else:
        price = ref - d if side == 1 else ref + d                   # a limit fills at its level
    tp = price + side * d
    sl = price - side * STOP_MULTIPLE[structure] * d

    def hit(k, level, target):
        """Does bar k reach the take-profit (target) or stop (not target) level? Longs close on the bid, shorts on the ask."""
        if side == 1:
            return h[k] >= level if target else l[k] <= level
        return (l[k] + sp[k] <= level) if target else (h[k] + sp[k] >= level)

    if cons and hit(j, sl, False):                                  # stop reached inside the fill bar: assume it was
        return -STOP_MULTIPLE[structure] * d, j + 1
    for k in range(j + 1, j + HOLD_BARS):
        stop, target = hit(k, sl, False), hit(k, tp, True)
        if stop and (cons or not target):
            return -STOP_MULTIPLE[structure] * d, k + 1
        if target:
            return d, k + 1
    k = j + HOLD_BARS
    exit_price = o[k] - SLIP_OUT if side == 1 else o[k] + sp[k] + SLIP_OUT
    return (exit_price - price) * side, k + 1


def run(bars: pd.DataFrame, point: float, d: pd.Series, ok: pd.Series, structure: str, rule: str) -> pd.DataFrame:
    """Walk through the decision times in order, one position (or order pair) at a time.
    d and ok are indexed like bars. Returns one row per trade: time, pnl, day. Also counts the orders placed."""
    o, h, l = bars["open"].to_numpy(), bars["high"].to_numpy(), bars["low"].to_numpy()
    sp = bars["spread"].to_numpy() * point
    close = bars["close"].to_numpy()
    idx = bars.index
    minute = idx.minute.to_numpy()
    span_ok = np.zeros(len(bars), dtype=bool)
    span_ok[:-SPAN] = (idx[SPAN:] - idx[:-SPAN]) == pd.Timedelta(minutes=SPAN)   # no closure inside the window
    decide = (minute % DECISION_MINUTES == 0) & span_ok & ok.to_numpy() & d.notna().to_numpy()
    dist = d.to_numpy()
    rows, free, placed = [], 0, 0
    for t in np.flatnonzero(decide):
        if t < free:
            continue
        placed += 1
        result = simulate_one(structure, rule, int(t), close[t], dist[t], o, h, l, sp)
        if result is None:
            free = t + ORDER_BARS
            continue
        pnl, free = result
        rows.append((idx[t], pnl))
    frame = pd.DataFrame(rows, columns=["time", "pnl"])
    frame["time"] = pd.DatetimeIndex(frame["time"], tz="UTC") if frame.empty else frame["time"]
    frame = frame.set_index("time")
    frame["day"] = frame.index.floor("D")
    frame.attrs["placed"] = placed
    return frame
