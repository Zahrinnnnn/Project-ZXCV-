# S017: intraday regime detector, bullish, bearish, ranging (v0.1, 2026-11-28)

Asked by the user: "build a market regime to detect bullish, bearish, ranging markets in intraday, use statistical or
quantitative models". This is a detector, not a strategy. The test is whether its labels say anything about the next hour.
Rules and bars fixed before running. Nothing tuned after.

## Data

- HFM `XAUUSDc`, M15 bars built from M1 (dataset 4, complete bars only). Fit on 2025-01-01 to 2025-12-31.
  Test on 2026-01-01 to 2026-11-27 with the fitted numbers frozen (no refit).
- Earlier 2026 studies tested other ideas, none of this one. 2026 is not fully clean.

## Two models (both tried, nothing else)

**Model H, hidden Markov model.** Three hidden states, each with its own mean and variance of the standardised
M15 return. Standardised return = M15 log return divided by the trailing volatility known before that bar
(exponential average of squared past returns, span 96 bars). Returns that cross a gap (the previous bar is not 15 minutes
earlier) are blank. Fitted by EM on 2025, started at means -0.5, 0, +0.5, variance 1, stay probability 0.9. The label at
each bar is the most likely state from the forward filter only (uses bars up to now, never later bars). States are named by
fitted mean: lowest = bearish, middle = ranging, highest = bullish.

**Model T, slope test.** At each M15 close, regress log price on time over the last 16 M15 bars (4 hours). Slope t-statistic
above +2 = bullish, below -2 = bearish, otherwise ranging. Nothing fitted. The 16 and the 2 are fixed here.
The 16 bars must be contiguous.

## Test (hourly samples, no overlap)

At every bar that closes on the hour, take the label and the next 4 bars' price change from that close (1 hour ahead, only if
the 4 bars are contiguous). In basis points of price. Sign-adjusted edge = change times +1 for bullish, -1 for bearish.
Day is the independent unit for t, as in the other studies.

## Pass bar (for each model, on 2026 and also on 2025)

All hold:

1. At least 300 bullish and 300 bearish samples, and 300 ranging.
2. Bullish and bearish sign-adjusted edge together (pooled) above 0, day-level t above 2.3 (two models tried).
3. Each of bullish and bearish alone has sign-adjusted edge above 0 in both halves of the test year.
4. Ranging: the next hour's path efficiency (net move divided by path travelled, over the 4 bars) is below that of the
   bullish and bearish samples pooled, day-level t of the difference above 2.3.
5. The label lasts: mean run of the same label at least 4 bars (1 hour). A faster flicker is not a regime.
6. The labels pass the future-data check (label at a bar does not change when later bars are removed).

2025 numbers are in-sample for model H, so they are reported but only 2026 decides for H. For model T both years decide.
If a model passes, the next step is a spec for using the label, not a trade. Versions tried: 1.
If none pass, the detector is rejected, and the stop rule applies.

Day-level t uses each day's total, as in the other studies. The first run averaged each day instead, which let one outlier
hour on a thin day count like a full day and gave a t that disagreed in sign with the mean. The statistic was corrected
before any verdict was written. Every bar stayed as written above.

## Result (2026-11-28): rejected, both models

- Model H (hidden Markov, fitted on 2025). The three states split by size, not direction. Means were -0.49, +0.02 and +0.07
  standardised units, but the "bearish" state is a rare high-volatility state (sd 2.7, stays 0.49 per bar, 90 to 106 hourly
  samples a year, under the 300 floor). 2026: bullish edge -0.78 bp, t -1.08. Bearish edge -10.82 bp, t -2.03 (it went up
  after the label). Pooled edge -1.09 bp, t -1.48.
- Model T (slope t-statistic, 16 bars). Labels last long enough (mean run about 10 bars for bullish and bearish) and have
  plenty of samples. 2025: bullish +1.41 bp, t +2.72, but bearish -0.74 bp, t -1.01. 2026: bullish -0.04 bp, t -0.05, bearish
  +0.15 bp, t +0.16. Pooled t +1.07 and +0.10.
- Ranging: next-hour efficiency is 0.50 to 0.52 in every label and year. Ranging is not quieter or choppier than the others
  (directional minus ranging -0.008 and -0.006, t under 1 in size).
- Both labels pass the future-data check.
- Check with `statsmodels` (user asked, 2026-11-28, same bars, same data, package added to `pyproject.toml`): the
  Markov-switching model with its own mean and variance per regime gives the same picture as model H. Fitted variances
  0.27, 1.07 and 7.3. 2026 pooled edge -1.08 bp, t -1.47. Bearish (rare, 91 samples) went up +10.28 bp. Ranging efficiency
  0.513 against 0.501 and 0.517. Rejected. So the numpy code was not the cause.
Record: `results/2026-11-28_regime_models.json`.
