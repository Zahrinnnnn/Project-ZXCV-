"""Safe entry point. Phase 0 can only start in research or simulation mode."""

import logging
import sys

from zxcv.core.config import ConfigError, load_config
from zxcv.core.logging import setup_logging


def main() -> int:
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    setup_logging(cfg.log_level)
    logging.getLogger("zxcv").info(
        "startup", extra={"fields": {"mode": cfg.mode, "symbol": cfg.symbol}}
    )
    print(f"ZXCV started in {cfg.mode.upper()} mode. No order code exists in this build.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
