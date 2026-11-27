# S011: Catch the run (A: ride a move that is underway, B: straddle sized by V001)

**Version:** 0.1 (2026-11-28, written before any run). Requested by the user after charts of hour-long gold moves ("find a way how do we catch that moves", then "both").
**Follows:** PRD section 10, shortened. Same data, costs and gate rules as S004, S009 and S010.

## 1. Hypothesis

Big hour-scale moves are worth $20 to $55 against a $0.47 round-trip cost, so cost no longer decides the result. Direction does. Two ways to catch a run without predicting its start:
- **A, ride:** once the last 15 minutes moved far more than normal, enter in that direction and trail a stop, so a few long runs pay for many small stops.
- **B, straddle:** V001 says a big move is likely (size, not direction). Put a buy stop and a sell stop outside the range and trail whichever fills.

Related earlier results: S002 and S003 (no continuation at 3 to 15 minutes), S004 A (breakout straddle at 10 minutes, -$0.98 per trade), variance ratio 0.90 to 0.96 at 1 to 30 minutes (slight reversal). Expected: reject. A reject is a valid result.

## 2. Data

M1 bars, dataset 3, research period only (2026-01-01 to 2026-06-30). Validation is not loaded. B needs a month of history for V001, so B trades start 2026-02-01 (same monthly refit as S009, horizon 30 minutes). A needs 144 earlier candles, so it starts about 2026-01-02. Bars are bid prices, the ask is bid plus the bar's spread.

## 3. Definitions (fixed now, not tuned)

Shared exit, both strategies:
- **R** is the stop distance. The stop starts R from the entry price against the trade and trails R behind the best price reached (best bid high for a buy, best ask low for a sell). It only moves in the trade's favour. It moves after a bar ends, so a bar cannot lift the stop and hit it in the same bar.
- Stop fills at its level, no slippage (measured 286 of 286), or at the bar's open if the bar opened past it (a gap). No target.
- Time exit at the open 120 minutes after the entry bar, at market, 8 points slippage plus the spread on a sell.
- Not traded if a closure sits inside the 120 minutes, the entry bar is in a no-trade window, or the spread is abnormal there. One position at a time. A trade whose R is under one round-trip cost ($0.47) is skipped.
- Net per trade includes all costs (they are in the entry and exit prices).

**A, ride:**
- Move15 = close of a 5-minute candle minus the open of the candle two before it (15 minutes). z = move15 over the standard deviation of move15 over the 288 earlier 5-minute steps (earlier data only).
- Trigger at a 5-minute candle close when |z| is 2.5 or more. Enter at the open of the next minute, in the move's direction: buy at ask plus 5 points slippage, sell at bid minus 5 points.
- R = half of |move15|.

**B, straddle:**
- A decision every 30 minutes (:00 and :30). D = V001 forecast of per-minute volatility over the next 30 minutes (monthly refit on earlier bars) times the square root of 30. Eligible if the spread is normal, not a no-trade window, and D is at least 2 times the round-trip cost.
- A buy stop at close plus D and a sell stop at close minus D, both live for the next 30 minutes. The first to trigger fills (a buy when the ask reaches the level, a sell when the bid reaches it, at the level or the bar open if it gapped past, plus 5 points slippage). The other is cancelled.
- R = D. If both levels are touched in the same bar it counts as a stop-out: a loss of R.
- Printed only, not part of the bar: the same structure with D set to the median D (shows whether V001 adds anything).

## 4. Pass bar (fixed now)

For each strategy, rejected unless all hold:
1. Net per trade after cost above zero.
2. Day-level t of the net average above 3.0.
3. At least 300 trades. (The 1,000 floor of S004 does not fit a trigger this selective. Set before the run. Fewer is "not enough data", not a pass.)
4. Net positive in both halves (Jan to Mar and Apr to Jun for A. Feb to Mar and Apr to Jun for B).
5. A only: net above the 95th percentile of the random-direction placebo (same triggers, random side, every draw re-simulated, 200 draws). B has no direction call, so no side placebo applies.

Hours and sessions are reported, not selected.

## 5. Limits

- 5 to 6 months of M1 bars. One broker.
- The wins of a trailing stop come from a few runs. With a few hundred trades the average is dominated by a handful, so t is the guard.
- Stop-entry slippage is a guess. The trail is checked on one-minute bars.
- A pass would still need validation (a second look, since 2026 is not unseen) and a forward test.
- Versions tried: 1.

## 6. Result (2026-11-28, research period, step 0)

Record: `results/2026-11-27_s011_trend_run_step0.json` (the file date is the day the run started). Script: `scripts/trendrun_study.py`. Cost $0.47. Net includes all costs.

| | Trades | Net per trade | Day t | Halves | Win rate | Avg win / loss | Other |
|---|--------|---------------|-------|--------|----------|----------------|-------|
| A ride | 620 (of 1,025 triggers) | -1.096 | -0.47 | -1.66 / -0.50 | 32% | +14.21 / -8.38 | placebo p95 +0.31, reversed side -0.39 (printed) |
| B straddle | 1,696 | -0.485 | +0.69 | -0.51 / -0.47 | 37% | +10.74 / -7.05 | one both-levels bar, constant D -1.25 (printed) |

**Both rejected at step 0.** A loses more than a random side would, so following a 15-minute move is no better than a coin and a little worse. B loses about half a dollar per trade with a 37% win rate. The day-level t of B is positive only because days with few trades weigh as much as busy days, while the trade-level mean is negative. Using V001 for D beats a constant D by $0.76 per trade, so the forecast helps the sizing but nothing pays for the whipsaw fills. Top five trades are 3 to 7% of the total, so the result is not driven by one outlier. Not run on validation.
