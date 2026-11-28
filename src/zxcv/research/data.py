"""Load stored bars as a DataFrame for research, indexed by UTC time.

The final-test period cannot be loaded here. It stays locked until Phase 3 and an
explicit human decision, so research code cannot tune on it by accident.
"""

from datetime import date

import pandas as pd

from zxcv.core.config import Config
from zxcv.data.storage import Storage

ALLOWED_PERIODS = ("research", "validation")
COLUMNS = ["open", "high", "low", "close", "tick_volume", "spread", "real_volume"]


class ResearchDataError(ValueError):
    pass


def _bounds(cfg: Config) -> dict[str, tuple[pd.Timestamp, pd.Timestamp]]:
    day = pd.Timedelta(days=1)
    start = pd.Timestamp(cfg.data_start, tz="UTC")
    research_end = pd.Timestamp(cfg.research_end, tz="UTC") + day
    validation_end = pd.Timestamp(cfg.validation_end, tz="UTC") + day
    return {"research": (start, research_end), "validation": (research_end, validation_end)}


def _utc_bars(store: Storage, dataset_id: int) -> pd.DataFrame:
    meta = store.get_dataset(dataset_id)
    if meta is None or meta["kind"] != "bars":
        raise ResearchDataError(f"dataset {dataset_id} is not a bars dataset")
    frame = pd.DataFrame(store.load_bars(dataset_id), columns=["time", *COLUMNS])
    if frame.empty:
        raise ResearchDataError(f"dataset {dataset_id} has no rows")
    # Broker clock to UTC with the broker's summer time. "raise" refuses any repeated or missing hour.
    wall = pd.to_datetime(frame.pop("time"), unit="s")
    frame.index = pd.DatetimeIndex(wall).tz_localize(
        meta["broker_timezone"], ambiguous="raise", nonexistent="raise").tz_convert("UTC")
    frame.index.name = "time_utc"
    if not frame.index.is_monotonic_increasing or frame.index.has_duplicates:
        raise ResearchDataError("bar times are not strictly increasing: run validate_data.py")
    return frame


def load_bars(store: Storage, dataset_id: int, cfg: Config, periods=("research",)) -> pd.DataFrame:
    locked = [p for p in periods if p not in ALLOWED_PERIODS]
    if locked:
        raise ResearchDataError(f"period {locked} is not available: only {ALLOWED_PERIODS} can be loaded")
    frame = _utc_bars(store, dataset_id)
    bounds = _bounds(cfg)
    keep = pd.Series(False, index=frame.index)
    for period in periods:
        start, end = bounds[period]
        keep |= (frame.index >= start) & (frame.index < end)
    return frame[keep.to_numpy()]


def load_range(store: Storage, dataset_id: int, cfg: Config, start: date, end: date) -> pd.DataFrame:
    """Bars of any timeframe between two UTC dates, inclusive, for studies with their own fixed periods (S016).
    Refuses any date after validation_end, so the locked period stays closed."""
    if end > cfg.validation_end:
        raise ResearchDataError(f"{end} is after validation_end {cfg.validation_end}: that period is locked")
    frame = _utc_bars(store, dataset_id)
    lo, hi = pd.Timestamp(start, tz="UTC"), pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)
    return frame[(frame.index >= lo) & (frame.index < hi)]


def load_daily(store: Storage, dataset_id: int, start: date, end: date) -> pd.DataFrame:
    """Daily bars between two broker-local dates, inclusive, as UTC-indexed rows. For the slow-horizon studies (S008), which
    use their own fixed periods, not the config split. Never use it to look at a period before its step is allowed."""
    meta = store.get_dataset(dataset_id)
    if meta is None or meta["kind"] != "bars" or meta["timeframe"] != "D1":
        raise ResearchDataError(f"dataset {dataset_id} is not a D1 bars dataset")
    frame = pd.DataFrame(store.load_bars(dataset_id), columns=["time", *COLUMNS])
    if frame.empty:
        raise ResearchDataError(f"dataset {dataset_id} has no rows")
    wall = pd.to_datetime(frame.pop("time"), unit="s")
    local = pd.DatetimeIndex(wall).tz_localize(meta["broker_timezone"], ambiguous="raise", nonexistent="raise")
    frame.index = local.tz_convert("UTC")
    frame.index.name = "time_utc"
    if not frame.index.is_monotonic_increasing or frame.index.has_duplicates:
        raise ResearchDataError("bar times are not strictly increasing")
    days = pd.Series(local.date, index=frame.index)
    return frame[((days >= start) & (days <= end)).to_numpy()]
