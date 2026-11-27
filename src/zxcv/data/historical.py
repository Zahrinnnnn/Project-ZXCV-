"""Read-only history download from MT5 into storage.

Calls only initialize, shutdown, last_error, terminal_info, account_info,
symbol_info, symbols_get, symbol_info_tick, copy_rates_from_pos,
copy_rates_range and copy_ticks_range. No order calls.
"""

import logging
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from zxcv.broker.mt5_inspect import resolve_symbol
from zxcv.core.clock import offset_matches
from zxcv.core.config import Config
from zxcv.data.storage import Storage

log = logging.getLogger("zxcv.data")

TICK_CHUNK_HOURS = 168
TIMEFRAME_SECONDS = {"M1": 60, "M5": 300, "M15": 900, "M30": 1800, "H1": 3600, "H4": 14400, "D1": 86400}


class DataError(RuntimeError):
    pass


@dataclass(frozen=True)
class Source:
    company: str
    server: str
    symbol: str
    canonical: str
    point: float
    digits: int
    broker_timezone: str
    tz_verified: bool  # False also when the market is closed, so no fresh tick to compare


@contextmanager
def session(mt5, cfg: Config, now_utc: datetime):
    """Attach to the running terminal and check account and symbol. Always shuts down."""
    if not (mt5.initialize(path=cfg.mt5_path) if cfg.mt5_path else mt5.initialize()):
        raise DataError(f"MT5 initialize failed: {mt5.last_error()}")
    try:
        yield _source(mt5, cfg, now_utc)
    finally:
        mt5.shutdown()


def _source(mt5, cfg: Config, now_utc: datetime) -> Source:
    terminal, account = mt5.terminal_info(), mt5.account_info()
    if terminal is None or account is None:
        raise DataError("terminal or account info unavailable")
    if not terminal.connected:
        raise DataError("terminal is not connected to the broker")
    if cfg.expected_login is not None and account.login != cfg.expected_login:
        raise DataError("account login does not match ZXCV_MT5_LOGIN")
    if cfg.expected_server is not None and account.server != cfg.expected_server:
        raise DataError("account server does not match ZXCV_MT5_SERVER")
    name, candidates = resolve_symbol(mt5, cfg.broker_symbol or cfg.symbol)
    if name is None:
        raise DataError(f"symbol {cfg.symbol!r} not found or ambiguous: {candidates}")
    info = mt5.symbol_info(name)
    tick = mt5.symbol_info_tick(name)
    verified = tick is not None and offset_matches(tick.time, now_utc, cfg.broker_timezone)
    if not verified:
        log.warning("broker timezone not verified", extra={"fields": {"timezone": cfg.broker_timezone}})
    return Source(terminal.company, account.server, name, cfg.symbol, info.point, info.digits,
                  cfg.broker_timezone, verified)


def new_dataset(store: Storage, source: Source, kind: str, now_utc: datetime,
                timeframe: str | None = None) -> int:
    return store.create_dataset(
        kind=kind, company=source.company, server=source.server,
        broker_symbol=source.symbol, canonical_symbol=source.canonical,
        point=source.point, digits=source.digits,
        broker_timezone=source.broker_timezone, tz_verified=source.tz_verified,
        collected_at_utc=now_utc.isoformat(), timeframe=timeframe,
    )


def collect_bars(mt5, source: Source, store: Storage, timeframe: str, count: int,
                 now_utc: datetime, since: date | None = None) -> int:
    """Store closed bars: the latest `count`, or everything from `since` (a broker-clock date)."""
    if timeframe not in TIMEFRAME_SECONDS:
        raise DataError(f"timeframe {timeframe!r} is not one of {sorted(TIMEFRAME_SECONDS)}")
    frame = getattr(mt5, f"TIMEFRAME_{timeframe}")
    if since is None:
        # Start at position 1: position 0 is the bar still forming, which is not final.
        rates = mt5.copy_rates_from_pos(source.symbol, frame, 1, count)
    else:
        rates = _closed_bars_since(mt5, source.symbol, frame, TIMEFRAME_SECONDS[timeframe], since)
    if rates is None or len(rates) == 0:
        raise DataError(f"no bars returned: {mt5.last_error()}. Is the symbol in Market Watch?")
    rows = [
        (int(r["time"]), float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"]),
         int(r["tick_volume"]), int(r["spread"]), int(r["real_volume"]))
        for r in rates
    ]
    dataset_id = new_dataset(store, source, "bars", now_utc, timeframe)
    store.add_bars(dataset_id, rows)
    log.info("bars stored", extra={"fields": {"dataset": dataset_id, "rows": len(rows), "timeframe": timeframe}})
    return dataset_id


def _closed_bars_since(mt5, symbol: str, frame: int, bar_seconds: int, since: date):
    last = mt5.symbol_info_tick(symbol)
    if last is None:
        raise DataError("no current tick: is the symbol in Market Watch?")
    # Range ends at the broker's own latest tick time, so no timezone offset is assumed.
    end = datetime.fromtimestamp(last.time, tz=timezone.utc)
    start = datetime(since.year, since.month, since.day, tzinfo=timezone.utc)
    rates = mt5.copy_rates_range(symbol, frame, start, end)
    if rates is None or len(rates) == 0:
        return rates
    return rates[rates["time"] + bar_seconds <= last.time]  # drops the bar still forming


def collect_ticks(mt5, source: Source, store: Storage, hours: float, now_utc: datetime) -> int:
    """Store ticks for the last `hours` of the broker's own clock. Returns the dataset id."""
    last = mt5.symbol_info_tick(source.symbol)
    if last is None:
        raise DataError("no current tick: is the symbol in Market Watch?")
    # The range is built from the broker's own latest tick time, so no timezone offset is assumed.
    end = datetime.fromtimestamp(last.time, tz=timezone.utc)
    start = end - timedelta(hours=hours)
    dataset_id, total = None, 0
    # Fetched a week at a time so months of ticks never sit in memory at once.
    chunk_start = start
    while chunk_start < end:
        chunk_end = min(chunk_start + timedelta(hours=TICK_CHUNK_HOURS), end)
        ticks = mt5.copy_ticks_range(source.symbol, chunk_start, chunk_end, mt5.COPY_TICKS_ALL)
        if ticks is not None and len(ticks):
            rows = [
                (int(t["time_msc"]), float(t["bid"]), float(t["ask"]), float(t["last"]),
                 int(t["volume"]), int(t["flags"]), None)
                for t in ticks
            ]
            # Guard: if the data sits outside the requested range, the time assumption is broken.
            if rows[0][0] // 1000 < chunk_start.timestamp() - 1 or rows[-1][0] // 1000 > chunk_end.timestamp() + 1:
                raise DataError("returned ticks are outside the requested range")
            if dataset_id is None:
                dataset_id = new_dataset(store, source, "ticks", now_utc)
            store.add_ticks(dataset_id, rows)
            total += len(rows)
        chunk_start = chunk_end
    if total == 0:
        raise DataError(f"no ticks returned: {mt5.last_error()}. Try more hours.")
    log.info("ticks stored", extra={"fields": {"dataset": dataset_id, "rows": total}})
    return dataset_id
