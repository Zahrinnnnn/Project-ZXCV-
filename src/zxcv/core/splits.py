"""Which research period a moment belongs to. Dates come from config, in UTC.

The "test" period is the final test. Nobody tunes or looks at results on it
until Phase 3 and an explicit human decision.
"""

from datetime import datetime

from zxcv.core.config import Config


def split_of(moment_utc: datetime, cfg: Config) -> str:
    day = moment_utc.date()
    if day < cfg.data_start:
        return "outside"
    if day <= cfg.research_end:
        return "research"
    if day <= cfg.validation_end:
        return "validation"
    return "test"
