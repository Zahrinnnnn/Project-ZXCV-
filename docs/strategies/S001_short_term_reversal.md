# S001: Short-term reversal after a large 1-minute move

**Version:** 0.1 DRAFT (2026-11-27). Not approved. No strategy code until the user approves.
**Follows:** PRD section 10, the twelve required items. Hypothesis C, applied at scalping hold times.

## 1. Market hypothesis

After an unusually large one-minute move in gold, part of the move reverses over the next one to five
minutes, because a burst of one-sided orders pushes the price past where it settles. The reversal may be
real but small. The test is whether it is larger than the cost of crossing the spread.

Why this and not a trend rule: the persistence tests found no trend at M1, M5, M15 or H1 (ROADMAP,
Phase 2). One result leans the other way (M5 validation rank correlation -0.036, t = -1.93, not
significant). That is a reason to look at reversal first, not evidence that it works.

Expected outcome, stated up front: it will probably fail. At a spread of $0.19 a typical 3-minute move is
$1.16, so a reversal edge of a few cents is invisible next to the cost. A rejected result is a valid result.

## 2. Required data

- M1 bars, dataset 3, research and validation periods only (2023 to 2025). The 2026 test period is not
  loaded. The loader refuses it.
- The bar `spread` field for cost. It correlates 0.9 with the tick spread.
- Not available: ticks for the research period (broker history starts 2026-07-08). So holds under one
  minute cannot be tested, and the path inside a bar is unknown.

## 3. Entry

- At the close of bar T, compute z = ret_1(T) divided by rv_60 of the bars before T (so the current bar is
  not in its own scale). Both come from `research/features.py`.
- If |z| >= K, enter AGAINST the move at the open of bar T+1: buy after a down move, sell after an up move.
  Buy at the ask (bar open + spread), sell at the bid (bar open).
- One position at a time. A signal while a position is open is skipped.
- K is 2 or 3. Fixed here, both reported, no other values tried.

## 4. Exit

- Close after H minutes at the open of bar T+1+H. H is 1, 3 or 5. Fixed here, no other values tried.
- Closing a buy is at the bid, closing a sell is at the ask, using the spread of the exit bar.

## 5. Stop-loss

- None in the gross study (section 11, step 1), so the raw edge is seen.
- In the backtest (step 2): a stop at 3 x ATR(14) on M1 from the entry price, checked against the bar high
  and low. It is assumed to fill at the stop price. That is optimistic in fast markets. Stated as a limit.

## 6. Position sizing

- Fixed 0.01 lot in the study. Results are in dollars per ounce so size does not matter yet.
- Risk-based sizing belongs to Phase 4. Not decided here.

## 7. Eligible regimes

- `vol_state` normal or high. Not low (no movement, spread dominates), not abnormal (spikes, news), not unknown.
- `trend_state` is not used. It failed testing.

## 8. Eligible sessions

- All sessions except the no-trade windows (rollover, Friday close, Sunday open: 3.2% of bars).
- Results are also shown per session, labelled exploratory. The London and New York overlap is the
  cheapest session, but it is not chosen in advance, to keep the number of comparisons down.

## 9. Transaction-cost assumptions

| Item | Assumption |
|------|-----------|
| Spread | Case 1: the bar's own spread (about 18 to 20 points in 2023 to 2025). Case 2: a flat 41 points, the November 2026 level |
| Slippage | Case 1: none. Case 2: 5 points on each side, a guess, flagged as unverified |
| Delay | Case 1: entry at the next bar open. Case 2: one extra minute |
| Commission | Unknown for this broker. Not included. The result reports the break-even commission instead |
| Swap | Not included. Holds are minutes |

Do NOT use the Case 1 spread alone to judge the strategy. The locked 2026 period costs about double.

## 10. Invalidation criteria

Reject the strategy, with no retuning, if any one holds:

1. In the research period, average gross move per trade (before spread) is below the Case 1 spread for
   every one of the 6 combinations of K and H.
2. In validation, net expectancy per trade is zero or negative for the combinations that passed research.
3. The result needs Case 1 costs to be positive and turns negative at Case 2.
4. Fewer than 1,000 trades in a period for the combination.
5. Net expectancy is positive overall but the 95% confidence interval includes zero.

## 11. Validation plan

1. **Gross study, research period only.** Average price change from entry to exit before any cost, per
   combination, with trade count. This is a measurement, not a backtest. If section 10 item 1 holds, stop here.
2. **Backtest, research period.** Net of costs, Cases 1 and 2, with the stop. Report expectancy per trade,
   win rate, average win and loss, profit factor, maximum drawdown, trade count, time in market, and results
   by session and by volatility state.
3. **Validation period, run once.** Only the combinations that pass step 2 in the research period. No
   parameter changes after seeing validation numbers.
4. **Uncertainty.** Confidence interval from resampling whole days, not single trades, since trades on
   one day are linked. Pass bar: t above 2.8 (six combinations were tried) in both periods.
5. **Walk-forward stability.** Net expectancy by month. A result that comes from a few months is rejected.
6. **Final test (2026).** Only after the strategy passes steps 1 to 5 and the user decides to open it.
   Run once. The result is accepted whether it is good or bad.

Each step saves a record in `results/` (code commit, data fingerprint, parameters, results).

## 12. Strategy version

S001 v0.1 (draft). Any change to a rule or a fixed value makes a new version and a new pass through section 11.
The number of versions tried is recorded, so the chance of a lucky result can be judged.

## Known limits

- M1 bars hide the path inside a minute. A stop or a quick reversal inside one bar cannot be seen.
- Entry at the next bar open assumes a fill with no delay in Case 1.
- The cent demo account's spreads may differ from a live account. Unchecked.
- Whether the broker allows or reprices scalping is unchecked. This needs the user's reading of the terms.
- Positive results in the data would still need a forward test before any real money.
