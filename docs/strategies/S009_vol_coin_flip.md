# S009: Volatility coin flip, all sessions

**Version:** 0.1 (2026-11-27). **Status: written and run the same day. The pass bar is copied word for word from S004 (approved 2026-11-27), with one addition for the coin: results are averaged over 20 seeds.** The user asked for it as "a real strategy to trade". Nothing can trade yet: no order code exists (Phase 5), so this is the step 0 test only.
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
- Versions tried: 0.
