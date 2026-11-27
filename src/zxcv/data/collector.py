"""Live quote monitor: polls the latest tick and stores every change."""

import logging
import time
from datetime import datetime, timezone

from zxcv.data.historical import Source, new_dataset
from zxcv.data.storage import Storage

log = logging.getLogger("zxcv.collector")
FLUSH_EVERY = 500


def monitor_quotes(mt5, source: Source, store: Storage, seconds: float, poll_s: float = 0.25,
                   stale_after_s: float = 30, clock=time.monotonic, sleep=time.sleep) -> dict:
    """Run for `seconds`. Returns counts. A stale event is one stretch with no new quote."""
    dataset_id = new_dataset(store, source, "quotes", datetime.now(timezone.utc))
    buffer: list[tuple] = []
    stored = polls = missed = stale_events = 0
    last_key = None
    start = last_change = clock()
    stalled = False
    try:
        while clock() - start < seconds:
            polls += 1
            tick = mt5.symbol_info_tick(source.symbol)
            if tick is None:
                missed += 1
            elif (tick.time_msc, tick.bid, tick.ask) != last_key:
                last_key = (tick.time_msc, tick.bid, tick.ask)
                last_change, stalled = clock(), False
                buffer.append((tick.time_msc, tick.bid, tick.ask, tick.last, tick.volume,
                               tick.flags, datetime.now(timezone.utc).isoformat()))
            if not stalled and clock() - last_change > stale_after_s:
                stale_events, stalled = stale_events + 1, True
                log.warning("stale quote", extra={"fields": {"seconds_without_quote": stale_after_s}})
            if len(buffer) >= FLUSH_EVERY:
                store.add_ticks(dataset_id, buffer)
                stored, buffer = stored + len(buffer), []
            sleep(poll_s)
    finally:
        if buffer:  # keep what was collected even if the run is interrupted
            store.add_ticks(dataset_id, buffer)
            stored += len(buffer)
    return {"dataset": dataset_id, "quotes": stored, "polls": polls,
            "missed_polls": missed, "stale_events": stale_events}
