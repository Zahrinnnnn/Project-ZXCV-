# S007: Random-walk strategies (R1 benchmark, R2 deviation trader, R3 break-even accuracy)

**Version:** 0.1 (2026-11-27). **Status: approved by the user 2026-11-27 ("all 3"). Spec fixed before any code.**
**Follows:** PRD section 10, shortened. Same data, costs, gates, forecast and simulator rules as S004 (`docs/strategies/S004_volatility_structures.md`).
**Search rule:** the user asked for these on 2026-11-27, so the stop rule is lifted for this one spec.

## 1. Hypothesis

On a true random walk no entry rule earns before cost, so there is nothing to find by assuming one. The only open question is whether gold is *not* a random walk at some times, and whether we can tell when.

- **R1 benchmark.** Random side, fixed target and stop, volatility-scaled by V001. It is the null: it must lose about one cost per trade. Its distribution over many random draws is the bar R2 must beat.
- **R2 deviation trader.** Measure how random the last 6 hours were (variance ratio at 5 minutes). When clearly below 1 (moves reversed), fade the last 10-minute move. When clearly above 1 (moves continued), follow it. Otherwise do nothing.
- **R3 break-even accuracy.** Not a trader. A table of how often a direction call must be right, at each forecast size D, to pay the $0.47 cost. It sets how good any future signal must be.

## 2. Data and method

M1 bars, dataset 3, research period only, test span 2026-02-01 to 2026-06-30. D = V001 forecast per minute (refitted monthly on earlier bars only) times root 10. Decision every 10 minutes on the clock, one position at a time. Eligible only if spread is normal, not a no-trade window, `vol_state` not abnormal, and D at least 2 times the $0.47 cost. Validation is not loaded.

## 3. Trade (R1 and R2)

Market entry at the close of the decision bar: a buy at the ask (bid plus bar spread) plus 5 points, a sell at the bid minus 5 points. Take profit at entry plus D, stop at entry minus D (in the trade's direction), both fill at their level. Otherwise close at the open of the bar 11 after the decision bar, with 8 points slippage. When one bar touches both levels the order is unknown, so both rules are reported: conservative (stop first) and optimistic (target first). The pass bar uses conservative.

## 4. R2 signal (fixed now, not tuned)

Variance ratio VR = variance of overlapping 5-minute changes divided by 5 times the variance of 1-minute changes, over the 360 M1 bars ending at the decision bar, blank if a closure sits in the window. The standard error of VR at this size is about 0.12, so the bands are about 1.7 standard errors.
- VR below 0.80: trade against the sign of the last 10-minute change (fade).
- VR above 1.20: trade with it (follow).
- Otherwise, or a zero change, no trade.

## 5. R1 benchmark

Same decision times and gates as R2 with every eligible decision traded, side drawn at random. 20 seeds (1 to 20). Report the mean net per trade and the 95th percentile of the mean across seeds.

## 6. Pass bar for R2 (fixed now)

Reject, no retuning, unless all hold under the conservative rule:
1. Net per trade after cost above zero.
2. Day-level t above 3.0.
3. At least 1,000 trades. Fewer is "not enough data", not a pass.
4. Positive in both halves (February to March, April to June).
5. Net above R1's 95th percentile (the random-side benchmark at the same costs).
Fade and follow are two looks, so they are also reported separately. A pass only unlocks validation, run once.
R1 is a benchmark and has no pass bar. It is a sanity check on the simulator: its mean should be near minus one cost.

## 7. R3 table

For each tenth of the forecast D, with target and stop both D and a cost C of $0.47, the break-even hit rate is 0.5 + C / (2 D), ignoring time exits. Reported next to the realized R1 and R2 hit rates (a trade that reaches its target before its stop). This is arithmetic, not a test.

## 8. Limits

- M1 bars hide the order inside a minute (the two rules bracket it). 11 months of data, one broker, no unseen data.
- Time exits mean the R3 formula is approximate.
- V001 was passed on the same year of data.
- A positive R2 result would still need validation and a forward test before real money. It would not mean a random walk was beaten. It would mean gold was not one at those times.
- Versions tried: 0.
