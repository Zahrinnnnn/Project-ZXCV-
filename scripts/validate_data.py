"""Print a collection and data-quality report. Exit 0 only if every dataset is ok."""

import json
import sys
from pathlib import Path

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.config import ConfigError, load_config  # noqa: E402
from zxcv.data.report import build_report  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402


def main() -> int:
    try:
        cfg = load_config()
    except ConfigError as exc:
        print(f"config error: {exc}", file=sys.stderr)
        return 2
    with Storage(cfg.db_path) as store:
        report = build_report(store, cfg.display_timezone)
    print(json.dumps(report, indent=2, default=str))
    return 0 if report and all(item["quality"]["ok"] for item in report) else 1


if __name__ == "__main__":
    sys.exit(main())
