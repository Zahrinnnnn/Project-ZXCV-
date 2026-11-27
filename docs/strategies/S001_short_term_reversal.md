# S001: Short-term reversal after a large 1-minute move

**Version:** 0.2 (2026-11-27). Approved by the user as "go with your suggestions". Changes from 0.1 are listed at the end.
**Status: v0.2 REJECTED at step 0 on 2026-11-27. v0.3 (with the spread gate) REJECTED at step 0 the same day, section 13.** Best tail reversal was $0.039 against a $0.19 spread. See ROADMAP Phase 3 and `results/2026-11-27_s001_shape_study.json`. Not retuned.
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
- Cost filter, fixed in advance: skip the trade unless the spread is at most 25% of ATR(14) of M1
  (`spread_to_atr` <= 0.25). Chosen from the cost profile: the London and New York overlap sits near 0.17,
  other sessions 0.35 or more. One value, not tuned.
- One position at a time. A signal while a position is open is skipped.
- K is 2 or 3. Fixed here, both reported, no other values tried.

## 4. Exit

- Close after H minutes at the open of bar T+1+H. H is 3, 5 or 10. Fixed here, no other values tried.
  (0.1 had 1, 3, 5. One minute pays the full spread for almost no movement. 10 is a little past "a few
  minutes" and the user can veto it.)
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

0. **Shape study, research period only.** No thresholds. Every eligible M1 bar goes into one of 10 buckets
   by its z (bucket edges are the research-period deciles). For each bucket, the average price change over
   the next 3, 5 and 10 minutes, before any cost, with a t statistic from day-level averages. One table shows
   whether the market reverses, continues or does nothing. Go on only if a tail bucket (the lowest or highest
   decile) shows a reversal larger than the Case 1 spread (about $0.19) at some H, with t above 2.8. If not,
   S001 is rejected here and no grid is run. Results are not reported for validation or 2026 at this step.
1. **Gross study of the 6 combinations, research period only.** Average price change from entry to exit
   before any cost, per combination, with trade count. A measurement, not a backtest. If section 10
   item 1 holds, stop here.
1b. **Placebo.** Random entries with the same trade count, hold times, eligible bars and costs. It should
   lose about the cost per trade. It checks the simulator: a result that beats the placebo in a broken
   simulator is a bug. A real edge must also beat the placebo's spread of results by chance.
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

S001 v0.2. Any change to a rule or a fixed value makes a new version and a new pass through section 11.
The number of versions tried is recorded, so the chance of a lucky result can be judged.
Versions tried so far: 2 (v0.1 was never run, v0.2 changed the holds before any result).

Stop rule for the search (decided 2026-11-27): S001, then idea B (compression breakout), then stop and
rethink. Rethinking could mean a slower timeframe, a different source of edge, or not trading. Idea A
(momentum) needs new evidence first. No new idea is started without the user's say.

Changes from 0.1: shape study added as step 0, placebo added as step 1b, holds changed from 1, 3, 5 to
3, 5, 10, cost filter added, stop rule added. Ticks are stored but not used: the broker has them only
from 2026-07-08, inside the locked period.

## Known limits

- M1 bars hide the path inside a minute. A stop or a quick reversal inside one bar cannot be seen.
- Entry at the next bar open assumes a fill with no delay in Case 1.
- The cent demo account's spreads may differ from a live account. Unchecked.
- Whether the broker allows or reprices scalping is unchecked. This needs the user's reading of the terms.
- Positive results in the data would still need a forward test before any real money.

## 13. Version 0.3: shape study with the spread gate (2026-11-27, written before it was run)

Asked for by the user: test S001 with the spread gate (`research/spread_gate.py`). v0.2 stays rejected.
This is a new try, so versions tried is now 3 (0.1 never run, 0.2 rejected, 0.3 below).

Change from 0.2, nothing else:
- A bar is eligible only if v0.2 eligibility holds AND the spread gate is open for that hold H
  (expected move at least 3 times the round-trip cost, spread normal against its own trailing day).
  The gate is computed per hold, from bars up to and including bar T. Gate numbers are the fixed ones in
  `spread_gate.py`. They are not tuned here.
- Bucket edges are the research-period deciles of z among the bars eligible for that hold.
- Cost bar: a tail bucket must reverse by more than the research median spread plus 5 points of slippage on
  each side. That is $0.29 at the median spread of 19 points. v0.2 used the spread alone ($0.19), so this
  bar is stricter. t above 2.8, same as before.
- Research period only. Validation and 2026 are not loaded.
- Sensitivity, reported and not a pass bar: the same table with the bar spread replaced by a flat 41 points,
  where the cost is $0.51.

Pass: a tail bucket beats $0.29 with t above 2.8 at some hold. Then and only then step 1 and on of section 11
run, and validation is opened once. Fail: S001 is rejected again, not retuned. Idea B stays next under the stop
rule, only if the user says so.

Expectation, stated up front: it will probably fail again. The gate picks bars where gold is moving more, and a
reversal grows with movement, so the dollar reversal may rise. Whether it rises past $0.29 is the test.

### Result of v0.3 (2026-11-27): REJECTED at step 0

`scripts/shape_study_gated.py`, record `results/2026-11-27_s001_v03_gated_shape.json`, research period only.
Bar to beat was $0.29. The best tail bucket reversed by $0.038 (3-minute hold, t = 2.92), about an eighth of the
cost. At 5 minutes $0.030, at 10 minutes $0.016 on the low tail. The high tail shows no reversal (negative at
10 minutes). At a flat 41 points the bar is $0.51 and the best tail is $0.016 to $0.027. The gate lifted the
dollar reversal by almost nothing ($0.039 in v0.2, $0.038 now), so selecting bigger-moving bars did not help.
Not retuned. Validation and 2026 were not loaded. Versions tried: 3. Idea B is next under the stop rule, only
if the user says so.

### Rerun at a 2 times gate (2026-11-27, asked for by the user)

The gate minimum was lowered from 3 to 2 times cost after the v0.3 result, so v0.3 was rerun. Nothing else changed
and the pass bar stayed $0.29 with t above 2.8. Still rejected. Best tail: $0.035 over 3 minutes (t 3.58), $0.029
over 5, $0.016 over 10. At a flat 41 points ($0.51 bar): $0.046 over 3 minutes (t 2.66), $0.032 over 5. The record
`results/2026-11-27_s001_v03_gated_shape.json` now holds the 2 times run. The 3 times run is in git history.
v0.2 was rerun unchanged and gave the same numbers ($0.039, t 3.97). The rerun at 2 was chosen after seeing the
3 times result, so it is a fourth look, not a clean new test.

### Rerun on live-account data (2026-11-27, user decision)

All research now uses the live account (research 2024-11-15 to 2025-06-30, validation to 2025-12-31). The cost bars
are recomputed from the live median spread (5 points). v0.2: best tail reversal $0.055 over 3 minutes against a $0.05
bar, t = +0.35 over 161 days, so not significant. v0.3: $0.050 against $0.15 (t +0.31). At a flat 41 points, $0.065
against $0.51. Rejected again. The reversal is the same size as on the demo data. With a third of the days, t cannot
reach 2.8. Not retuned. Validation and 2026 not loaded. The records in `results/` now hold the live runs.
