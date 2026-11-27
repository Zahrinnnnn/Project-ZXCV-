# S009: Volatility coin flip, all sessions

**Version:** 0.1 (2026-11-27). **Status: REJECTED at step 0 on 2026-11-27. Written and run the same day. The pass bar is copied word for word from S004 (approved 2026-11-27), with one addition for the coin: results are averaged over 20 seeds.** The user asked for it as "a real strategy to trade". Nothing can trade yet: no order code exists (Phase 5), so this is the step 0 test only.
**Follows:** PRD section 10, shortened. Same data, costs, gates, forecast and simulator as S004 and S007 R1.

## 1. Hypothesis

A random side with a target and a stop one forecast move D away cannot earn before cost on a random walk. It would earn only if the market is not a random walk at the times it trades, or if the cost is smaller than the loss it creates. The S007 R1 benchmark lost $0.39 per trade (about one cost). This spec asks the same thing per session and as a strategy with a pass bar: does any session, or the whole, clear zero after cost?
Expected outcome, stated up front: it loses about one cost per trade in every session. A fail is a valid result.

## 2. Data and method

M1 bars, dataset 3, 2026-02-01 to 2026-06-30. V001 forecast refitted monthly on earlier bars only. Validation (2026-07-01 onward) is loaded only if research passes. Decision every 10 minutes on the clock, all sessions, one position at a time. Eligible only if spread is normal, not a no-trade window, `vol_state` not abnormal, and D at least 2 times the $0.47 cost. D = forecast per-minute volatility times root 10.

## 3. Trade

Random side (seeds 1 to 20). Market entry at the close of the decision bar (buy at ask plus 5 points, sell at bid minus 5), target and stop both D away, time exit at the open of the bar 11 after the decision bar with 8 points of slippage. Same-bar ambiguity: conservative (stop first) and optimistic (target first). The bar uses conservative.
Because the side is random, a result belongs to the strategy, not to one draw. Net per trade is the mean over 20 seeds. The day-level t uses, for each day, the average over seeds of that day's mean pnl.

## 4. Pass bar (copied from S004, section 10)

Reject, no retuning, if any one holds, under the conservative rule:
1. Net average per trade (after all costs) is zero or negative.
2. The day-level t of the net average is below 3.0.
3. Fewer than 1,000 trades.
4. The net average is negative in either half of the test span (February to March, April to June).
5. The 95% confidence interval of the net average includes zero.
6. Maximum drawdown exceeds 20 times the average win, or the worst single trade exceeds 15 times the average win.
Sessions (Tokyo, London, overlap, New York, off hours) are reported, not selected.

## 5. Limits

- M1 bars hide the order inside a minute. The two rules bracket it.
- 11 months, one broker, no unseen data. A pass would still need validation and a forward test.
- A random side is not a signal. If it passes, the first suspect is a bug or a data quirk, not an edge.
- Versions tried: 1.

## Result of step 0 (2026-11-27): REJECTED

`scripts/coinflip_study.py`, `research/coinflip.py` (with the restored `volstructures.py` and `rwstrategies.py`), record `results/2026-11-27_s009_vol_coin_flip_step0.json`. Test span 2026-02-01 to 2026-06-30, 122 days, 12,808 eligible decision bars, median D $5.01, 20 seeds, about 9,000 trades per seed. Dollars per ounce per trade.

| | Conservative | Optimistic |
|---|---|---|
| Net per trade | **-0.392** (seeds -0.497 to -0.270) | -0.389 |
| Day-level t | -12.8 | -12.8 |
| 95% interval | -0.500 to -0.368 | -0.498 to -0.365 |
| Feb-Mar / Apr-Jun | -0.410 / -0.380 | -0.405 / -0.378 |
| Target reached before stop | 44.5% | 44.5% |

By session (conservative, net per trade): Tokyo -0.408 (2,388 trades), London -0.385 (2,170), overlap -0.326 (1,533), New York -0.432 (1,848), off hours -0.394 (1,088). Same under the optimistic rule.

Bar: net above zero, t above 3, both halves positive, interval excluding zero and the tail limits all fail. Only the trade count passes.
Reading: every session loses about one round-trip cost, as a coin flip on a random walk must. The overlap loses a little less (-0.33), because its larger moves make the fixed cost a smaller share, but it is still negative. This reproduces the S007 R1 number (-0.392) exactly. Nothing is wrong with the sessions: the $0.47 round trip against a flip with no edge is the whole loss.
It cannot be made to trade profitably by changing D, the hold or the session. To earn, the coin has to be replaced by a signal that picks the side right more than about 55% of the time at a typical D (S007 R3 table), or the round trip has to be well below $0.47.
Not retuned. Under the stop rule, no new idea without the user's say.
