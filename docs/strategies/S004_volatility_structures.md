# S004: Volatility-driven trades (breakout straddle and limit fade)

**Version:** 0.1 (2026-11-27). **Status: approved by the user 2026-11-27 ("run both, I want to see"). BOTH STRUCTURES REJECTED at step 0 the same day.** See the result at the end.
**Follows:** PRD section 10, the twelve required items. Uses the V001 volatility forecast (passed) for distances.
**Search rule:** after S001 to S003 were rejected, no new idea without the user's say. The user asked for volatility-driven trades on 2026-11-27.

## 1. Market hypothesis

The V001 forecast says how far gold will move in the next 10 minutes. It does not say which way. Two ways to trade size without a direction guess:

- **A. Breakout straddle.** Pending orders on both sides of the price, at one forecast move away. The first one filled is the trade. It profits if gold keeps going past the trigger and loses when it whips back.
- **B. Limit fade.** Limit orders on both sides, at one forecast move away. It buys the dip and sells the rise, and aims at the starting price. It profits if gold oscillates and loses when it trends.

The two are opposite bets. The data so far lean toward B (variance ratio 0.94, 0.96, 0.90 at 5, 15, 60 minutes, S003 continuation negative at all holds) and against A (S002, S003). B has a large tail risk on trending days (2026 price spiked to about 5,600 in January and fell to about 3,430 by November). The test is whether either structure has a positive net payoff after costs.

Expected outcome, stated up front: A will probably fail, B might survive step 0 and then the tail risk matters. A fail is a valid result.

## 2. Required data

- M1 bars, dataset 3, research period only (2026-01-01 to 2026-06-30). Validation is not loaded in step 0.
- The V001 model, refitted at the start of each month on all earlier research bars (expanding window, first fit on January, so no forecast uses data after its own time). The strategy is therefore tested on 2026-02-01 to 2026-06-30, and January is training only.
- The bar `spread` field. Ticks are not used (too few).

## 3. Entry

- Decision times: every 10 minutes on the clock (bars at :00, :10, :20 and so on), only when no order or position is open.
- Reference price: the close of the decision bar T. Distance D = forecast per-minute volatility (V001 model for H = 10) times the square root of 10.
- **A:** buy stop at reference plus D, sell stop at reference minus D. A buy stop fills when the ask reaches the level, a sell stop when the bid reaches it. Both valid for the next 10 bars. The first to fill cancels the other.
- **B:** buy limit at reference minus D, sell limit at reference plus D. A buy limit fills when the ask falls to the level, a sell limit when the bid rises to it, and only if price trades through it by at least one point. Both valid for the next 10 bars. The first to fill cancels the other.
- Eligible only if: the spread state is normal (34 to 36 points), the time is not a no-trade window, `vol_state` is not abnormal, and D is at least 2 times the round-trip cost ($0.47), so the gate is open.
- One position at a time. All sessions. No session is chosen in advance.

## 4. Exit

- **A:** take profit at the fill price plus D (in the direction of the trade), stop loss at the fill price minus D, as orders that fill at their level. Otherwise close at market 10 minutes after the fill.
- **B:** take profit at the reference price. Stop loss at 2 D from the fill, against the trade. Otherwise close at market 10 minutes after the fill.
- Closing at market: a buy at the bid, a sell at the ask.

## 5. Stop-loss

As above. Stops and targets fill at their level (measured on the real account: 286 of 286, no slippage). A gap can skip a level, and this is not modelled. Stated as a limit.

## 6. Position sizing

Fixed 0.01 lot in any study. Results are in dollars per ounce per trade. Risk-based sizing is Phase 4.

## 7. Eligible regimes

`vol_state` low, normal or high. Abnormal is excluded. `trend_state` is not used.

## 8. Eligible sessions

All except the no-trade windows. Results are shown per session as a check, not a search.

## 9. Transaction-cost assumptions

| Item | Assumption |
|------|-----------|
| Spread | 34 points ($0.34). A buy fills at the ask and exits at the bid |
| Slippage | Stop-entry orders (A) fill at the level plus 5 points. Limit entries (B) fill at the level. Stop loss and take profit fill at the level. Market exits 8 points. Adaptive widening up to 4 times in fast markets applies to the market parts |
| Commission | 0.0 |
| Swap | 0.0 (holds are minutes) |

## 10. Invalidation criteria

Reject a structure, with no retuning, if any one holds:

1. Net average per trade (after all costs) is zero or negative, under the conservative same-bar rule (section 11).
2. The day-level t of the net average is below 3.0 (two structures are tested, so the bar is above 2.8).
3. Fewer than 1,000 trades.
4. The net average is negative in either half of the test span (February to March, April to June).
5. The 95% confidence interval of the net average includes zero.
6. Maximum drawdown in dollars per ounce exceeds 20 times the average win, or the worst single trade exceeds 15 times the average win (B especially).
7. The same structure with D set from the plain 60-minute volatility (no V001 forecast) does as well, in which case the forecast adds nothing.

## 11. Validation plan

0. **Step 0, research period.** M1 bars hide the path inside a minute. When one bar touches more than one level, the order is unknown. Two rules, both reported:
   conservative (the worse outcome for the strategy: if a bar touches both entry levels, count a loss of the stop distance plus costs; if a bar touches both the target and the stop, the stop is hit first) and optimistic (the better outcome). The **pass bar applies to the conservative rule**. If a structure fails conservative but passes optimistic, the verdict is "not resolved, needs tick data", not a pass.
   Report per structure: trades, fill rate of the placed orders, win rate, average win, average loss, net average, day-level t, maximum drawdown, worst trade, and by session and half (February to March, April to June).
1. **Validation.** Only for a structure that passes step 0 conservatively. Run once, no changes. Validation (2026-07-01 onward) is a second look, not unseen data.
2. **Uncertainty.** Resample whole days. t bar 3.0 in both periods.
3. **Forward test.** The only clean test is data after 2026-12-31 or a demo forward run. Nothing goes toward real money without it.

Each step saves a record in `results/` (code commit, data fingerprint, parameters, results).

## 12. Strategy version

S004 v0.1. Versions tried so far: 1 (both rejected). Fixed values: decision every 10 minutes, order life 10 bars, hold 10 minutes after fill, D equal to one forecast 10-minute move, stop 1 D (A) or 2 D (B), gate at 2 times cost, t bar 3.0, 1,000 trades. None are tuned.

## Known limits

- M1 bars hide the order of events inside a minute. The two same-bar rules bracket the truth but do not resolve it. Tick data (only from 2026-11-16) would.
- Slippage on stop-entry orders is not measured. 5 points is a guess from market-order fills.
- B can lose heavily on a one-way day. Eleven months of data contain few such days, so tail risk is under-measured.
- The V001 forecast was passed on the same year of data. No unseen data remains.
- Whether HFM accepts or changes pending orders and scalping is unchecked. The user must read the terms.
- A positive result would still need a forward test before real money.

## Result of step 0 (2026-11-27): BOTH REJECTED

`scripts/structure_study.py`, `research/volstructures.py`, record `results/2026-11-27_s004_volatility_structures_step0.json`. Test span 2026-02-01 to
2026-06-30 (121 days, 9,087 decision times for A, 8,532 for B after the gates). Forecast refitted monthly on earlier bars only. Numbers are dollars per ounce per trade.

| Structure, D from V001 | Filled of placed | Win rate | Avg win | Avg loss | Net per trade, conservative (t) | Net, optimistic (t) | Feb-Mar / Apr-Jun (conservative) |
|---|---|---|---|---|---|---|---|
| A breakout straddle | 5,883 of 9,087 | 40% | +4.59 | -4.69 | **-0.982** (-4.61) | -0.388 (-0.95) | -1.242 / -0.817 |
| B limit fade | 5,011 of 8,532 | 51% | +4.48 | -5.52 | **-0.451** (-2.71) | -0.432 (-2.64) | -0.355 / -0.515 |

Placebo with D from plain 60-minute volatility: A -1.012 (conservative), B -0.472. The forecast beats the plain version by about $0.03 and $0.02, which is small.
By session (conservative, V001): every session is negative for both structures. A is worst in the London and New York overlap (-1.16). B is least bad in London (-0.16).
Worst trade -36 (A) and -54 (B), maximum drawdown 5,901 and 2,721 dollars per ounce summed over about 5,000 trades, so the tail limits did not matter.

Reading: with a fixed round trip near $0.47, the net loss per trade of B (-$0.45) is about one cost. Before costs, B is close to zero. That is what a
random walk gives: no way of placing orders around the price, however well sized, earns before cost, and costs take the rest. A under the optimistic rule
also loses about one cost (-0.39). Under the conservative rule A loses more, but the optimistic rule is the nearer to B's behaviour, so the truth for A
sits between and neither is a pass. B is not sensitive to the ordering rule (the two differ by $0.02), so the rejection of B is not an artefact of M1 bars.
Volatility sizing worked as designed (the average win and loss are the same size, about $4.5, as D implies) and still could not make the price move our way.
Not retuned. Not tested: other multiples of D, other hold lengths, a stop for B other than 2 D. Tick data would settle A's ordering, but even the
optimistic rule does not pass. Under the stop rule, no new idea without the user's say.

## Audit of the simulator (2026-11-27)

Done after the user asked to debug S004. No code change, no bug found in the logic.
- Pure random walk, zero cost, 28,000 trades per structure: the simulator should give zero. It gave A +0.21 and B -0.29 when the generated price moved in 6-second steps, +0.07 and -0.10 at 1.5-second steps, +0.07 and -0.07 at 0.4-second steps. The bias shrinks as the steps shrink, so it comes from the generated price jumping over the order level (a fill at the level while the market is already past it), not from the simulator rules. With real gold the same effect exists at tick size and is partly what `SLIP_IN` stands for.
- Real research bars, same pipeline, costs set to zero: A conservative -0.386, A optimistic +0.115 (both about 0.08 standard error), B conservative -0.091, B optimistic -0.065 (standard error 0.09). So before costs B is zero and A is somewhere between -0.39 and +0.12, which is the same-bar ambiguity and not a clear positive. With real costs the run reproduced the recorded numbers exactly (A -0.982 and -0.388, B -0.451 and -0.432).
- Reading: the rejection stands under both rules. The result is a random walk before cost, minus cost.
