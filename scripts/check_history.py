"""Check stored bars: unusual gaps, and whether weekly reopens fit the configured time zone.

The gold market reopens Sunday 18:00 New York time. If the broker zone and its summer
time are right, every normal weekly reopen converts back to that hour all year.
"""

import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

# shortcut: path hack instead of installing the package, switch to `pip install -e .` once scripts multiply
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from zxcv.core.clock import server_epoch_to_utc, utc_to_display  # noqa: E402
from zxcv.core.config import load_config  # noqa: E402
from zxcv.data.storage import Storage  # noqa: E402

DAILY_BREAK_MAX_S = 2 * 3600  # shorter gaps are the normal daily break


def main() -> int:
    cfg = load_config()
    ny = ZoneInfo("America/New_York")
    with Storage(cfg.db_path) as store:
        bar_sets = [d for d in store.list_datasets() if d["kind"] == "bars" and d["timeframe"] == "M1"]
        meta = bar_sets[-1]
        times = [row[0] for row in store.load_bars(meta["id"])]
    print(f"dataset {meta['id']}: {len(times)} M1 bars, broker zone {cfg.broker_timezone}")

    weekend, odd, reopen_hours = [], [], Counter()
    for prev, now in zip(times, times[1:]):
        gap = now - prev
        if gap <= DAILY_BREAK_MAX_S:
            continue
        before = datetime.fromtimestamp(prev, timezone.utc)  # server wall clock
        if gap >= 36 * 3600 and before.weekday() in (4, 5):
            opened = server_epoch_to_utc(now, cfg.broker_timezone).astimezone(ny)
            reopen_hours[(opened.strftime("%a"), opened.hour)] += 1
            weekend.append((now, opened))
        else:
            odd.append((prev, now, gap))

    print(f"\nweekly reopens: {len(weekend)}. New York local day and hour of each reopen:")
    for key, count in sorted(reopen_hours.items(), key=lambda kv: -kv[1]):
        print(f"  {key[0]} {key[1]:02d}:00  x{count}")
    print("\nother gaps over 2 hours (holidays, outages, early closes):")
    for prev, now, gap in odd:
        start = utc_to_display(server_epoch_to_utc(prev, cfg.broker_timezone), cfg.display_timezone)
        print(f"  {start:%Y-%m-%d %a %H:%M} Malaysia time, {gap / 3600:.1f} hours")
    return 0


if __name__ == "__main__":
    sys.exit(main())
