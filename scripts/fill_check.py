"""Slippage, commission and swap from the account's own deal history. Read-only, no order calls.

Slippage of a market deal is its fill price against the order's `price_current`, which is the
quote when the request arrived (ask for a buy, bid for a sell). Positive means worse for the
trader. The broker keeps ticks only about two weeks, so that reading is cross-checked against
ticks on the deals still inside that window. Deals closed by a stop or target are measured
against the stop or target level of their order. Orders that waited over 5 seconds (pending
orders) are skipped. Saved results hold totals only, never single trades."""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import MetaTrader5 as mt5  # noqa: E402
import numpy as np  # noqa: E402

from zxcv.broker.mt5_inspect import resolve_symbol  # noqa: E402
from zxcv.core.config import load_config  # noqa: E402
from zxcv.research.experiments import record  # noqa: E402

MODEL_IN, MODEL_OUT = 5, 8   # points a side used by the spread gate (research/spread_gate.py)
REASON_SL, REASON_TP, REASON_SO = 4, 5, 6  # MT5 DEAL_REASON values
MAX_WAIT_MS = 5000           # a longer wait means a pending order, not a market fill
ENTRY = {0: "in", 1: "out"}  # DEAL_ENTRY_IN, DEAL_ENTRY_OUT. Others (reverse, close-by) are skipped.


def quote_before(symbol: str, msc: int):
    """(bid, ask) of the last tick at or before msc, or None. Looks back at most 30 seconds."""
    start = datetime.fromtimestamp(msc / 1000 - 30, tz=timezone.utc)
    end = datetime.fromtimestamp(msc / 1000 + 1, tz=timezone.utc)
    ticks = mt5.copy_ticks_range(symbol, start, end, mt5.COPY_TICKS_ALL)
    if ticks is None or len(ticks) == 0:
        return None
    before = ticks[ticks["time_msc"] <= msc]
    return (float(before[-1]["bid"]), float(before[-1]["ask"])) if len(before) else None


def stats(values: list[float]) -> dict:
    if not values:
        return {"n": 0}
    a = np.array(values)
    return {"n": len(a), "median": float(np.median(a)), "mean": float(a.mean()), "p90": float(np.percentile(a, 90)),
            "p99": float(np.percentile(a, 99)), "max": float(a.max()), "share_zero": float((a == 0).mean()),
            "share_better": float((a < 0).mean())}


def show(label: str, s: dict) -> None:
    if not s["n"]:
        print(f"{label:<28} no deals")
        return
    print(f"{label:<28} n {s['n']:>5}  median {s['median']:>5.1f}  mean {s['mean']:>5.1f}  p90 {s['p90']:>5.1f}  "
          f"p99 {s['p99']:>6.1f}  max {s['max']:>6.1f}  at quote {s['share_zero']:.0%}  better {s['share_better']:.0%}")


def main() -> int:
    cfg = load_config()
    if not (mt5.initialize(path=cfg.mt5_path) if cfg.mt5_path else mt5.initialize()):
        print(f"MT5 initialize failed: {mt5.last_error()}", file=sys.stderr)
        return 1
    try:
        symbol, _ = resolve_symbol(mt5, cfg.broker_symbol or cfg.symbol)
        if symbol is None:
            print("symbol not found", file=sys.stderr)
            return 1
        point = mt5.symbol_info(symbol).point
        deals = [d for d in (mt5.history_deals_get(datetime(2015, 1, 1), datetime.now() + timedelta(days=2)) or ())
                 if d.symbol == symbol]
        print(f"{len(deals)} deals in {symbol}, "
              f"{datetime.fromtimestamp(min(d.time for d in deals), timezone.utc):%Y-%m-%d} to "
              f"{datetime.fromtimestamp(max(d.time for d in deals), timezone.utc):%Y-%m-%d} (server clock)")
        commission, swap, fee = (sum(getattr(d, f) for d in deals) for f in ("commission", "swap", "fee"))
        nonzero = {f: sum(1 for d in deals if getattr(d, f) != 0) for f in ("commission", "swap", "fee")}
        print(f"commission total {commission}, swap total {swap}, fee total {fee}; deals with a non-zero value: {nonzero}\n")

        groups = {"in market": [], "out market": []}
        spreads, unmatched, slow, skipped = [], 0, 0, {}
        agree, checked = 0, 0
        for d in deals:
            if d.type not in (0, 1) or d.entry not in ENTRY:
                continue
            orders = mt5.history_orders_get(ticket=d.order)
            if not orders:
                unmatched += 1
                continue
            order, buy = orders[0], d.type == 0
            if order.time_done_msc - order.time_setup_msc > MAX_WAIT_MS:
                slow += 1
                continue
            if d.entry == 1 and d.reason in (REASON_SL, REASON_TP, REASON_SO):
                # The close order stores the fill price as its own price and no stop level, so these
                # fills cannot be measured. A margin stop-out is also not a trader's market order.
                skipped[d.reason] = skipped.get(d.reason, 0) + 1
                continue
            groups[f"{ENTRY[d.entry]} market"].append(
                ((d.price - order.price_current) if buy else (order.price_current - d.price)) / point)
            quote = quote_before(symbol, order.time_setup_msc)
            if quote is not None:
                checked += 1
                agree += abs(order.price_current - (quote[1] if buy else quote[0])) < point / 2
                spreads.append((quote[1] - quote[0]) / point)

        print(f"slippage in points (1 point = {point}), positive = worse. Model: {MODEL_IN} in, {MODEL_OUT} out")
        results = {name: stats(vals) for name, vals in groups.items()}
        for name, s in results.items():
            show(name, s)
        print(f"\ncross-check: price_current equals the tick quote at the request for {agree} of {checked} "
              f"deals still inside the tick history")
        if spreads:
            print(f"spread at those requests: median {np.median(spreads):.0f} points, p90 {np.percentile(spreads, 90):.0f}")
        print(f"not measured: {skipped.get(REASON_SL, 0)} stops, {skipped.get(REASON_TP, 0)} targets (level not stored), "
              f"{skipped.get(REASON_SO, 0)} margin stop-outs, {slow} orders that waited over {MAX_WAIT_MS // 1000} s, "
              f"{unmatched} with no order")
        record("fill_check", frames={}, params={"symbol": symbol, "model_in": MODEL_IN, "model_out": MODEL_OUT},
               results={"commission_total": commission, "swap_total": swap, "fee_total": fee,
                        "non_zero_deals": nonzero, "no_order": unmatched, "pending_skipped": slow,
                        "stop_target_stopout_skipped": {str(k): v for k, v in skipped.items()},
                        "tick_cross_check": [int(agree), checked], "slippage_points": results})
    finally:
        mt5.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
