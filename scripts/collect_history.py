"""Download recent bars and ticks into the local database. Read-only on the broker side."""

import argparse
import sys
from datetime import date, datetime, timezone
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import MetaTrader5 as mt5  # noqa: E402

from zxcv.core.config import ConfigError, load_config  # noqa: E402
from zxcv.core.logging import setup_logging  # noqa: E402
from zxcv.data.historical import DataError, collect_bars, collect_ticks, session  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--timeframe", default="M1", help="M1 M5 M15 M30 H1 H4 D1")
    parser.add_argument("--bars", type=int, default=1000, help="closed bars to fetch, 0 to skip")
    parser.add_argument("--since", help="fetch all closed bars from this date (YYYY-MM-DD), or 'config' "
                        "for data_start in app.toml. Overrides --bars.")
    parser.add_argument("--tick-hours", type=float, default=1, help="hours of ticks, 0 to skip")
    args = parser.parse_args()
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    setup_logging(cfg.log_level)
    now = datetime.now(timezone.utc)
    try:
        with Storage(cfg.db_path) as store, session(mt5, cfg, now) as source:
            ids = []
            since = cfg.data_start if args.since == "config" else (
                date.fromisoformat(args.since) if args.since else None)
            if since is not None or args.bars > 0:
                ids.append(collect_bars(mt5, source, store, args.timeframe, args.bars, now, since))
            if args.tick_hours > 0:
                ids.append(collect_ticks(mt5, source, store, args.tick_hours, now))
            for dataset_id in ids:
                meta = store.get_dataset(dataset_id)
                print(f"dataset {dataset_id}: {meta['kind']} {meta['row_count']} rows")
    except DataError as exc:
        print(f"data error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
