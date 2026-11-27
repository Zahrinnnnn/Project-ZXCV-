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
