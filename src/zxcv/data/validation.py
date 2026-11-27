"""Data checks. Pure functions: rows in, findings out. Nothing is deleted or fixed.

"problems" make a dataset not ok. "warnings" are reported only: duplicates, and
gaps, which include normal market closures such as weekends.
"""

GAP_SECONDS = 300  # a tick gap longer than this is reported; real gaps include market closures


def _result(problems: list[str], warnings: list[str], **stats) -> dict:
    return {"ok": not problems, "problems": problems, "warnings": warnings, **stats}


def validate_ticks(rows, gap_seconds: float = GAP_SECONDS) -> dict:
    """rows: (time_msc, bid, ask) in stored order."""
    count = backwards = duplicates = invalid = valid = gaps = 0
    largest_gap = spread_sum = 0.0
    spread_min = spread_max = None
    prev = None
    for time_msc, bid, ask in rows:
        count += 1
        if bid <= 0 or ask < bid:
            invalid += 1
        else:
            spread = ask - bid
            valid += 1
            spread_sum += spread
            spread_min = spread if spread_min is None else min(spread_min, spread)
            spread_max = spread if spread_max is None else max(spread_max, spread)
        if prev is not None:
            if time_msc < prev[0]:
                backwards += 1
            elif (time_msc, bid, ask) == prev:
                duplicates += 1
            gap = (time_msc - prev[0]) / 1000
            if gap > gap_seconds:
                gaps += 1
                largest_gap = max(largest_gap, gap)
        prev = (time_msc, bid, ask)

    problems, warnings = [], []
    if count == 0:
        problems.append("no rows")
    if backwards:
        problems.append(f"{backwards} ticks go back in time")
    if invalid:
        problems.append(f"{invalid} invalid or crossed quotes")
    if duplicates:
        warnings.append(f"{duplicates} duplicate ticks")
    if gaps:
        warnings.append(f"{gaps} gaps over {gap_seconds}s, largest {largest_gap}s")
    return _result(
        problems, warnings, rows=count, gaps=gaps, largest_gap_s=largest_gap,
        spread_min=spread_min, spread_max=spread_max,
        spread_mean=spread_sum / valid if valid else None,
    )


def validate_bars(rows, bar_seconds: int) -> dict:
    """rows: (time_epoch, open, high, low, close) in stored order."""
    count = backwards = duplicates = invalid = gaps = missing = 0
    largest_gap = 0
    prev_time = None
    for time_epoch, open_, high, low, close in rows:
        count += 1
        if min(open_, high, low, close) <= 0 or high < low or not (
            low <= open_ <= high and low <= close <= high
        ):
            invalid += 1
        if prev_time is not None:
            if time_epoch < prev_time:
                backwards += 1
            elif time_epoch == prev_time:
                duplicates += 1
            gap = time_epoch - prev_time
            if gap > bar_seconds:
                gaps += 1
                missing += gap // bar_seconds - 1
                largest_gap = max(largest_gap, gap)
        prev_time = time_epoch

    problems, warnings = [], []
    if count == 0:
        problems.append("no rows")
    if backwards:
        problems.append(f"{backwards} bars go back in time")
    if invalid:
        problems.append(f"{invalid} bars with invalid prices")
    if duplicates:
        warnings.append(f"{duplicates} duplicate bar times")
    if gaps:
        warnings.append(f"{gaps} gaps, {missing} missing bars, largest {largest_gap}s")
    return _result(problems, warnings, rows=count, gaps=gaps,
                   missing_bars=missing, largest_gap_s=largest_gap)
