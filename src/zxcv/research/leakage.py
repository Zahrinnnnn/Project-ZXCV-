"""Future-data test for features.

Compute the features on all the data, then again on the data cut off at some earlier
point. If a feature used later data, the two disagree on rows before the cut.
"""

import numpy as np
import pandas as pd


class LeakageError(AssertionError):
    pass


def find_lookahead(compute, bars: pd.DataFrame, cuts: list[int]) -> list[tuple[int, str]]:
    """compute: function(bars) -> feature frame. cuts: row counts to cut the data at.

    Returns (cut, column) for every column whose earlier values changed.
    """
    full = compute(bars)
    problems = []
    for cut in cuts:
        part = compute(bars.iloc[:cut])
        for column in full.columns:
            before, after = part[column].to_numpy(), full[column].iloc[:cut].to_numpy()
            if before.dtype.kind in "fiu":
                same = np.allclose(before, after, rtol=1e-9, atol=1e-12, equal_nan=True)
            else:  # text labels such as regimes
                same = bool((before == after).all())
            if not same:
                problems.append((cut, column))
    return problems


def assert_no_lookahead(compute, bars: pd.DataFrame, cuts: list[int]) -> None:
    problems = find_lookahead(compute, bars, cuts)
    if problems:
        columns = sorted({column for _, column in problems})
        raise LeakageError(f"features use future data: {columns}")
