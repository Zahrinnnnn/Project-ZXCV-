"""Session labels in each city's own local time, so summer time is handled by the time zones.

These hours are conventional definitions, not measured effects. Whether a session
matters for any strategy is something to test, not assume (PRD section 10, hypothesis D).
The no-trade flags only mark times when quotes are thin or the market is opening or
closing. A strategy decides whether to use them.
"""

import numpy as np
import pandas as pd

# Local opening hours as (start, end) minutes after midnight, weekdays only.
TOKYO = ("Asia/Tokyo", 9 * 60, 15 * 60)
LONDON = ("Europe/London", 8 * 60, 16 * 60 + 30)
NEW_YORK = ("America/New_York", 8 * 60, 17 * 60)

# New York local times. The daily break is 17:00 to 18:00.
ROLLOVER_FROM, ROLLOVER_TO = 16 * 60 + 45, 18 * 60 + 15  # 15 minutes either side of the break
FRIDAY_CLOSE_FROM = 16 * 60  # the last hour before the weekly close
SUNDAY_OPEN_TO = 19 * 60     # the first hour after the weekly reopen at 18:00

MONDAY_TO_FRIDAY = 5  # pandas day numbers 0 to 4 are Monday to Friday


def _local(index: pd.DatetimeIndex, tz: str) -> tuple[np.ndarray, np.ndarray]:
    local = index.tz_convert(tz)
    return (local.hour * 60 + local.minute).to_numpy(), local.day_of_week.to_numpy()


def _open(index: pd.DatetimeIndex, hours: tuple[str, int, int]) -> np.ndarray:
    tz, start, end = hours
    minutes, weekday = _local(index, tz)
    return (minutes >= start) & (minutes < end) & (weekday < MONDAY_TO_FRIDAY)


def label_sessions(index: pd.DatetimeIndex) -> pd.DataFrame:
    """Columns: session (tokyo, london, new_york, london_ny_overlap, off_hours) and no_trade."""
    in_tokyo, in_london, in_ny = _open(index, TOKYO), _open(index, LONDON), _open(index, NEW_YORK)
    session = np.select(
        [in_london & in_ny, in_london, in_ny, in_tokyo],
        ["london_ny_overlap", "london", "new_york", "tokyo"], default="off_hours")

    minutes, weekday = _local(index, NEW_YORK[0])
    no_trade = (
        ((minutes >= ROLLOVER_FROM) & (minutes < ROLLOVER_TO))
        | ((weekday == 4) & (minutes >= FRIDAY_CLOSE_FROM))
        | ((weekday == 6) & (minutes >= 18 * 60) & (minutes < SUNDAY_OPEN_TO))
    )
    return pd.DataFrame({"session": session, "no_trade": no_trade}, index=index)
