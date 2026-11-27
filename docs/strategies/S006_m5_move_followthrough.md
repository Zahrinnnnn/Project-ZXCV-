# S006: What happens after a large M5 move (15 to 60 minute holds)

**Version:** 0.1 (2026-11-27). **Status: DRAFT, waiting for the user's approval. No code before approval.**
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
- Versions tried: 0.
