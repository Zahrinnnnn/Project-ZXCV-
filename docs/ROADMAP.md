# Project ZXCV Roadmap

> **Project abandoned 2026-11-28 (user decision).** No strategy survived cost and validation across seventeen ideas and
> searches, from seconds to four-hour holds. Phases 0 to 2 are built. Phase 3 stopped with no backtester because none
> earned one. Phases 4 to 7 (risk, execution, paper and live trading) are cancelled and nothing was built for them. The
> phase blocks below are kept as the record. Reopening needs the user's say.

Split out of `Project_ZXCV_PRD.md` section 15. The PRD stays the source for scope and rules. This file tracks phases only.

### Phase 0: Project foundation

**Status:** Built and pushed 2026-11-27 (commit e7c60b7). Awaiting your
review. Phase 1 does not start until then.

Deliverables:

- [x] Repository structure.
- [x] Python environment and dependency management (`pyproject.toml`).
- [x] Configuration system (`config/app.toml`, `.env`).
- [x] Logging (JSON, secrets masked).
- [x] Test framework (30 tests, fake MT5).
- [ ] Architecture documentation (the PRD serves until then).
- [x] MT5 connectivity proof of concept (`scripts/inspect_mt5.py`).
- [x] Account/symbol metadata inspection.

**Exit criteria:** Application can connect to the selected MT5 terminal,
identify the account and XAUUSD symbol, and disconnect safely without
placing orders.

**Result 2026-11-27:** Met on an earlier broker's demo account (since removed, USC
cent account, symbol `XAUUSD.c`). Account identity was not checked
because `.env` has no login or server yet.

**Open items from the run:** `trade_tick_value` read 0.0, check before
Phase 4 sizing. Terminal reports `trade_allowed: false`, matters at
Phase 5. Broker choice is still open (PRD section 19).

### Phase 1: Data Engine

**Status:** Built and pushed 2026-11-27 (commit 5d52730). Extended the same day:
bars by date (`--since`), research periods, history checks. Awaiting your review.

Deliverables:

- [x] Historical bar downloader (`scripts/collect_history.py`). Skips the
  still-forming bar. `--since config` fetches everything from `data_start`.
- [x] Available tick-data collector (same script).
- [x] Live quote monitor (`scripts/monitor_quotes.py`), counts stale stretches.
- [x] Data validation (`validation.py`): order, duplicates, crossed quotes,
  gaps.
- [x] Persistent storage (SQLite). The database lives outside OneDrive at
  `C:\ZXCV-data\zxcv.db`, set by `ZXCV_DB_PATH` in `.env`. Not committed.
- [x] Data inspection utilities (`scripts/validate_data.py`,
  `scripts/check_history.py`). Not done: export to CSV.
- [x] Time zone policy: raw broker time kept, converted to UTC through
  `Europe/Athens` (broker summer time), shown in Malaysia time.
- [x] Research periods in `config/app.toml` (changed 2026-11-27): research
  2023-01-01 to 2024-12-31, validation 2025, final test from 2026-01-01. The
  final test stays locked until Phase 3. Data before 2023 is not used.

**Exit criteria:** Data can be collected, stored, reloaded, validated,
and audited with timestamps and source metadata.

**Result 2026-11-27:** Met on the demo account (58 tests pass). Stored
1,029,497 M1 bars (2024-01-01 to 2026-11-27) and 2,679,670 ticks (last 14
days, 2026-11-13 to 2026-11-27) in 60 seconds. Database 223 MB. Both validated
with no problems.

- Bar gaps: 973 gaps, 497,411 missing bars. These are closures, not data
  loss. Weekly reopens: 148. Other gaps over 2 hours: 3.5 hours on the
  evening after most US holidays (about 02:30 Malaysia time), 3.8 hours twice
  in early 2024 and 2025, 25 to 28 hours at Christmas and New Year, and 73 to
  74 hours at Good Friday. Cause of the 3.5 hour gaps was matched by date to
  US holidays, not confirmed with the broker.
- Time zone: 147 of 148 weekly reopens convert to Sunday 18:00 New York
  time exactly. So `Europe/Athens` is right across every clock change from
  2024 to 2026, including the weeks when the US and Europe are out of step.
  The exception is 2025-10-26 (the day the broker clock changed): the reopen
  came 1 hour late, cause not checked. In the same week and in late October
  2026 the daily break was about 2.1 hours instead of the usual 1.
- Ticks: spread 4 to 535 points, mean 46.9 (about $0.47). 6 duplicate ticks
  and 10 gaps over 5 minutes (market closures).

**Open items:** The repeated hour when summer time ends is mapped to its
first pass. The first run stored 14 days of ticks. Later the same day all ticks the broker holds were stored
(from 2026-07-08, dataset 4). All are inside the locked 2026 period, so tick research is not possible yet.

**Market open in Malaysia time:** the week reopens Monday 07:00 while the US
is on winter time, and Monday 06:00 while the US is on summer time. For about
three weeks each in March and October the Europe and US clock changes do not
line up, and the open moves by one hour in broker time.

### Phase 2: Research foundation

**Status:** Started 2026-11-27. Steps 1 to 5 and 7 done (123 tests pass). Step
6 (reports) is done as text and CSV only. Trend label on longer bars: tested,
failed (below). Dataset and experiment versioning: done 2026-11-27 (below).
Not done: tick features, charts and notebook.

**Result, versioning 2026-11-27** (`research/experiments.py`, records in
`results/`): each run writes one JSON file with the git commit and whether
files were uncommitted, a SHA-256 fingerprint of every data frame used (index
and all values), the research periods, parameters, results, and Python, pandas
and numpy versions. `verify` compares a record with the data now and lists any
frame that changed. The horizon test is the first user. Its record reloaded
from the database and matched. Limits: the fingerprint covers the data used,
not the database file, so collecting more bars does not break old records
unless the loaded period changes. Records are not signed, so they show what
was run but cannot prove nobody edited them. Only `horizon_report.py` writes
records so far. Other reports will when they feed a decision.

**Result, trend persistence at M5, M15, H1 2026-11-27**
(`scripts/horizon_report.py`, `research/horizons.py`, research and validation
only). Question: does efficiency over the last N bars predict efficiency over
the next N? Sizes and pass bar were fixed before running: rank correlation
above 0 and t above 2.4 (stricter than 2 because three sizes were tried), in
both periods. N is 20 bars for M5 and M15 and 8 for H1 (20 gave zero H1
samples, because 40 hours always spans the daily break; changed before any H1
result existed). Samples do not overlap.

| Bar | Research (rank corr, t) | Validation (rank corr, t) | Verdict |
|-----|-------------------------|---------------------------|---------|
| M5  | +0.007, +0.51 (5,875)   | -0.036, -1.93 (2,948)     | fail    |
| M15 | -0.037, -1.28 (1,218)   | +0.011, +0.28 (613)       | fail    |
| H1  | -0.010, -0.17 (327)     | -0.077, -1.01 (175)       | fail    |

Rerun on the 2023 to 2025 split the same day (first run, on 2024 to 2026 data,
also failed with all |t| under 1.3). Same verdict on both splits.

Reading: no bar size shows trendiness that carries forward. Correlations are
zero within noise. A trend-regime filter has no support from this data, so
trend_state stays rejected. H1 has few samples, so it is weak evidence, not
proof. This tests persistence of efficiency only, not whether a trend or
mean-reversion rule makes money. The final-test period was not loaded.

**Period change 2026-11-27.** The user chose to use 2023 to 2025 and lock all
of 2026. Research is 2023-01-01 to 2024-12-31 (707,094 bars), validation is
2025 (353,230 bars), final test is 2026 onward. Bars were recollected as
dataset 3 (1,381,790 bars from 2023-01-03, no problems found). The reports
below were rerun on this split and the numbers are the new ones. The old
dataset 1 (2024 onward) is kept but no longer used. Ticks exist only from
2026-07-08, so all of them sit inside the locked period. Tick research is
therefore not possible yet and the stored ticks stay unused.

Lock caveat: before this change, validation included 2026 Q1, and the cost
profile looked at spread by quarter through November 2026. So 2026 was not
fully unseen. Only aggregate statistics were looked at (volatility ordering,
spread level). No strategy was built or tuned on it. The final test is
still a fair one, but not as clean as a period nobody had seen.

**Result, features and regimes 2026-11-27** (`scripts/feature_report.py`,
`scripts/regime_report.py`, research and validation periods only):

- Features (`research/features.py`): returns, realized volatility, ATR, ATR
  as a share of price, 60-bar efficiency, tick activity, spread and spread to
  ATR. A window that spans a closure or missing minute is blank, not guessed.
  Blank share is at most 5.3% (research) and 5.0% (validation).
- Future-data test (`research/leakage.py`): passes for the features and for
  the regime labels on the real 2023 to 2025 bars, and a test confirms it
  catches a deliberately planted peek at the next bar.
- Volatility rose between periods: median ATR share of price is 43% higher in
  validation. So fixed thresholds fail. Regime thresholds are trailing
  quantiles of the previous 28,800 bars (about 21 trading days), refreshed
  every 60 bars, from bars before each block only. Nothing is fitted.
- **vol_state works out of sample.** Median volatility over the next 60 bars
  rises low, normal, high, abnormal in both periods (validation 1.62, 2.24,
  3.43, 5.85 in units of 0.01%). Labels last 12 to 30 minutes on average.
- **trend_state fails and is rejected as defined.** Efficiency over the next
  60 bars is not higher after a "trending" label (research 0.105 against
  0.107 for "ranging"; validation 0.105 against 0.113, the wrong way round),
  and the labels last only 4 to 8 minutes. M1 gold behaves close to a random
  walk at 60 minutes. Not retuned, to avoid fitting noise. Use only vol_state
  for now. Longer bars (M5, M15, H1) also fail (see the horizon result).
- Sessions (`research/sessions.py`, local city hours, daylight saving
  handled): the London and New York overlap has the lowest cost against
  movement (spread is 17% of ATR in research, 11% in validation, against 35%
  to 51% in other sessions in research and 17% to 20% in validation). Session
  definitions are conventional, not measured. No-trade windows (rollover,
  Friday close, Sunday open) cover 3.2% of bars.

Entry plan 2026-11-27 (`research/entry_plan.py`, 8 tests, no data run): a pure function that, at the moment of a signal, takes bid, ask and the expected move, and returns skip or an entry, stop and target built around the live spread. Not tested on data and no strategy uses it yet.

**Result, spread gate 2026-11-27** (`research/spread_gate.py`,
`scripts/spread_gate_report.py`, research and validation only, record
`results/2026-11-27_spread_gate.json`). Not a strategy: it only says whether the
expected move beats the cost of a round trip. Cost is one spread plus 5 points
of slippage on each side (a guess) and no commission (unknown). The gate opens
when the spread is normal against its own trailing day and the expected move
(one standard deviation from the last 60 minutes, scaled by the square root of
the hold) is at least 2 times cost (3 until the user changed it the same day, after the S001 v0.3 result). The other numbers were fixed before running.
The future-data test passes. Move needed to open it at 2 times: $0.56 at 18 points, $0.72
at 26, $1.02 at 41, $1.06 at 43.

- Research, own spread, share of bars open: 3-minute hold 57%, 5-minute 74%,
  10-minute 90%. The overlap is open 91%, 95% and 96% of the time, Tokyo and
  off hours far less.
- Research at a flat 41 points: 19%, 33% and 58%. The overlap carries most of
  it (60%, 78%, 91%).
- Validation (2025, gold moved more) is open far more often: 96%, 99%, 99% at
  its own spread and 70%, 84%, 96% at 41 points.
- Reading: at today's cost a 3-minute scalp passes the gate about a fifth of the
  time, mostly in the overlap. Opening the gate is necessary, not sufficient:
  direction still needs an edge. Expected move is a random walk estimate.
  Slippage is a guess. Not a backtest. The S001 v0.3 rejection used 3 times and
  was not rerun at 2.
- Adaptive slippage (rises with 15-minute volatility, up to 4 times the 5-point base) lowers the open
  share a little: research 3-minute hold 57% to 53% at the bar's own spread and 19% to 14% at 41
  points; 10-minute hold barely moves. The shape is an assumption until fills are measured.

**Result, session and news-day cost 2026-11-27** (`scripts/session_report.py`,
`research/session_cost.py`, research and validation only, record
`results/2026-11-27_session_cost.json`). Spread against movement, no strategy.
There is no news calendar, so "news" has two stand-ins: big days (top 5% of days
by range, picked after the fact, not a live rule) and the first Friday of the
month at 08:30 to 09:30 New York time (rough jobs report proxy). CPI and FOMC
are not marked.

- Spread does not change with session or news day: median 18 to 19 points in
  every session, and also on big days and first Fridays.
- Movement does. Research, spread as a share of the median 1-minute range:
  overlap 20%, London 41%, New York 45%, Tokyo 53%, off hours 56%. On big days
  the overlap falls to 14% and Tokyo to 30%. First-Friday data window 12%
  against 20% on other days. Validation shows the same order at lower levels
  (overlap 11%, others 18% to 21%) because gold moved more in 2025.
- Big days moved a median $63.7 a day against $21.3 (research) and $141.6
  against $43.1 (validation).
- Limits: the bar spread field is nearly flat and may hide short spikes (2025
  p90 equals the median). These are the old $0.19 costs. At about $0.43 now,
  every share of range roughly doubles. No edge is shown, only where one could
  survive cost.

**Finding 2026-11-27 (spread column only, locked period, no prices or strategy looked at):** on this demo account the
spread is a constant the broker sets, not a market quote. From 2026-07-15 to 07-21 every bar read 26 points. On 07-22 it
switched to a flat 8 points and stayed there until 08-27 (89% of August bars at exactly 8, the rest at 26). On 08-28 it went
back to 26. There is no hour-of-day pattern in that stretch. So the spread numbers measure the account's pricing setting,
and a live account may price differently. Even at 8 points the round trip is about $0.18 with the 5-point slippage guess,
far above the best gross edge found so far ($0.039, S001). Lower spread alone does not rescue S001 or S002.

**Earlier broker's live account 2026-11-27** (since removed; REAL, USC cent; `trade_allowed` false).
Its data was stored in a separate database (deleted), because the research scripts take the latest M1 bar dataset and would silently switch to it. History starts 2024-11-15 only (707,739 bars,
no problems, 598 closure gaps). User states commission and swap are 0 on this account (from the user, not checked
against the broker terms). Real slippage is unknown, adaptive slippage is an assumption, not a measurement.
Bar spread field, live against demo, median points: live 4 to 5 through 2025, 4 in Q4 2025 and Jan 2026, 8 to 13
from Feb to Jul 2026, 8 in Aug, then 26 from 2026-08-28. Demo: 18 through 2025, 24 to 36 in 2026, 26 in Sep and Oct,
41 in Nov. From 2026-08-28 both servers read 26 (same bar 82% to 93% of the time in Sep and Oct). A 60-second
sample of 171 live ticks was 26 points on every tick. So the live account was far cheaper in history (about $0.04 to
$0.05 in 2025) but is 26 points ($0.26) now. History is not today's cost. Why the live quote rose is not known.

**Result, cost profile 2026-11-27** (`scripts/cost_profile.py`, research and
validation periods only):

- The broker spread is nearly flat by hour in the research period: median 18
  to 20 points ($0.18 to $0.20) in every New York hour, p90 20 to 30. Spikes
  show in the p99 (up to 47 points) at 18:00 New York time and around 16:00.
  So there is no cheap or expensive time of day in 2023 to 2025. The research
  and validation medians differ by at most 2 points (New York hour 18).
  The figures in the bullets below are from the first run on 2024 to 2026
  data and were not recomputed.
- A spread is 6% of the typical 5-minute range at the US open (09:00 to
  10:00 New York, 22:00 to 23:00 Malaysia time in US winter) and 20 to 21% in
  the quietest hours (16:00 and 18:00 to 19:00 New York).
- **Costs have risen.** Median bar spread by quarter: 18 to 20 points through
  2025, then 24 (2026 Q1), 28, 26, and 41 in November 2026 (max 500). The
  final test period (from 2026-04-01) therefore carries about double the
  research-period cost. Do not use 18 points as the cost assumption for
  Phase 3. Use a recent or conservative value and test sensitivity to it.
- The bar `spread` field is reliable: over the last 14 days, per minute, its
  correlation with the tick spread is 0.9 and the medians are 40 and 43
  points. This check read values from the locked period but looked at the
  field only, not at any strategy result.
- Limits: this is the demo cent account. A live account can quote different
  spreads. Commission and swap are not known and are not included.

Plan (refined 2026-11-27):

1. Cost profile first: spread by hour of day and by session. It decides what
   edge could survive.
2. Feature library on bars first (research period only). Tick features are
   exploratory, since ticks exist only from 2026-07-08 (locked period).
3. Leakage test for every feature: the value at time T computed on data up
   to T must equal the value computed on the full data.
4. Sessions (Tokyo, London, New York) defined in each city's local time, so
   summer time is handled. Flag the daily break and weekly open as no-trade.
5. Simple, explainable regime baseline: volatility percentile plus a trend
   strength measure, with an "unknown" state.
6. Reports as text and CSV. Charts and notebooks wait for a yes to a plotting
   package.
7. Needs `pandas` and `numpy` declared as dependencies (approved, both already
   installed).

Deliverables: - Feature calculation library. - Market microstructure
feature set. - Regime classification baseline. - Data visualization. -
Research notebook/examples. - Reproducible dataset and experiment
versioning.

**Exit criteria:** Features and regime labels can be generated without
look-ahead leakage and reproduced from stored data.

**HFM account 2026-11-27** (HFM's own MT5 build, `C:\Program Files\HFM Metatrader 5	erminal64.exe`, server
`HFMarketsGlobal-Live4`, REAL, USC cent, leverage 2000, `trade_allowed` false, left off). The generic MetaTrader 5
does not list HFM, so HFM's own build is used. Two MT5 terminals now exist, so `ZXCV_MT5_PATH` (terminal64.exe) picks one
and `ZXCV_MT5_SYMBOL` names the exact symbol. HFM has two gold symbols, `XAUUSDc` and `XAUUSD247c` (24/7), and the code
refuses to guess, so `XAUUSDc` is set. `trade_tick_value` reads 1.0 here, `trade_freeze_level` 8.
Data is stored in its own database, `C:\ZXCV-data\hfm.db`. The HFM terminal also caps charts at 100,000 bars, so only
99,999 recent M1 bars (2026-08-18 to 2026-11-27) are stored until "Max bars in chart" is set to Unlimited there.
Bar spread: HFM is a flat 34 points (min 34, p90 34, p99 41, max 46) over the same dates, against 26 on the earlier broker (since removed). Not tested on strategies.

**Ticks 2026-11-27:** HFM serves ticks only from 2026-11-16 (probed 2026-01 to 2026-11, none earlier). Stored 3,769,939 ticks to 2026-11-27 13:45 UTC as dataset 4 (about 8 trading days, 15,000 to 20,000 an hour). Bid and ask are filled, volume is 0. Spread on ticks: 34 to 36, 61% at 36. Too short for tick research yet. Not analysed.





### V001 volatility forecast: passed (2026-11-27)

Spec `docs/strategies/V001_volatility_forecast.md`. Least squares on log realized volatility over 5, 15, 60, 240 and 1,440 bars plus a half-hour-of-day term.
Research (fit to March, score April to June): R-squared 0.37, 0.45, 0.49 at 5, 10, 30 minutes, t +5.9 to +6.5 against the better persistence baseline.
Validation once: R-squared 0.38, 0.46, 0.52, t +12.6 to +14.8, top predicted decile moves 3.2 to 3.6 times the bottom. Record `results/2026-11-27_v001_volatility_forecast.json`.
Forecast of size, not direction. First thing in the project that passed its bar.

### How gold behaves, 2026 research period (2026-11-27, descriptive, no strategy)

`scripts/gold_behavior.py`, record `results/2026-11-27_gold_behavior.json`. Jan to Jun 2026, 174,638 bars, price 3,945 to 5,593. Validation not loaded.
Size: median 1-minute range $2.24, median daily range $99.6 (10th to 90th percentile $44 to $216). The $0.34 spread is 15% of a 1-minute range and 0.34% of a day.
When: mean 5-minute move is $5.07 in the London and New York overlap against $3.2 to $3.5 elsewhere. Busiest UTC hours 13 to 15 (about $5) and 0 to 1.
Direction: returns are close to a random walk. Lag-1 autocorrelation within about 0.03 of zero at 1 to 60 minutes (best t -2.57 at 3 minutes, rho -0.011). Variance ratio 0.94, 0.96, 0.90 at 5, 15, 60 minutes (mild reversal, not tested for significance). No hour of day has a drift with |t| above 2.8. Mean daily change -$1.3 (t -0.17).
Volatility is the predictable part: kurtosis 42.7, the biggest 1% of minutes make 37% of variance, volatility memory 0.39 at lag 1 and 0.26 at lag 60, today's range correlates 0.49 with yesterday's, and after the most active 10% of 10-minute spells the next 10 minutes move 2.5 times the average. The day's high and low often fall at UTC 23 to 0, partly an artefact of cutting the day at UTC midnight.
Reading: size and timing are predictable, direction is not. Nothing here is a strategy.


### 2026 only, lock removed (2026-11-27, user decision)

Research 2026-01-01 to 2026-06-30, validation 2026-07-01 to 2026-12-31 (HFM XAUUSDc). The 2026 final-test lock is gone, so no data is left unseen. Only data after 2026-12-31 is locked, and none exists yet. Reason given: the spread is 34 now, and older years cost less. Costs: about 11 months of bars (about 322,000), so t statistics are weaker. A pass here is not proof: choices made on research and checked on validation have no untouched data behind them. The 1,061,414 bars before 2026 were deleted from `hfm.db` the same day (user decision, recollectable from the broker). A forward test on new data after the year ends, or a demo forward run, is the clean check. 2026 spread was already seen in aggregate. Not yet rerun.

### Spread bands and measured slippage (2026-11-27, user decision)

Measured on the real HFM account (read-only, deal history 2026-09-07 to 2026-11-26): spread 34 flat, up to 36 on ticks, 1% of bars above 41, max 46. Stop and target fills: 286 of 286 at the stated level, zero slippage. Market fills against the last quote (97 deals, rough): entry median 1, mean 4, p90 22 points. Exit median 3, mean 9, p90 30. Commission, fee and swap all 0.0. Changes: the spread state is now against the recent median in points (normal up to 2 above, so 34 to 36; wide up to 12 above; abnormal beyond, so above 46), not multiples. Slippage is 5 points in and 8 points out (`SLIPPAGE_POINTS`, `SLIPPAGE_EXIT_POINTS`), widening up to 4 times in fast markets (the p90 fills sit near that cap). Round trip at 34 points: $0.34 + $0.13 = $0.47. Earlier specs used 5 points a side, so their pass bars were lower. Any new strategy version states its own bar. Not rerun on HFM yet.

### HFM as the only research source (2026-11-27, user decision)

After "Max bars in chart" was set to Unlimited, HFM `XAUUSDc` M1 history loaded: 1,383,709 bars, 2023-01-03 to 2026-11-27, in `hfm.db` (dataset 3). Periods: research 2023-01-01 to 2024-12-31, validation 2025, final test 2026 locked. Median spread by quarter rose from 22 (2023 Q1) to 30 (2024) to 34 (since 2025 Q4), flat at 34 all of 2026. No quality problems; 1,111 gaps are weekends and holidays. 2026 spread was seen in aggregate before the lock, so the lock is not fully clean. Not yet rerun: gate, S001, S002 and regime reports on HFM data. Open: HFM scalping terms, commission, `trade_allowed` is false.

### Live data switch (2026-11-27)

The user decided that all research uses the earlier broker's live history (database since deleted). History starts 2024-11-15. Periods (UTC, `config/app.toml`): research 2024-11-15 to
2025-06-30, validation 2025-07-01 to 2025-12-31, final test 2026-01-01 onward, still locked (user choice: even split).
The 2023 to 2024-10 demo data and the demo database are no longer used. Every report was rerun on the live data and the
saved records in `results/` now hold the live runs. The demo-data numbers in the sections above are history, kept for the
record, and the demo records are in git. Bar spread on the live account is 5 points ($0.05) in research and 4 in
validation, against 18 on the demo. Live history has a 212-hour gap from 2025-01-15 (inside research), 98 of 103 weekly
reopens fall at Sunday 18:00 New York time, 4 at 19:00 and 1 at Monday 03:00 (not checked). Spread by session is flat.
Costs are 2% to 7% of a typical 1-minute range, against 20% to 56% on the demo. These are the old costs: the live
quote is 26 points now, so history is not today's cost. Commission and swap 0 (user's statement), slippage unknown.

Results on live data (research and validation only, same pass bars computed from the live spread):

- vol_state works (low 1.59, normal 2.17, high 3.41, abnormal 5.27 forward volatility, research). trend_state fails
  again (ranging 0.115, trending 0.105).
- Trend persistence: M5, M15, M60 all fail (largest research t is +1.82 at M60, validation -0.43).
- S001 v0.2: best tail reversal $0.055 over 3 minutes against a $0.05 bar, but t = +0.35 (161 days), so not significant.
  Rejected. The reversal after drops is about the same size as on the demo data ($0.04 to $0.06). The spread is lower, but
  the data is a third of the length, so the t statistic cannot reach 2.8.
- S001 v0.3 (gate on): bar $0.15, best $0.050 (t +0.31). At a flat 41 points the bar is $0.51, best $0.065. Rejected.
- S002 (compression breakout): +$0.005 at 5 minutes (t +1.13), +$0.017 at 10 (t +1.57), +$0.048 at 15 (t +1.94), against a
  $0.15 bar and above-zero placebos (random times 95th percentile $0.07 to $0.13). Rejected. Closest result so far, still
  not significant.
- Spread gate: opens 98% of bars at the live spread. At a flat 41 points it opens 60%, 77%, 93% for 3, 5, 10 minutes.
- Limits: 13.5 months is short, so t statistics are weaker than before. The spread is a constant broker setting, so the
  gate's spread logic has little to react to. Rejections are on pre-declared bars, not retuned.

### Phase 3: Backtesting and first strategy

> 2026-11-27: the strategy specs, code and result records for S001 to S008 were deleted at the user's request. All were rejected. The text below is the history of those tests, and the files it names are in git up to commit `7b4d0ba`. Only V001 (volatility forecast) remains.

**Status:** Started 2026-11-27, still open on 2026-11-28. Phase 2 is closed except tick features (not
possible yet) and charts. Nine strategies (S001 to S004 and S007 to S011, some with several versions) are rejected at step 0 on the research period. S005 and S006 were dropped at the user's request. S008 (daily momentum) was the closest. No backtester
was built, because no strategy earned one. The scoreboard is in `README.md` and the numbers are in the decisions log of `.claude/CLAUDE.md`.

Update 2026-11-27: the user approved the spec with refinements (v0.2). **S001
is rejected at step 0** (`scripts/shape_study.py`, `research/shape.py`,
research period only, 168,227 eligible bars, record
`results/2026-11-27_s001_shape_study.json`). The pass bar was a reversal above
the spread ($0.19) with t above 2.8 in a tail bucket.

- After a big down move (lowest decile, mean z of -2.06) price rises back by
  $0.039 over 3 minutes (t = +3.97), $0.035 over 5 and $0.023 over 10. That is
  statistically real but about a fifth of the spread. It would still lose
  money at zero commission and zero slippage.
- After a big up move (highest decile) there is no reversal (t between -0.6
  and +1.1, and the sign turns negative at 10 minutes).
- Middle buckets show nothing. The future-data test on z passes.
- Reading: a small reversal after sharp drops exists on 2023 to 2024 data. It
  is too small to trade at this broker's cost. Validation and 2026 were not
  loaded, so nothing was tuned on them. Not tested: ticks (no research-period
  ticks exist), other bar sizes, other move definitions.
- Stop rule from the spec: next is idea B (compression breakout), only if the
  user says so. No backtester has been built, because step 0 did not justify one.
- Ticks from 2026-07-08 onward are stored (dataset 4, database now 2.4 GB) and
  not analysed, since all of them are inside the locked period. The tick
  collector now fetches a week at a time. The tick quality report was not run
  on this dataset because it is too slow on 25 million ticks.

Update 2026-11-27 (later): **S001 v0.3 (with the spread gate) is also rejected at step 0**
(`scripts/shape_study_gated.py`, record `results/2026-11-27_s001_v03_gated_shape.json`,
pass bar written in the spec before the run). Bar: a tail bucket must reverse by more than
$0.29 (median spread plus 5 points slippage a side) with t above 2.8. Best result: $0.038 over 3
minutes (t 2.92), $0.030 over 5, $0.016 over 10. At a flat 41 points the bar is $0.51 and the best
is $0.027. The gate did not make the reversal bigger. Versions tried: 3. Not retuned, validation and
2026 not loaded. Next under the stop rule is idea B, only if the user says so.
**S002 (idea B, compression breakout) rejected at step 0, 2026-11-27**
(`scripts/breakout_study.py`, `research/breakout.py`, record `results/2026-11-27_s002_breakout_step0.json`,
spec `docs/strategies/S002_compression_breakout.md`, approved by the user, research period only). Bar: continuation above
$0.29 with t above 2.8, at least 1,000 trades, above both placebos. Result: +$0.002 at 5 minutes (3,965 trades, t +0.34),
-$0.024 at 10 minutes (t -0.70), -$0.015 at 15 minutes (t +0.01). No continuation after a quiet spell. Under the
stop rule both scheduled ideas are rejected: stop and rethink. Rethinking could mean slower holds, a cheaper account, or
not trading. No new idea without the user's say.
**S010 (user's signal: follow the first 5-minute candle of each hour) rejected at step 0, 2026-11-27** (`scripts/hourcandle_study.py`, `research/hourcandle.py`, record `results/2026-11-27_s010_hourly_first_candle_step0.json`, spec `docs/strategies/S010_hourly_first_candle.md`). Medium: 825 trades, net -$0.15 to -$0.45. Big: 202 trades, net positive at 10 and 15 minutes but t near zero and under the placebo bar. Open item: none for this idea. No new idea without the user's say.
**S010 v0.2 (1:2 stop and target, user request) also rejected at step 0, 2026-11-27** (`scripts/hourcandle_rr_study.py`, record `results/2026-11-27_s010_v02_rr_step0.json`). Medium: 807 trades, net -$0.02, t +1.18. Big: 201 trades, net +$0.22, t +0.28, under the placebo bar. Target hit 31%, as a random walk gives.
**S011 (catch hour-long runs, user request) rejected at step 0, 2026-11-28** (`scripts/trendrun_study.py`, record `results/2026-11-27_s011_trend_run_step0.json`, spec `docs/strategies/S011_trend_run.md`). A ride: 620 trades, net -$1.10, t -0.47, below placebo. B straddle sized by V001: 1,696 trades, net -$0.49, both halves negative. Not run on validation. No new idea without the user's say.
Rerun 2026-11-27 (user request): v0.2 gives the same numbers. v0.3 at a 2 times gate is still
rejected: best $0.035 over 3 minutes (t 3.58) against $0.29, and $0.046 (t 2.66) against $0.51 at a
flat 41 points. The 2 times setting was chosen after the 3 times result.

Deliverables: - Event-driven or otherwise execution-aware backtesting
framework. - Bid/ask-aware fills where data permits. - Spread,
commission, swap, and slippage modelling. - One clearly specified
baseline strategy. - Out-of-sample and walk-forward reports.

**Exit criteria:** The strategy has a documented result, including
costs, sample size, drawdown, uncertainty, and limitations. Passing is
not guaranteed.

**Result, S017 intraday regime detector (bullish, bearish, ranging), 2026-11-28 (rejected).** Two statistical models on
M15 bars from M1 (dataset 4), fitted or set on 2025 and tested on 2026 with frozen numbers. H: three-state Gaussian hidden
Markov model on volatility-standardised returns, forward filter only. T: t-statistic of the 16-bar (4-hour) slope of log
price, bullish above +2, bearish below -2. Test: does the label predict the next hour (hourly samples, day totals for t,
bar t above 2.3) and is ranging less efficient next hour. H found size states, not direction (rare high-volatility
"bearish" state, 90 to 106 samples a year). T has stable labels but no prediction: pooled direction edge +0.45 bp (2025,
t 1.07) and +0.06 bp (2026, t 0.10). Ranging is not choppier than the others (efficiency 0.50 to 0.52 everywhere). Labels
describe the last 4 hours and say nothing about the next one. Spec `docs/strategies/S017_intraday_regime.md`, record
`results/2026-11-28_regime_models.json`. Versions tried: 1. Rerun with `statsmodels` Markov switching in place of the numpy hidden Markov model gave the same result
(2026 pooled edge -1.08 bp, t -1.47), so the code was not the cause.

**Result, S016 intraday search, 1-hour hold or 1:1.5, 2025 search and 2026 test, 2026-11-28 (rejected).** M1 bars
from 2025-01-02 recollected from HFM as dataset 4. 32 signals with two exits each, 64 tries: each broker-clock hour
(side learned on 2025), London and New York 30-minute opening range follow and fade, Asian range at London follow and
fade, prior-day high and low break and sweep. Cost $0.47. Screen on 2025 (150 trades, t above 3.0, both halves positive):
none passed. Best: hour 22 broker time long (15:00 New York), 1-hour hold, 228 trades, net +$0.87, t 2.02. That is about
what the best of 64 random tries gives. Look only on 2026, not a pass: hour 22 long 207 trades, net +$0.32, t 0.27,
halves +$2.06 / -$1.22. Its 1:1.5 version net +$0.04. Prior-day break 1:1.5 net -$0.57. All under the random-side 95th
percentile. Gold rose about 50% in 2025, so a long-only hour gets some drift for free. Spec
`docs/strategies/S016_intraday_search.md`, record `results/2026-11-28_intraday_search.json`. Versions tried: 1.

**Result, S015 OU mean reversion, M15 signal, M5 entry, 2026-11-28 (not enough trades, no pass).** OU fit on the
last 64 M15 closes, fade when price is 2 or more spread units from the centre and the half-life is 2 to 16 bars,
enter on the first M5 bar that closes back toward the centre. Version A (1-hour hold): 65 trades, net -$4.36, t -1.37,
wins 48%. Version B (stop 1 ATR, target 1.5 ATR, 1-hour cap): 86 trades, net -$1.92, t -0.97, wins 37%. Both under the
300-trade floor, both negative in net and far below the random-side 95th percentile only because the samples are tiny
(random-side 95th percentile +$4.2 and +$2.8). A stretch of 2 or more happens on 4.9% of bars, and clusters, so one
trade at a time leaves few trades. No claim either way. Loosening the stretch or the half-life would be a new
version, only with the user's say. Spec `docs/strategies/S015_ou_reversion.md`, record `results/2026-11-28_ou_reversion.json`.
**v0.2 (stretch 1.5, user's say, bar written first, t bar 2.5):** still under 300 trades. A: 206 trades, net -$2.65,
t -2.14, wins 46%, both halves negative, random-side mean -$0.42. B: 268 trades, net -$1.17, t -1.19, wins 42%, both
halves negative, random-side mean -$0.15. Both lose more than random sides, so stretches did not snap back at 1 hour
(a lean to continuation, not tested as an idea). Verdict: not enough trades, no edge seen, the idea stops here as the
spec said. Record `results/2026-11-28_ou_reversion_v02.json`.

**Result, S014 intraday momentum with a 4-hour hold, 2026-11-28 (rejected at step 0).** Daily momentum made
intraday: H1 bars, direction from the last 4, 12 or 24 hours, fixed 4-hour hold, no stop, volatility-scaled, cost 1.2
bp round trip. Research 2018-04 to 2022-12, 7,091 trades each. Gross +0.23, +0.11, +0.11 bp against a 1.2 bp cost, net
-0.97, -1.09, -1.09 bp, t -3.04, -2.54, -2.99. Every year negative, both halves negative. Beats always-long (-1.30 bp)
only because that is negative too, and is under the random-side 95th percentile. Validation not run. 2026 only
(asked by the user, 1,353 trades, reported only, not unseen): L4 net -0.98 bp (t -0.46), L12 net +2.51 bp (t 1.54,
both halves positive, above the placebo 95th percentile), L24 net -0.13 bp (t -0.46). L12 misses the t bar of 2.4
and was negative in 2018 to 2022, so it is not a pass. 2025 only (asked by the user; inside the validation window,
so that look is now used, reported only): 1,489 trades, L4 net -0.18 bp, L12 -0.41 bp (t -0.64), L24 +0.31 bp (t 0.81);
always long +1.36 bp. The best lookback changes every period (L12 in 2026, L24 in 2025, none in 2018 to 2022), the
sign of a result that is noise. Spec
`docs/strategies/S014_intraday_momentum_4h.md`, record `results/2026-11-28_intraday_momentum.json`.

**Result, S013 volatility-scaled momentum on M15, 2026-11-28 (rejected at step 0).** Enter with an 8-bar move of at
least 1 normalised unit, stop at 1 ATR, target 1.5 or 2 times that, 4-hour cap, research period only. 1:1.5: 614
trades, net -$1.78, t -2.15, wins 39%. 1:2: 551 trades, net -$2.23, t -2.50, wins 32%. Both halves negative, both
under the random-side 95th percentile (+$0.43 and +$0.41). Win rates are what a random walk gives for those ratios.
The random-side runs average -$0.67 and -$0.90, below one cost, because the same-bar rule assumes the stop first.
Momentum entries lose more than random ones, a small lean to reversal. Spec: `docs/strategies/S013_vol_scaled_momentum_m15.md`,
record `results/2026-11-28_momentum_rr.json`. Not run on validation.

**Result, S012 trend or reversal after a bar, 2026-11-28 (rejected at step 0).** After a finished M5, M15 or M30
bar, trade the next bar with it (trend) or against it (reversal), by session, all bars or big moves only. 60 cells,
research period only, cost $0.47. Pass bar (1,000 trades, net above 0, day-level t above 3.3, both halves positive)
written in `docs/strategies/S012_trend_vs_reversal.md` before the run. None passed. Gross before cost is between
-$1.34 and +$0.66 per trade, mostly under $0.20 at M5, so no cell reaches the cost. The best net cells have under
350 trades and t under 1.2. Validation not run. Record: `results/2026-11-28_persistence_edge.json`. Also added
descriptive session studies: `scripts/session_behavior.py` (H1, 2024 to 2026) and `scripts/session_timeframes.py`
(M5, M15, M30, 2026).

**Result, second laptop setup and cost checks 2026-11-28.** The HFM database was rebuilt on a new
machine (M1 321,854 bars from 2026-01-01, D1 and H1 from 2017). V001 was rerun there and
reproduces: research R-squared 0.366, 0.446, 0.478 and validation 0.376, 0.464, 0.517 at 5, 10 and
30 minutes (old record 0.367, 0.449, 0.487). Row counts differ by about 10 bars, so recollected data
is not byte-identical, and old record fingerprints will not match. Three cost checks:

- **Commission and swap are 0** (`scripts/fill_check.py`): all 2,320 deals in XAUUSDc from
  2026-09-07 to 2026-11-26 show 0 commission, 0 swap and 0 fee. Confirms the user's statement for
  this period. Swap was not tested on multi-day holds beyond what these deals contain.
- **Slippage** (same script, 1,148 market entries and 798 market exits, measured against the order's
  `price_current`, which equals the tick quote at the request for 91 of 91 deals still inside the
  tick history): entries median 0 points, mean 2.6, p90 9, p99 35, max 99. Exits median 0, mean 3.6,
  p90 15, p99 30. 72% fill exactly at the quote and none better. The model (5 in, 8 out) is above
  the measured means and about at the p90. Not measurable: 184 stops and 102 targets (the close
  order stores the fill price as its own price and no level), 14 margin stop-outs, 68 pending
  orders. Stops are where slippage is usually largest, so 8 out may be low for stops. The older
  claim "stops and targets filled at the level" cannot be shown from this history. HFM keeps ticks
  for about two weeks only.
- **Spread 2020 to 2026** (`scripts/spread_history.py`, H1 and M1 bar spread, median points): 17 in
  2021, 19 in 2023 Q1, 25 in 2023 Q2 to Q4, 27 to 29 in 2024, 27 to 33 in 2025, 34 from 2026 Q1.
  M1 in 2026 is 34 every month with p99 41 to 54 (max 65). It moves in steps, so it looks like a
  broker-set value, not a live market quote. In dollars the spread doubled since 2020 ($0.17 to
  $0.34), but gold tripled in price, so in basis points of price it fell (0.96 in 2020, 1.29 in 2023,
  0.77 in 2026). Against the typical H1 range it fell from 3.6% to 7.5% (2020 to 2023) down to 2.0%
  in 2026, because dollar volatility rose faster. The August 2026 median of 8 points mentioned in
  the handover is not in this data (August 2026 M1 median is 34).

### Phase 4: Risk and simulation

Deliverables: - Central risk engine. - Position sizing based on broker
specifications. - Simulated order lifecycle. - Kill switch. - Risk and
decision logs.

**Exit criteria:** Invalid or over-limit orders are rejected
consistently; simulation can replay strategy decisions.

### Phase 5: MT5 demo execution

Deliverables: - Broker adapter. - Demo order execution. - Order/position
reconciliation. - Trade management. - Execution-quality measurement. -
Restart and disconnect recovery tests.

**Exit criteria:** Demo operation is stable and all orders, fills,
rejects, and position states are reconciled and auditable.

### Phase 6: Controlled live readiness

Deliverables: - Broker policy review. - Final risk configuration. -
Live-mode confirmation process. - Operational checklist. - Monitoring
and emergency procedures. - Small-scale deployment plan.

**Exit criteria:** Explicit human approval after successful demo and
operational testing. Live mode remains disabled until this approval.

### Phase 7: Ongoing research

Potential future work: - Additional strategy families. - More robust
regime models. - Statistical learning where justified. - Strategy
portfolio allocation. - Drift and degradation detection. - Improved
execution modelling. - Optional dashboard.
