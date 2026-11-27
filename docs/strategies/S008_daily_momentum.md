# S008: Daily time-series momentum on gold (slow horizon)

**Version:** 0.1 (2026-11-27). **Status: approved by the user 2026-11-27 ("sure"). REJECTED at step 0 (research) the same day.** See the result at the end.
**Follows:** PRD section 10, shortened. Replaces scalping with a slow test, because at 1 to 30 minutes cost ($0.47) is as large as any price effect (S001 to S004, S007).
**Search rule:** the user asked for an edge on 2026-11-27 and said "sure" to the slow-horizon plan. Three lookbacks are tried, nothing else.

## 1. Hypothesis

Gold trends over weeks and months (rates, dollar, flows). If the last N trading days were up, the next day tends to be up, and the reverse. Cost is under 2% of a daily move, so the cost wall that killed scalping does not apply. Whether the effect is real and larger than noise is the question.

## 2. Data

- HFM `XAUUSDc` daily bars (D1) from the broker, 2017-10-11 to 2026-11-26, dataset 5 in `hfm.db` (2,358 bars). Hourly bars (dataset 6) are stored for later and not used here.
- Checked 2026-11-27: no duplicates, no high below low, one zero-range bar. The stored spread field is 0 before 2020 and 17 to 34 points after, so it is not used for cost. Cost is a fixed assumption (section 5).
- Day labels use the broker's local date. D1 bars exist on weekdays only, so a return from Friday to Monday is one day.

## 3. Periods (fixed now)

| Period | Dates | Use |
|---|---|---|
| Warm-up | 2017-10-11 to 2018-04-01 | Volatility estimate and the longest lookback. No trading |
| Research | 2018-04-02 to 2022-12-31 | Step 0 decision |
| Validation | 2023-01-01 to 2025-12-31 | Run once, only if research passes |
| Second look | 2026-01-01 to 2026-11-26 | Report only. Not unseen: 2026 was used in the M1 research. A boom and a crash (4,318 to 5,598 to 3,567), so it is a stress test |

Known bias, stated: both the user and the assistant know gold rose strongly in 2019 to 2025. The always-long benchmark and the placebo below are there to stop a passive bull market from passing as skill.

## 4. Signal and position

- At the close of day T: momentum = close(T) divided by close(T - N) minus 1. N is one of 20, 60, 120 trading days. All three are run, none is tuned.
- Direction: +1 if momentum is above zero, -1 if below (long or short, always in the market).
- Size: volatility targeting. Daily volatility forecast = exponentially weighted standard deviation of daily returns (lambda 0.94, known at the close of T). Size = 10% target annual volatility divided by (forecast x square root of 252), capped at 3 times equity.
- Return on day T+1 = direction x size x (close(T+1) / close(T) - 1), in percent of equity. Entry and exit at the daily close.
- Always-long benchmark: same sizing, direction fixed at +1.

## 5. Costs

A change in position of one unit costs $0.47 (spread 34 points plus 5 and 8 points slippage, from the real HFM account), taken as a share of the price. A flip from long to short is a change of two units. Commission is 0.0. **Swap is 0.0 on the user's account today but is unchecked for holds of weeks. A swap of 3% a year long and short would cost about 0.03 of return a year. Reported as a sensitivity, not in the bar.**

## 6. Statistics

Monthly returns (sum of daily returns within a calendar month) are the unit: positions persist for weeks, so daily returns are not independent. Monthly t = mean over standard error. Also Sharpe (annualised, from daily returns), total return, maximum drawdown, days in market, trades (position changes of sign).
Placebo: 1,000 circular shifts of the direction series by a random whole number of days between 250 and the sample length minus 250. It keeps the same trend persistence, the same long and short mix and the same trade count, and breaks any link to the future. The p-value is the share of shifts with a net Sharpe at least as high.

## 7. Pass bar (fixed now)

Reject a lookback, no retuning, unless all hold.

**Step 0, research period:**
1. Net mean monthly return above zero.
2. Monthly t above 2.1 (three lookbacks, one-sided, 5% overall).
3. Net Sharpe above the always-long benchmark's net Sharpe in the same period.
4. Placebo p-value below 0.017.
5. Maximum drawdown no worse than 25% of equity.

**Step 1, validation, run once, only for a lookback that passed step 0:**
1. Net mean monthly return above zero.
2. Net Sharpe above the always-long benchmark's.
3. Placebo p-value below 0.10.
4. Maximum drawdown no worse than 25% of equity.

A pass at one lookback only counts if an adjacent lookback (20 and 60, or 60 and 120) also has positive net return in research, so an isolated lucky lookback does not count.
A pass opens a forward test on new data only. No real money before that.

## 8. Limits

- About 4.7 years of research and 3 years of validation. A true momentum Sharpe near 0.5 gives t near 1.1 over 4.7 years, so the bar of 2.1 will reject a real but modest edge. That is the price of avoiding a false pass, and it is deliberate. If every lookback fails with positive but under-bar returns, the honest reading is "not enough data to tell", not "no edge".
- One broker, one instrument, a CFD price (it may differ slightly from futures).
- The 2026 second look is not unseen.
- No news calendar, no carry, no cross-asset data.
- Versions tried: 1.

## Result of step 0 (2026-11-27): REJECTED at research

`scripts/daily_momentum_study.py`, `research/momentum_daily.py`, record `results/2026-11-27_s008_daily_momentum.json`. Research 2018-04-02 to 2022-12-31, 57 months, net of $0.47 per unit of position change. Validation and 2026 were not run, as the spec says.

| Lookback | Monthly mean (t) | Sharpe | Always-long Sharpe | Placebo p | Max drawdown | Sign changes | With 3% swap |
|---|---|---|---|---|---|---|---|
| 20 days | +0.34% (0.82) | 0.38 | 0.54 | 0.089 | 18% | 128 | +0.13% |
| 60 days | +0.54% (1.46) | 0.60 | 0.54 | 0.009 | 19% | 54 | +0.33% |
| 120 days | +0.32% (0.78) | 0.35 | 0.54 | 0.082 | 19% | 40 | +0.11% |

No lookback passed. All three have a positive net return, and drawdowns are within 25%. Failures: monthly t is below 2.1 at all three. 20 and 120 days also do not beat always-long and their placebo p-values (0.089, 0.082) are above 0.017.
N = 60 is the closest: Sharpe 0.60 against 0.54 for always-long, placebo p 0.009 (it passes), but t 1.46 against a bar of 2.1.

Reading: this is the case section 8 warned about, a positive but modest result that 4.7 years cannot separate from noise. It is not "no edge", and it is not "an edge". The 60-day lead beats its own placebo, but only slightly beats just being long gold, which was a rising market in 2018 to 2022 (1,300 to 1,824). Not retuned. Not tested: other lookbacks, long-or-flat, validation (a decision for the user, see the spec: the bar says validation only for a pass).
Transaction cost is not the issue here: at 54 sign changes in 4.7 years, cost is a tiny part. The limit is the amount of data.
