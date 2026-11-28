# S012: does trend or reversal have an edge? (v0.1, 2026-11-28)

Asked by the user. Direct measurement, no stops, no tuning.

## Question

After a bar of gold closes up or down, does the next bar of the same size continue (trend) or snap back
(reversal), by enough to pay the cost?

## Rule

- Bar sizes: M5, M15, M30, built from M1 (complete bars only, no-trade hours removed).
- Signal: the sign of (close minus open) of a finished bar.
- Trend trade: enter at the next bar's open in the same direction, exit at that bar's close.
- Reversal trade: same, opposite direction. (Reversal pnl is the exact negative of trend pnl before cost.)
- The next bar must start exactly one bar later (no gap).
- Two filters: all bars, and big moves only (bar move at least the trailing 80th percentile of the last 200 bars,
  using earlier bars only).
- Cut by session: tokyo, london, london_ny_overlap, new_york, off_hours.
- Cost: $0.47 per round trip (34 points spread, 5 in and 8 out slippage), taken from the real HFM history.
- Data: research period only (2026-01-01 to 2026-06-30). Validation is looked at only if something passes.

## Pass bar (fixed before running)

A cell (bar size, session, filter, direction) passes only if all of these hold:

1. At least 1,000 trades.
2. Average net pnl per trade above 0 after the $0.47 cost.
3. Day-level t above 3.3. 60 cells are tried, so the usual 2.0 would pass about 3 by luck. 3.3 is about p 0.001 per cell.
4. Both halves of the research period are positive net.

Always reported, passing or not: gross pnl per trade (before cost), so the reader sees how far from the cost it is.
Tries counted: 3 sizes x 5 sessions x 2 filters x 2 directions = 60. If none pass, rejected, final for this spec.
