# V001: Volatility forecast (how big will the next move be)

**Version:** 0.1 (2026-11-27). Approved by the user as "sure, we might need a volatility based model".
**Status: PASSED step 1 (research) and step 2 (validation) on 2026-11-27.** See the result at the end.
**Not a trading strategy.** It forecasts the size of the next few minutes of movement, not the direction. It could feed the spread
gate, the stop and target distance and position sizing. Whether any trading use pays is a separate spec.

## 1. Hypothesis

Gold's volatility comes in clusters (gold_behavior study: volatility memory 0.39 at lag 1, 0.26 at lag 60, today's range
correlates 0.49 with yesterday's, hour of day matters). So the size of the next H minutes can be forecast from recent
volatility and the time of day, better than by "it will be like the last few minutes".

## 2. Data

- M1 bars, dataset 3 (HFM XAUUSDc, 2026). Research 2026-01-01 to 2026-06-30. Validation 2026-07-01 onward is not loaded unless
  the research step passes (section 6). No unseen data remains, so validation is a second look, not a final test.

## 3. Target

Realized volatility of the next H minutes: the square root of the mean of squared one-minute close changes (dollars per
ounce) over bars T+1 to T+H, as a log. H is 5, 10 or 30. Fixed here. A target is blank when a closure sits inside the window.
The target uses the future by design and is never a feature.

## 4. Model and baselines

- **Model (HAR style):** a linear regression (least squares) of the log target on, all from bars up to and including T:
  log realized volatility over the last 5, 15, 60, 240 and 1,440 bars, and the seasonal term (the average log target for the
  same half hour of the day, taken from the training bars only). One model per H. No other features, no tuning.
- **Baseline 1:** the log realized volatility of the last 15 bars, as is. **Baseline 2:** the last 60 bars, as is.
  A baseline is rescaled by one fitted constant so a level difference is not counted against it.

## 5. Costs

None. Nothing is traded. The practical read-out uses the $0.47 round-trip cost (spread 34 points plus 5 in and 8 out).

## 6. Pass bar (fixed now)

Step 1, research period, walk-forward: fit on 2026-01-01 to 2026-03-31, score on 2026-04-01 to 2026-06-30. The model passes at an H if all hold:

1. Its mean squared error on the log target is lower than the better baseline's, and the day-level t of the loss difference is above 2.8.
2. Out-of-sample R-squared is above 0.25.
3. Sorted by predicted volatility into ten groups, the realized mean absolute one-minute move of the top group is at least
   3 times that of the bottom group, and the ten group averages rise in order (at most one reversal).

Step 2, only if step 1 passes at all three H: fit on all of research, score once on validation. The same three tests, with the
same bars. The model is useful only if it passes at the H values that passed in step 1.

If step 1 fails, V001 is rejected and not retuned. The count of versions tried is recorded.

## 7. Limits

- One instrument, one broker, 2026 only (11 months, a year with a spike to about 5,600 in January and a fall to about 3,430 by November). The volatility level moved a lot, which helps scale tests and could also hide a weakness.
- Overlapping targets. The day-level t uses one mean per day, not the number of minutes.
- M1 bars hide the path inside a minute. A tick-based measure would be better, and ticks are only from 2026-11-16.
- Forecasting volatility does not give a trading edge by itself.

## 8. Versions

V001 v0.1. Versions tried so far: 1 (passed). Fixed values: H 5, 10, 30; windows 5, 15, 60, 240, 1,440; half-hour seasonal term; train to 2026-03-31; t bar 2.8; R-squared bar 0.25; top to bottom ratio 3.

## Result (2026-11-27): PASSED

`scripts/volatility_study.py`, `research/volforecast.py`, record `results/2026-11-27_v001_volatility_forecast.json`. The future-data test on the features passes.

Step 1, research: fit on 2026-01-01 to 2026-03-31, scored on 2026-04-01 to 2026-06-30 (about 86,000 rows per horizon).

| H | MSE model | Better baseline | t vs baseline | R-squared | Top to bottom group | Group order |
|---|-----------|-----------------|---------------|-----------|---------------------|-------------|
| 5 min | 0.215 | 0.232 (60 bars) | +6.51 | 0.367 | 3.5x | rises with no reversal |
| 10 min | 0.141 | 0.157 (60 bars) | +6.18 | 0.449 | 3.4x | rises with no reversal |
| 30 min | 0.098 | 0.116 (60 bars) | +5.89 | 0.487 | 3.0x | rises with no reversal |

Step 2, validation (fit on all research, scored once on 2026-07-01 to 2026-11-27): the same tests pass at every horizon. t +12.6, +13.1, +14.8. R-squared 0.376, 0.463, 0.515.
Top to bottom 3.6x, 3.5x, 3.2x. Coefficients are stable across the two fits (the 60-bar, 1,440-bar and seasonal terms carry most of the weight).
Realized mean absolute 1-minute move by predicted decile on validation, H = 10: $0.55, 0.69, 0.77, 0.83, 0.89, 0.98, 1.09, 1.21, 1.41, 1.92.

Reading: the next few minutes of movement can be forecast. The model beats "same as the last 15 or 60 minutes" clearly and the ranking
works out of sample, in a period with a different volatility level. This says nothing about direction and is not a trading edge.
Limits: one broker, 2026 only, validation is a second look and not unseen data, overlapping targets (day-level t used), M1 bars.
No parameter was tuned. Next step is to decide how it is used (gate, stop distance, sizing), as its own spec.
