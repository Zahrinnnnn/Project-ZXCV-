# S006: What happens after a large M5 move (15 to 60 minute holds)

**Version:** 0.1 (2026-11-27). **Status: approved by the user 2026-11-27 ("sure"). REJECTED at step 0 the same day.** See the result at the end.
**Follows:** PRD section 10. User asked for M5 bars on 2026-11-27 after S001 to S004 were rejected on M1 at holds of 1 to 30 minutes. The stop rule is lifted by that request, for this one idea.

## 1. Hypothesis

At 10 minutes S003 leaned to reversal after a large move (continuation -$0.08 to -$0.24, t inside noise). Variance ratios (0.94, 0.96, 0.90) say the same lean. At M5 with holds of 15 to 60 minutes, cost ($0.47) is under 10% of a typical move, so a small tilt could survive it. Both directions are measured, and the sign is not assumed.

## 2. Data

M5 bars built from the M1 research bars (`research/horizons.py` already does this). Research period 2026-01-01 to 2026-06-30 only. Validation is not loaded.

## 3. Signal and trade

- Signal at the close of an M5 bar when its close-to-close change is more than 2 standard deviations of the trailing 60 M5 bars (about 5 hours). Direction = the sign of that move.
- Trade 1 = continuation (same direction), trade 2 = reversal (opposite). One result, signed return after cost.
- Holds: 3, 6, 12 M5 bars (15, 30, 60 minutes), at the close. No stop, no target, no sizing (step 0 measures the price effect).
- Non-overlapping: after a signal, the next one must start after the hold ends.
- Excluded: no-trade windows, abnormal spread, windows with a closure inside the hold.
- Cost: spread 34 points plus entry 5 and exit 8 points slippage = $0.47 round trip. Buys fill at the ask and exit at the bid, shorts the reverse.

## 4. Pass bar (fixed now)

For one direction (continuation or reversal) at one hold:
1. Net per trade after cost above zero.
2. Day-level t above 3.0 (3 holds x 2 directions = 6 looks, so the bar is above 2.8).
3. At least 1,000 trades. If a hold has fewer, it is "not enough data", not a pass.
4. Positive in both halves (Jan to Mar, Apr to Jun).
5. Net above the random-times placebo (same count of trades at random times, same direction rule) by more than the placebo's 95% range.
A pass at one hold only needs to hold at that hold. A pass at only one of six cells is not enough on its own: it counts if its neighbouring hold is also positive.

## 5. Next steps only after a pass

Validation (Jul to Nov 2026), run once. Then a forward test on new data. Nothing goes to real money before that.

## 6. Limits

- 11 months, one broker. About 1,700 signals before the non-overlap rule, fewer after.
- Eleven months of a strong trend year (3,945 to 5,593) can show a drift that is not a market feature. Net of the average drift is reported.
- Slippage is the same rough estimate as before.
- Six looks. Even a pass has multiple-testing risk, so validation is a second look, not proof.
- Versions tried: 1 (rejected).

## Result of step 0 (2026-11-27): REJECTED

`scripts/m5_study.py`, `research/m5follow.py`, record `results/2026-11-27_s006_m5_followthrough_step0.json`. 34,878 M5 bars, 1,501 signals, round trip $0.47, future-data test passes.
Dollars per ounce per trade, non-overlapping trades, research period.

| Direction, hold | Trades | Gross (t) | Net (t) | Net Jan-Mar / Apr-Jun | Placebo 95th pct | Verdict |
|---|---|---|---|---|---|---|
| Continuation 15 min | 1,142 | -0.62 (-1.7) | -1.09 (-2.8) | -1.15 / -1.04 | +0.56 | fail |
| Continuation 30 min | 940 | -0.51 (-0.7) | -0.98 (-1.5) | -0.66 / -1.30 | +0.73 | fail |
| Continuation 60 min | 738 | -1.90 (-1.5) | -2.37 (-1.9) | -1.92 / -2.82 | +1.44 | fail |
| Reversal 15 min | 1,142 | +0.62 (+1.7) | +0.15 (+0.5) | +0.21 / +0.10 | +0.61 | fail |
| Reversal 30 min | 940 | +0.51 (+0.7) | +0.04 (0.0) | -0.28 / +0.36 | +0.70 | fail |
| Reversal 60 min | 738 | +1.90 (+1.5) | +1.43 (+1.1) | +0.98 / +1.88 | +1.31 | fail |

Reading: continuation loses at every hold. Reversal leans positive and grows with the hold (gross +0.62, +0.51, +1.90), the same sign as the variance ratio (0.90 at 60 minutes) and the S003 lean. But no cell is near the bar: net t is at most 1.1 (bar 3.0), only the 15-minute cell has 1,000 trades, and the 60-minute gross of +1.90 is just above the placebo 95th percentile (+1.31) only because it is noise-sized against a $7 typical move.
By session the sign is not stable (reversal 60 min: London, New York and the overlap positive, off hours and Tokyo negative, each on 60 to 260 trades). 
Not retuned. Not tested: other z bars, other hold lengths, a session filter chosen after seeing this, validation (not loaded). The reversal at 60 minutes is a lean, not a result. Testing it for real needs more trades than 11 months give at this signal size. Stop rule applies again: no new idea without the user's say.
