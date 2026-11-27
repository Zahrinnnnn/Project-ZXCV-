# S010: Follow the first 5-minute candle of the hour

**Version:** 0.1 (2026-11-27). **Status: written and run the same day, signal supplied by the user. The pass bar is the S004 bar (approved) with the continuation-only rule below.**
**Follows:** PRD section 10, shortened. Same data, cost and gate rules as S004 and S009, with step 0 measuring the price effect first, as in S003.

## 1. The user's signal

"On every hour, the first 5-minute candle of the hourly candle must be a big candle. We scalp from the start of the second 5-minute candle. Example: at 8am Malaysia time (00:00 UTC), the first 5-minute candle is a hard bullish medium or big candle. After it closes and confirms, we bet that the next move follows."

Hypothesis: a large move in the first five minutes of an hour (new orders, data releases, session opens, hourly flows) continues for the next few minutes.
Related earlier result: S003 (deleted) tested continuation after a large 5-minute move at any time and found it negative (-$0.08 to -$0.24 at 3 to 10 minutes). This spec asks whether the start of the hour is different. A fail is a valid result.

## 2. Data

M1 bars, dataset 3, research period 2026-01-01 to 2026-06-30 only. Candles are built from the M1 bars (complete five-minute blocks only). Hours are UTC hours (broker time is a whole number of hours away, so the boundaries match). Validation is not loaded.

## 3. Definitions (fixed now, not tuned)

- **First candle:** the five-minute candle that opens at minute :00 of an hour, every hour of the day, all sessions.
- **Direction:** the sign of its body (close minus open). A zero body gives no signal.
- **Size:** the absolute body divided by the standard deviation of five-minute bodies over the 288 candles before it (one day, known before :00). Two levels are run: **medium** at 1.0 or more and **big** at 2.0 or more.
- **Entry:** at the open of the minute :05 bar (the start of the second candle), in the direction of the first candle. A buy pays the ask, a sell the bid.
- **Exit:** at the open of the bar 5, 10 or 15 minutes after entry. All three are run.
- No stop and no target in step 0: it measures the price effect, then takes the cost off.
- Not traded if: the spread state is abnormal at the entry bar, the candle, entry or exit sits in a no-trade window (rollover, Friday close, Sunday open), or a closure falls inside the span.

## 4. Cost

Round trip $0.47 (spread 34 points plus 5 in and 8 out slippage). Commission and swap 0.

## 5. Pass bar (fixed now)

The only direction tested is **continuation**, as the user specified. Reversal is printed as a number but cannot count as a pass. Six cells (2 sizes x 3 holds). A cell is rejected, no retuning, unless all hold:
1. Net per trade after cost above zero.
2. Day-level t of the net average above 3.0 (six looks, so above the usual 2.0).
3. At least 1,000 trades. Fewer is "not enough data", not a pass.
4. Net positive in both halves (January to March, April to June).
5. Gross continuation above the 95th percentile of the random-direction placebo (same trades, random sign, 1,000 draws).
The 24 hours and the five sessions are reported, not selected. A result that holds only in one chosen hour is not a pass.

## 6. Limits

- 11 months of M1 bars. One broker.
- The big level has few trades per half year. It may end as "not enough data".
- Candles from M1 bars. The order of the first minutes inside a candle is not an issue (no stops in step 0).
- A pass would still need validation (2026-07-01 onward, a second look since 2026 is not unseen) and a forward test.
- Versions tried: 1.

## 7. Result (2026-11-27, research period, step 0)

Record: `results/2026-11-27_s010_hourly_first_candle_step0.json`. Script: `scripts/hourcandle_study.py`. Cost $0.47.

| Level | Hold | Trades | Gross | Net | Day t | Halves | Placebo p95 |
|-------|------|--------|-------|-----|-------|--------|-------------|
| medium | 5 | 825 | +0.024 | -0.446 | -1.24 | -0.56 / -0.35 | +0.47 |
| medium | 10 | 825 | +0.322 | -0.148 | -0.16 | -0.13 / -0.16 | +0.70 |
| medium | 15 | 825 | +0.260 | -0.210 | +0.24 | -0.23 / -0.19 | +0.81 |
| big | 5 | 202 | +0.139 | -0.331 | -1.06 | -0.61 / -0.07 | +0.89 |
| big | 10 | 202 | +0.815 | +0.345 | -0.05 | +0.12 / +0.55 | +1.40 |
| big | 15 | 202 | +1.078 | +0.608 | +0.38 | +0.73 / +0.49 | +1.84 |

**Rejected at step 0.** No cell passes. Medium has under 1,000 trades and a negative net in every cell. Big is positive net at 10 and 15 minutes, but on 202 trades the day-level t is near zero and the gross sits well under the random-direction placebo 95th percentile: it is noise at that sample size. Reversal is negative in every cell. By hour and by session the means swing from -$5.9 to +$2.7 on 4 to 79 trades each: noise, not selected.
Reading: the start of the hour is no different from the S003 finding. Gross continuation is small and positive but never clears cost or noise. Not run on validation (per the spec, only after a pass).

## 8. Version 0.2: 1:2 risk to reward instead of a fixed hold (2026-11-27, written before the run)

User request: "rather than hold do 1:2rr". Same signal, same two sizes, same entry (the :05 open, buy at ask plus 5 points, sell at bid minus 5 points). Only the exit changes. Versions tried becomes 2.

- **Stop (R):** half the first candle's body, measured from the entry price, against the trade. (Price going back through the middle of the first candle voids the idea.)
- **Target:** 2R in the trade's direction from entry. Stop and target fill at their level, no slippage (measured 286 of 286).
- **Time exit:** if neither is hit, exit at the market 60 minutes after entry (the chart the user showed ran about an hour). Exit pays 8 points slippage and the spread on a sell.
- **Skip:** R under one round-trip cost ($0.47), because a target under twice cost is below the gate minimum. Also all the skips in section 3.
- **Same-bar rule:** a bar that touches both levels counts as the stop (conservative). The optimistic rule is printed, not used for the verdict.
- **Net:** the result of each trade already includes spread and slippage (they are in the entry and exit prices). No second cost is taken off.
- **Pass bar:** section 5 items 1 to 5, applied to two cells (medium, big), conservative rule. Item 5 is the placebo: the same hours with a random side, every draw re-simulated with the same R, 500 draws, net must beat the 95th percentile. The 1,000-trade floor stays, so medium (825 trades in v0.1, fewer after the R skip) cannot pass on count and would be reported as not enough data.
- Also printed: share of trades ending at target, stop and time, average R in dollars, how many were skipped.
- A random walk with 1:2 gives a target hit rate near 33% before cost, so the rule alone changes nothing about the edge. It only changes the shape (many small losses, fewer larger wins).

### Result of version 0.2 (2026-11-27, research period, step 0)

Record: `results/2026-11-27_s010_v02_rr_step0.json`. Script: `scripts/hourcandle_rr_study.py`. Net includes all costs.

| Level | Trades | Net per trade | Day t | Halves (Jan-Mar / Apr-Jun) | Placebo p95 | Ends: target / stop / time |
|-------|--------|---------------|-------|----------------------------|-------------|----------------------------|
| medium | 807 | -0.022 | +1.18 | +0.32 / -0.33 | +0.06 | 31% / 67% / 2% |
| big | 201 | +0.219 | +0.28 | +0.53 / -0.07 | +0.60 | 31% / 62% / 6% |

**Rejected at step 0.** Under the 1,000-trade floor, t far under 3.0, one half negative in both cells, and big sits under the placebo bar. The optimistic same-bar rule gives the same net (-0.016, +0.219), so the bar-order rule is not the cause. Target is hit 31% of the time, about the one-in-three a random walk gives for 1:2, so the entry adds nothing to the hit rate. Not run on validation.
