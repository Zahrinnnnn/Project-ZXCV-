"""Collection and data-quality report for every stored dataset."""

from zxcv.core.clock import server_epoch_to_utc, utc_to_display
from zxcv.data.historical import TIMEFRAME_SECONDS
from zxcv.data.storage import Storage
from zxcv.data.validation import validate_bars, validate_ticks


def _when(epoch: int | None, meta: dict, display_tz: str) -> dict | None:
    if epoch is None:
        return None
    utc = server_epoch_to_utc(epoch, meta["broker_timezone"])
    return {"utc": utc.isoformat(), "display": utc_to_display(utc, display_tz).isoformat()}


def build_report(store: Storage, display_tz: str) -> list[dict]:
    report = []
    for meta in store.list_datasets():
        dataset_id = meta["id"]
        if meta["kind"] == "bars":
            quality = validate_bars(
                [r[:5] for r in store.load_bars(dataset_id)], TIMEFRAME_SECONDS[meta["timeframe"]])
        else:
            quality = validate_ticks([r[:3] for r in store.load_ticks(dataset_id)])
            for key in ("spread_min", "spread_mean", "spread_max"):
                if quality[key] is not None:  # price units to points
                    quality[key.replace("spread", "spread_points")] = round(quality[key] / meta["point"], 1)
        meta = {**meta, "start": _when(meta["start_epoch"], meta, display_tz),
                "end": _when(meta["end_epoch"], meta, display_tz)}
        if not meta["tz_verified"]:
            quality["warnings"].append("broker timezone was not verified against a live tick")
        report.append({"dataset": meta, "quality": quality})
    return report
