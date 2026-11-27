# S002: Breakout after a quiet spell (compression breakout)

**Version:** 0.1 (2026-11-27). Approved by the user the same day. **Status: REJECTED at step 0 on 2026-11-27.** See the result at the end.
**Follows:** PRD section 10, the twelve required items. Hypothesis B, applied at holds of 5 to 15 minutes.
**Search rule:** this is idea B, the last scheduled idea. After it, stop and rethink (see S001 section 12).

## 1. Market hypothesis

After gold trades in an unusually narrow range, the first move out of that range continues for a few minutes,
because the quiet spell stored up orders and the break sets them off. The move may be real but small. The test is
whether the continuation beats the cost of the trade.

Why this and not more reversal: S001 found a reversal after sharp drops (about $0.04) and no continuation anywhere
in the persistence tests at M1, M5, M15 and H1. This hypothesis is different: it looks for a continuation only after
a quiet spell, not trendiness in general. It could fail for the same reason as before.

Expected outcome, stated up front: it will probably fail. A fail is a valid result.

## 2. Required data

- M1 bars, dataset 3, research and validation periods only. The 2026 period is not loaded (the loader refuses it).
- The bar `spread` field, for cost and the spread gate. Ticks are not used (none exist before 2026-07-08).

## 3. Entry

- Range: the highest high and lowest low of the 30 bars before bar T (bar T not included). Width = range high minus range low,
  divided by the close of bar T-1.
- Compression: width is at or below the 20th percentile of the same width over the previous 28,800 bars (about 21 trading
  days), refreshed every 60 bars, from earlier bars only (same method as `research/regimes.py`).
- Breakout: the close of bar T is above the range high (buy) or below the range low (sell). Enter at the open of bar T+1.
  Buy at the ask (open plus the bar spread), sell at the bid (open).
- Eligible only if: the spread gate is open for that hold (`research/spread_gate.py`, 2 times cost, slippage as set there),
  the time is not a no-trade window, and `vol_state` is not abnormal.
- One position at a time. A signal while a position is open is skipped.

## 4. Exit

- Close after H minutes at the open of bar T+1+H. H is 5, 10 or 15. Fixed here, no other values tried.
- Closing a buy is at the bid, closing a sell at the ask, using the spread of the exit bar.

## 5. Stop-loss

- None in the gross study (section 11, step 0), so the raw edge is seen.
- In a backtest (step 2): a stop at the opposite side of the range, checked against the bar high and low, assumed to fill at
  the stop price. Optimistic in fast markets. Stated as a limit.

## 6. Position sizing

- Fixed 0.01 lot in any study. Results are in dollars per ounce. Risk-based sizing is Phase 4.

## 7. Eligible regimes

- `vol_state` low, normal or high is allowed by the compression rule itself. Abnormal is excluded. `trend_state` is not used.

## 8. Eligible sessions

- All sessions except the no-trade windows. Results are also shown per session, labelled exploratory. No session is chosen in advance.

## 9. Transaction-cost assumptions

| Item | Assumption |
|------|-----------|
| Spread | Case 1: the bar's own spread (about 18 to 20 points in 2023 to 2025). Case 2: a flat 41 points, the November 2026 level |
| Slippage | 5 points a side as the fixed guess, and the adaptive version as sensitivity. Both are unmeasured |
| Delay | Entry at the next bar open. One extra minute as sensitivity |
| Commission | Unknown for this broker. Not included. The result reports the break-even commission |
| Swap | Not included. Holds are minutes |

Do not judge the strategy on Case 1 alone. The locked 2026 period costs about double.

## 10. Invalidation criteria

Reject the strategy, with no retuning, if any one holds:

1. In the research period, no hold shows an average continuation (signed with the breakout, before cost) above the Case 1 round-trip cost.
2. In validation, the net expectancy is zero or negative for the holds that passed research.
3. Positive at Case 1 costs and negative at Case 2.
4. Fewer than 1,000 trades in a period for the hold.
5. The 95% confidence interval of the net expectancy includes zero.
6. The placebo (random direction on the same bars) shows a result as large as the strategy's.

## 11. Validation plan

0. **Gross study, research period only.** For each hold (5, 10, 15): the number of trades, and the average price change from
   entry to exit, signed with the breakout direction, before any cost, with a day-level t statistic. Pass bar, written now:
   the average continuation must exceed **$0.29** (research median spread of 19 points plus 5 points of slippage each side)
   with t above 2.8, at one or more holds, and at least 1,000 trades. If not, S002 is rejected here and no backtest is built.
   Validation and 2026 are not loaded.
0b. **Placebo.** The same eligible bars with a random direction, 100 draws. The strategy's average must sit above the
   placebo's 95th percentile. This catches a drift in gold that any direction rule would pick up.
1. **Backtest, research period.** Net of costs, Cases 1 and 2, with the stop. Expectancy per trade, win rate, average win
   and loss, profit factor, maximum drawdown, trade count, time in market, results by session and volatility state.
2. **Validation period, run once.** Only holds that passed step 1. No parameter changes after seeing validation.
3. **Uncertainty.** Resample whole days, not trades. Pass bar t above 2.8 in both periods.
4. **Walk-forward stability.** Net expectancy by month. A result from a few months is rejected.
5. **Final test (2026).** Only after steps 0 to 4 pass and the user decides to open it. Run once, accepted good or bad.

Each step saves a record in `results/` (code commit, data fingerprint, parameters, results).

## 12. Strategy version

S002 v0.1. Any change to a rule or fixed value makes a new version and a new pass through section 11. The count of
versions tried is recorded. Versions tried so far: 1 (rejected). Fixed values: 30 bars range, 20th percentile,
28,800 bars history, holds 5, 10, 15, gate at 2 times cost, t bar 2.8. None are tuned.

After S002, the stop rule applies: stop and rethink. Rethinking could mean slower holds, a cheaper account, or not trading.

## Known limits

- M1 bars hide the path inside a minute. A stop or fast reversal inside one bar cannot be seen.
- Entry at the next bar open assumes a fill with no delay in Case 1.
- The cent demo account's spreads may differ from a live account. Unchecked.
- Whether the broker allows or reprices scalping is unchecked.
- Slippage is a guess. Real slippage needs demo fills (Phase 5).
- A positive result would still need a forward test before real money.

## Result of step 0 (2026-11-27): REJECTED

`scripts/breakout_study.py`, `research/breakout.py`, record `results/2026-11-27_s002_breakout_step0.json`. Research period
only (707,094 bars, 14,827 breakout signals before filters). The future-data test on the signal passes. Bar: continuation
above $0.29 with t above 2.8, at least 1,000 trades, above both placebos.

| Hold | Trades | Continuation (before cost) | t | Placebo 95th, random direction | Placebo 95th, random times |
|------|--------|----------------------------|---|------|------|
| 5 min | 3,965 | +$0.002 | +0.34 | +0.026 | +0.027 |
| 10 min | 5,786 | -$0.024 | -0.70 | +0.024 | +0.035 |
| 15 min | 6,070 | -$0.015 | +0.01 | +0.029 | +0.046 |

Reading: after a quiet spell, a break out of the range shows no continuation at all. The average is within a few cents
of zero and the t statistics are noise. Enough trades, so this is not a small-sample result. It is about $0.30 short
of the cost bar. The hypothesis is wrong on this data, not just too expensive. Not retuned. Validation and 2026 were not
loaded. Not tested: other lookbacks, other quiet-spell definitions, bar sizes above M1. Under the stop rule, S001 and
S002 are both rejected: stop and rethink. No new idea without the user's say.

### Rerun on live-account data (2026-11-27, user decision)

Research 2024-11-15 to 2025-06-30, cost bar $0.15 (live median spread of 5 points plus slippage). Signals 4,394, trades
2,537, 2,211 and 2,009 at holds 5, 10, 15. Continuation +$0.005 (t +1.13), +$0.017 (t +1.57), +$0.048 (t +1.94). All below
the bar, below the 95th percentile of both placebos ($0.05 to $0.13), and t under 2.8. Rejected again. The best
result so far, but not significant. Not retuned.
