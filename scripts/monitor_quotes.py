"""Watch live quotes for a while and store every change. Read-only on the broker side."""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import MetaTrader5 as mt5  # noqa: E402

from zxcv.core.config import ConfigError, load_config  # noqa: E402
from zxcv.core.logging import setup_logging  # noqa: E402
from zxcv.data.collector import monitor_quotes  # noqa: E402
from zxcv.data.historical import DataError, session  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--stale-after", type=float, default=30, help="seconds without a new quote")
    args = parser.parse_args()
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    setup_logging(cfg.log_level)
    try:
        with Storage(cfg.db_path) as store, session(mt5, cfg, datetime.now(timezone.utc)) as source:
            summary = monitor_quotes(mt5, source, store, args.seconds, stale_after_s=args.stale_after)
    except DataError as exc:
        print(f"data error: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    sys.exit(main())
