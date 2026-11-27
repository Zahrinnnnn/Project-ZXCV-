# S003: Momentum after a large move, all sessions

**Version:** 0.1 (2026-11-27). **Status: approved by the user 2026-11-27 ("sure"). REJECTED at step 0 the same day.** See the result at the end.
**Follows:** PRD section 10, the twelve required items. Hypothesis A (momentum), run in every session, at scalping holds.
**Search rule:** the stop rule after S001 and S002 said no new idea without the user's say. The user asked for this one on 2026-11-27.

## 1. Market hypothesis

When gold moves much further than usual in five minutes, the move keeps going for a few more minutes, because the
orders behind it have not all been filled and others chase it. The move may be real but small. The test is whether
the continuation is larger than the cost of a trade, in every session and not only the busy ones.

Why this one: the earlier ideas failed on direction (S001 reversal about $0.04 to $0.06, S002 continuation $0.00 to
$0.05), not on cost. The cost is now known and fixed (section 9), so the gap to close is clear: about $0.47. A move
this large is rare, and rare big moves are where continuation, if any, should show.

Expected outcome, stated up front: it will probably fail. S002 and the persistence tests found no continuation at
M1 to H1. This tests a different trigger (a large 5-minute move) and the measured 2026 costs. A fail is a valid result.

## 2. Required data

- M1 bars, dataset 3, research period only (2026-01-01 to 2026-06-30). Validation (2026-07-01 onward) is not loaded in step 0.
- The bar `spread` field for cost and the gate. Ticks are not used (they start 2026-11-16, inside validation).

## 3. Entry

- Signal at the close of bar T. Move = close(T) minus close(T-5). Expected 5-minute move = rv_60 of the bars before T,
  times close(T-5), times the square root of 5. z = move divided by expected move. Signal when |z| is at least 2.0.
- Direction: the sign of the move. Continuation: buy after an up move, sell after a down move.
- Enter at the open of bar T+1. A buy fills at the ask (open plus the bar spread), a sell at the bid (open).
- Eligible only if: the spread gate is open for that hold with adaptive slippage on (`research/spread_gate.py`, 2 times
  cost, spread state normal, which is 34 to 36 points now), the time is not a no-trade window, and `vol_state` is not abnormal.
- One position at a time. A signal while a position is open is skipped.
- Sessions: all of them (tokyo, london, london_ny_overlap, new_york, off_hours). No session is chosen in advance.

## 4. Exit

- Close after H minutes at the open of bar T+1+H. H is 3, 5 or 10. Fixed here, no other values tried.
- Closing a buy is at the bid, closing a sell at the ask, using the spread of the exit bar.

## 5. Stop-loss

- None in the step 0 study, so the raw edge is seen.
- In a backtest (step 1): a stop at one expected move against the entry and a target at one expected move, both as orders
  that fill at their level (measured on the real account: 286 of 286 stop and target fills had no slippage). A gap can
  skip a level. Stated as a limit.

## 6. Position sizing

- Fixed 0.01 lot in any study. Results are in dollars per ounce. Risk-based sizing is Phase 4.

## 7. Eligible regimes

- `vol_state` low, normal or high. Abnormal is excluded. `trend_state` is not used (rejected earlier).

## 8. Eligible sessions

- All sessions except the no-trade windows. Results are also shown per session. The per-session split is a check
  on the "all sessions" claim (section 10, item 7), not a search for the best session.

## 9. Transaction-cost assumptions

Measured on the real HFM account (read-only, 2026-11-27), see ROADMAP "Spread bands and measured slippage".

| Item | Assumption |
|------|-----------|
| Spread | 34 points ($0.34), the bar's own spread in the trade. Normal band 34 to 36 |
| Slippage | 5 points on entry and 8 on exit as the base. Up to 4 times in fast markets (adaptive). Stop and target fills: none |
| Delay | Entry at the next bar open. One extra minute as sensitivity |
| Commission | 0.0 (deal history, user confirmed) |
| Swap | 0.0 |

Fixed cost bar: $0.34 + $0.13 = **$0.47** per round trip. The signal fires in fast markets, where the adaptive slippage
is higher, so the net test in step 0 uses each trade's own adaptive cost (up to $0.86).

## 10. Invalidation criteria

Reject the strategy, with no retuning, if any one holds:

1. In the research period, no hold shows an average continuation (signed with the move, before cost) above $0.47.
2. The average continuation at a hold minus the average adaptive cost of those same trades is zero or negative.
3. In validation, the net expectancy is zero or negative for the holds that passed research.
4. Fewer than 1,000 trades at the hold in research.
5. The 95% confidence interval of the net expectancy includes zero.
6. A placebo (random direction on the same bars, or random times) shows a result as large as the strategy's.
7. The "all sessions" claim: any session with at least 200 trades has a continuation below its own cost. The strategy is
   then not an all-session strategy. It may still be reported as a session-limited result, as a new version with that
   limit written in advance, and run through section 11 again.

## 11. Validation plan

0. **Gross study, research period only.** For each hold (3, 5, 10): trades, and the average price change from entry to
   exit signed with the move, before any cost, with a day-level t. Also the average adaptive cost of the same trades, the
   net, and the per-session split. Pass bar, written now: continuation above **$0.47** with t above **2.8**, net above
   zero, at least 1,000 trades, at one or more holds. If not, S003 is rejected here and no backtest is built.
0b. **Placebo.** Same eligible bars with a random direction, 100 draws, and the same number of trades at random
   eligible times. The strategy's average must sit above the 95th percentile of both.
1. **Backtest, research period.** Net of costs with stop and target. Expectancy per trade, win rate, average win and
   loss, profit factor, maximum drawdown, trade count, time in market, by session and volatility state.
2. **Validation, run once.** Only holds that passed step 1. No parameter change after seeing validation.
3. **Uncertainty.** Resample whole days, not trades. Pass bar t above 2.8 in both periods.
4. **Walk-forward stability.** Net expectancy by month. A result from a few months is rejected.
5. **Forward test.** No unseen data is left in 2026 (the lock was removed on the user's decision). The only clean test is
   data after 2026-12-31 or a demo forward run. Nothing goes toward real money without it.

Each step saves a record in `results/` (code commit, data fingerprint, parameters, results).

## 12. Strategy version

S003 v0.1. Any change to a rule or fixed value makes a new version and a new pass through section 11. The count of
versions tried is recorded. Versions tried so far: 1 (rejected). Fixed values: 5-minute move, z of 2.0, holds 3, 5, 10, gate at 2
times cost with adaptive slippage, t bar 2.8, 1,000 trades. None are tuned.

## Known limits

- Only about six months of research data, so t statistics are weak and a real small edge could be missed.
- The research period is 2026 only, and validation, if reached, is not unseen in the usual sense.
- M1 bars hide the path inside a minute. A stop or fast reversal inside one bar cannot be seen.
- Entry at the next bar open assumes no delay in the main case.
- Slippage on market fills is estimated from 97 matched deals. The tail is rough.
- The adaptive slippage widening is an assumption. The measured p90 fills sit near its cap.
- Whether HFM allows or reprices scalping on this account is unchecked. The user must read the terms.
- A positive result would still need a forward test before real money.

## Result of step 0 (2026-11-27): REJECTED

`scripts/momentum_study.py`, `research/momentum.py`, record `results/2026-11-27_s003_momentum_step0.json`. Research period only
(174,638 bars, 8,417 signals before filters). The future-data test on the signal passes. Bar: continuation above $0.47, t above 2.8,
net of adaptive cost above zero, at least 1,000 trades, above both placebos.

| Hold | Trades | Continuation (before cost) | t | Avg adaptive cost | Net | Placebo 95th (direction / times) |
|------|--------|----------------------------|---|------|------|------|
| 3 min | 4,093 | -$0.081 | -1.67 | $0.536 | -$0.617 | +0.156 / +0.102 |
| 5 min | 3,351 | -$0.185 | -0.73 | $0.532 | -$0.718 | +0.196 / +0.188 |
| 10 min | 2,822 | -$0.238 | -1.26 | $0.528 | -$0.766 | +0.293 / +0.253 |

By session (continuation against own cost): at 3 and 5 minutes every session was below its cost. At 10 minutes only Tokyo was above
(+$0.557 against $0.529, 792 trades, net about +$0.03, not tested for t). Every other session was below, with New York worst at
-$0.875 and the overlap at -$0.698.

Reading: no continuation after a large 5-minute move, in any session. The sign is negative at every hold: large moves tended to
reverse, not continue, most in New York and the overlap at 10 minutes. The overall t statistics are inside noise (-0.73 to -1.67),
so this is not an edge either. Cost is also higher than $0.47 here ($0.53 on average) because signals fire in fast markets.
Not retuned. Not tested: other move sizes or lookbacks, reversal as the traded direction, per-session rules. A reversal version
would be a new spec with its own pass bar, and this result cannot count toward it. The Tokyo 10-minute number is one cell of 15
looked at after the fact and is not a finding.
