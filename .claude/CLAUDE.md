# CLAUDE.md — Project ZXCV

Source of truth for this project. Keep it short and true.

> **Status: project abandoned by the user on 2026-11-28.** Seventeen strategy ideas and searches were rejected. Nothing
> trades and no order code exists. Do not start new work unless the user reopens the project. The rules below stay as
> the record of how it was run.

## Required skills (read this first)

The skills in `.claude/skills/` are **mandatory**, not optional. Load the matching skill with the Skill tool **before** the work, not from memory. If a skill is skipped, say so and why.

| Skill | Use it when |
|-------|-------------|
| `dev-terse` | **Every reply.** Answer first, no filler, read less. Full sentences for risks and anything saved outside chat. Off only when the user says "normal mode" |
| `dev-lean` | Writing or changing code. Smallest complete change, never-cut list, how to work on a feature, bug, unknown failure or check |
| `dev-code` | Writing or changing code. Simple, readable, efficient, safe with money and data |
| `dev-new-dependency` | Before adding a package, API, data feed, service or account |
| `dev-review` | Before a commit that touches strategy, backtest, costs, time, risk or execution, and when asked to review or audit. Reports only |
| `dev-ship-check` | Before a commit that touches risk, orders, sizing, secrets, the database or deploy files, and before any step toward live trading |
| `dev-docs` | At the end of every milestone or any change to code, rules, setup or results |
| `dev-commit` | Before every commit, push or PR. Plain human messages, no AI attribution, even if a tool reminder asks for it |
| `dev-report` | When reporting results, choices or finished work to the user |

Order for a normal task:

1. Code change: `dev-lean` and `dev-code` first.
2. New Python package: install and use it without asking (user decision 2026-11-28). Declare it in `pyproject.toml`, log it in the decisions log, say so in the report. New paid service, API, data feed or account: `dev-new-dependency` first, and wait for the user's yes.
3. Before committing risky areas: `dev-review`, then `dev-ship-check`.
4. At the end: `dev-docs`, then `dev-commit`, then `dev-report`.

Working rules on top of the skills:

- Reply terse and in plain English (`dev-terse`, `dev-report`). Plain English wins if the two clash.
- Make the smallest complete change. Close with what you skipped and any risk (`dev-lean`).
- Mark a deliberate shortcut with `# shortcut: <limit>, <when to upgrade>`. List them with `git grep -nE '#\s*shortcut:'`.
- Always update `docs/ROADMAP.md` when a phase step starts, finishes or changes: tick the box, add the date and any open items. Do it in the same commit as the work.
- Stage named files only, never `git add -A`. Do not push unless the user says so.

---

## Project description

**Project ZXCV** is a modular, broker-aware quantitative trading system for researching, evaluating and executing systematic XAUUSD (gold) strategies through a retail MetaTrader 5 account. Stack: Python and MT5. Full spec: `docs/Project_ZXCV_PRD.md` (version 0.1).

Working principle: research first, validate second, automate execution last. The main goal is to find out whether any repeatable edge survives realistic spread, commission, swap, slippage and other costs. Profitability is never assumed, and a rejected strategy is a valid result.

### Principles from the PRD

1. Evidence over assumptions. Every strategy is a hypothesis until it passes testing.
2. Research before automation. Build reliable data and validation tools before enabling live orders.
3. Risk has veto power. No signal can bypass risk controls.
4. One active broker at a time. Broker-specific logic sits behind an adapter so the broker can change without rewriting research and strategy code.
5. No false HFT claims. This is a retail quantitative system, not institutional high-frequency trading.
6. Auditability. Log every signal, decision, order, fill, rejection and risk event.

### Rules that do not change

- Plain Python. No LLM in the trading path.
- Paper or test mode is the default. Live trading is switched on on purpose, never by a code default.
- Fail closed: bad, stale or missing data means no trade.
- Parameter changes are never applied automatically.
- Secrets live in `.env` only. Never commit `.env`, databases or logs.
- All broker access goes through the broker adapter. All database access goes through one state module.

### What is in the repo now

| Path | What it is |
|------|------------|
| `docs/Project_ZXCV_PRD.md` | Product requirements and technical blueprint (v0.1) |
| `docs/ROADMAP.md` | Phases 0 to 7, split out of the PRD (section 15) |
| `.claude/skills/` | The nine `dev-*` skills above |
| `config/app.toml` | Mode, symbol, log level. Only research and simulation modes are accepted |
| `src/zxcv/core/` | `config.py` (load and validate), `logging.py` (JSON logs, secrets removed) |
| `src/zxcv/main.py` | Safe entry point, research mode |
| `src/zxcv/broker/mt5_inspect.py` | Read-only MT5 inspection. No order calls |
| `scripts/inspect_mt5.py` | Runs the inspection and prints a report |
| `src/zxcv/core/clock.py` | The only place broker time becomes UTC or Malaysia time |
| `src/zxcv/data/` | `storage.py` (the one database module), `validation.py`, `historical.py`, `collector.py`, `report.py` |
| `src/zxcv/core/splits.py` | Which research period a time falls in (research, validation, locked test) |
| `scripts/collect_history.py`, `monitor_quotes.py`, `validate_data.py`, `check_history.py` | Collect bars and ticks, watch live quotes, print the quality report, check gaps and time zone |
| `src/zxcv/research/` | `data.py` (loads bars as UTC DataFrames, refuses the locked final-test period), `costs.py`, `features.py`, `leakage.py` (future-data test), `sessions.py`, `regimes.py` |
| `scripts/cost_profile.py`, `feature_report.py`, `regime_report.py` | Reports on the research and validation periods |
| `scripts/fill_check.py`, `scripts/spread_history.py` | Slippage, commission and swap from the account's deal history, and the broker spread by quarter since 2020. Read-only |
| `src/zxcv/research/spread_gate.py`, `scripts/spread_gate_report.py` | Spread gate: round-trip cost, spread state against its recent median, optional adaptive slippage, and allow only if expected move is at least 2 times cost. Research code, no orders |
| `src/zxcv/research/entry_plan.py` | Entry plan that adapts to the live spread: cost, skip if too wide or move too small, entry, stop and target set from bid and ask. Pure function, no orders, no sizing |
| `src/zxcv/research/coinflip.py`, `volstructures.py`, `rwstrategies.py`, `scripts/coinflip_study.py` | S009: simulator for market and pending orders on M1 bars (two same-bar rules) and the volatility coin flip study by session. Restored from git after the S00x deletion because S009 needs them. Rejected |
| `src/zxcv/research/volforecast.py`, `scripts/volatility_study.py` | V001: forecast of the next 5, 10, 30 minutes of volatility (size, not direction), least squares on past volatility and time of day. Passed on research and validation |
| `src/zxcv/research/hourcandle.py`, `scripts/hourcandle_study.py`, `scripts/hourcandle_rr_study.py` | S010: follow the first 5-minute candle of each hour. v0.1 fixed holds of 5, 10, 15 minutes, v0.2 stop at half the candle body and target 2R, 60-minute cap. Step 0 on the research period. Both rejected |
| `src/zxcv/research/trendrun.py`, `scripts/trendrun_study.py` | S011: A rides a 15-minute move of 2.5 times normal, B is a straddle sized by the V001 30-minute forecast, both with a trailing stop and a 120-minute cap. Both rejected |
| `src/zxcv/research/persistence_edge.py`, `scripts/persistence_edge_study.py` | S012: trade the next bar with (trend) or against (reversal) the last M5, M15, M30 bar, by session. Rejected |
| `src/zxcv/research/momentum_rr.py`, `scripts/momentum_rr_study.py` | S013: volatility-scaled momentum on M15, stop 1 ATR, target 1.5 and 2 times. Rejected |
| `src/zxcv/research/intraday_momentum.py`, `scripts/intraday_momentum_study.py` | S014: momentum on H1 bars, 4-hour hold, 2018 to 2022 research. Rejected |
| `src/zxcv/research/ou_reversion.py`, `scripts/ou_reversion_study.py` | S015: Ornstein-Uhlenbeck mean reversion, signal on M15, entry on M5, 1-hour hold or 1:1.5. Too few trades to judge |
| `src/zxcv/research/intraday_search.py`, `scripts/intraday_search_study.py` | S016: search of 32 intraday signals (hour of day, opening ranges, Asian range, prior-day high and low) with a 1-hour hold or 1:1.5, search on 2025, test on 2026. `research/data.py` `load_range` loads its fixed dates. Rejected |
| `src/zxcv/research/regime_models.py`, `scripts/regime_study.py` | S017: intraday regime detectors, a three-state hidden Markov model and a slope t-statistic, labels bullish, bearish, ranging. Rejected, labels do not predict the next hour |
| `scripts/session_behavior.py` | Descriptive: gold by market session 2024 to 2026 from H1 bars (movement share, range, drift, autocorrelation, spread). Result in `results/2026-11-28_session_behavior.json` |
| `scripts/session_timeframes.py` | Same by session on M5, M15, M30 built from M1, 2026 only, plus variance ratio. Result in `results/2026-11-28_session_timeframes.json` |
| `scripts/gold_behavior.py` | Descriptive study of how gold behaves (size, timing, autocorrelation, volatility clustering), research period |
| `src/zxcv/research/session_cost.py`, `scripts/session_report.py` | Spread against movement by session, big days and the first-Friday data window |
| `C:\ZXCV-data\hfm.db` | Research database, HFM `XAUUSDc`: M1 bars 2026 (dataset 1), D1 (dataset 2) and H1 (dataset 3) bars from 2017-10-11, M1 bars from 2025-01-02 (dataset 4, for S016) (not in git). `.env` sets `ZXCV_DB_PATH` to it |
| `.env` settings | `ZXCV_DB_PATH` (database), `ZXCV_MT5_PATH` (which terminal64.exe, needed with two MT5 installs), `ZXCV_MT5_SYMBOL` (exact broker symbol, needed when the name is ambiguous, for example `XAUUSDc` on HFM), `ZXCV_MT5_LOGIN`, `ZXCV_MT5_SERVER` |
| `docs/HANDOVER.md` | Short state-of-the-project note for starting a new session or laptop. Keep it current |
| `docs/strategies/` | Strategy specifications, one per strategy. Written and approved before any strategy code. S001 and S002 both rejected |
| `src/zxcv/research/experiments.py`, `results/` | Experiment records: code commit, data fingerprint, parameters, results. `verify` checks the data still matches |
| `src/zxcv/research/horizons.py`, `scripts/horizon_report.py` | Trend persistence test on M5, M15 and H1 bars built from M1 |
| `tests/` | 172 tests. Fake MT5, no real terminal |

Phases 0, 1 and 2 are built and pushed (Phase 2 lacks tick features and charts). Phase 3 stopped, project abandoned 2026-11-28: seventeen ideas (S001 to S004, S007 to S017) rejected, S005 and S006 dropped, no backtester (none earned one). See `docs/HANDOVER.md` for the current state and next options.

### Commands

| Command | What it does |
|---------|--------------|
| `python -m pip install -e ".[dev]"` | Install |
| `python -m pytest -q` | Tests |
| `python -m zxcv.main` | Start in research mode |
| `python scripts/inspect_mt5.py` | Read-only MT5 report. Exit 0 means all checks passed |
| `python scripts/collect_history.py` | Store bars and ticks in `data/zxcv.db` |
| `python scripts/monitor_quotes.py --seconds 60` | Store live quote changes |
| `python scripts/validate_data.py` | Quality report. Exit 0 only if all datasets are ok |

No linter is set up yet.

### Decisions log

| Date | Decision | Why |
|------|----------|-----|
| 2026-11-28 | **Project abandoned.** Docs marked, everything committed and pushed | User decision, after S001 to S004 and S007 to S017 were all rejected and the intraday search and regime detectors found nothing at 1-hour holds either. V001 (volatility size) is the only thing that passed, and it gives no direction |
| 2026-11-28 | `statsmodels>=0.14` added to `pyproject.toml` (already installed, brings `scipy`). Used only by the S017 Markov-switching check in `research/regime_models.py` | User said packages need no approval (see the working rules). Free, maintained, no data sent anywhere |
| 2026-11-28 | S017 (user asked: build an intraday regime detector, bullish, bearish, ranging, with statistical models) rejected. H: three-state hidden Markov model (own numpy code, no new package) fitted on 2025, forward filter only. T: slope t-statistic over 16 M15 bars. Neither label predicts the next hour on 2026 (pooled edge -1.09 bp t -1.48 for H, +0.06 bp t 0.10 for T), and ranging is not less efficient next hour. H splits by volatility size, not direction. Versions tried: 1. Stop rule applies | Pass bar written in `docs/strategies/S017_intraday_regime.md` before the run. Same finding as the earlier `trend_state`: only the volatility label carries information |
| 2026-11-28 | S016 (user asked: find an intraday strategy, 1-hour hold or 1:1.5, 2025 and 2026 data only) rejected. M1 from 2025 recollected as dataset 4. 64 tries (24 broker hours, London and New York opening ranges, Asian range at London, prior-day break and sweep, each with both exits). Search on 2025: none passed the screen (t above 3.0). Best was hour 22 broker time long, 1-hour hold, net +$0.87, t 2.02, about what luck gives for the best of 64. Look-only on 2026: hour 22 net +$0.32, t 0.27, second half negative. Versions tried: 1. Stop rule applies | Spec and bars written in `docs/strategies/S016_intraday_search.md` before the run. Record `results/2026-11-28_intraday_search.json` |
| 2026-11-28 | S015 (user asked: OU mean reversion, signal M15, entry M5, 1-hour hold or 1:1.5) no verdict, under the 300-trade floor. A (hold 1 hour): 65 trades, net -$4.36, t -1.37. B (1:1.5): 86 trades, net -$1.92, t -0.97. Stretch of 2 or more on 4.9% of bars and clustered. v0.2 (user asked to loosen, stretch 1.5, bar written first): still under 300 trades. A 206 trades, net -$2.65, t -2.14. B 268 trades, net -$1.17, t -1.19. Both lose more than random sides, no snap-back seen. Idea stops here. Versions tried: 2. Stop rule applies | Pass bar written in `docs/strategies/S015_ou_reversion.md` before the run. Not run on validation |
| 2026-11-28 | S014 (user asked: daily momentum made intraday, max 4-hour hold) rejected at step 0. H1 bars, lookbacks 4, 12, 24 hours, fixed 4-hour hold, cost 1.2 bp. Research 2018 to 2022, 7,091 trades. Gross +0.1 to +0.2 bp against a 1.2 bp cost, net about -1 bp, t -2.5 to -3.0, every year negative. Versions tried: 1. Stop rule applies | Pass bar written in `docs/strategies/S014_intraday_momentum_4h.md` before the run. Not run on validation |
| 2026-11-28 | S013 (user asked: volatility-scaled momentum, M15 only, 1:1.5 and 1:2) rejected at step 0. 1:1.5: 614 trades, net -$1.78, t -2.15. 1:2: 551 trades, net -$2.23, t -2.50. Both halves negative, below the random-side 95th percentile. Momentum entries lose more than random ones. Versions tried: 1. Stop rule applies | Pass bar written in `docs/strategies/S013_vol_scaled_momentum_m15.md` before the run. Not run on validation |
| 2026-11-28 | S012 (user asked: does trend or reversal have an edge) rejected at step 0. Next bar with or against the last M5, M15, M30 bar, by session, all bars and big moves. 60 cells, none passed. Gross before cost is under $0.20 at M5 and never reaches the $0.47 cost with enough trades. Versions tried: 1. Stop rule applies | Pass bar (t above 3.3 for 60 tries, both halves positive, 1,000 trades) written in `docs/strategies/S012_trend_vs_reversal.md` before the run. Not run on validation |
| 2026-11-28 | S011 (user asked how to catch hour-long runs, both versions) rejected at step 0. A, ride a 15-minute move of at least 2.5 times normal with a trailing stop at half the move: 620 trades, net -$1.10, t -0.47, wins 32%, both halves negative, under the placebo 95th percentile (+$0.31). B, straddle at plus and minus the V001 30-minute expected move D, trailed: 1,696 trades, net -$0.49, t +0.69 (day level, trade-level mean is negative), both halves negative. Constant D instead of V001 is worse (-$1.25), so V001 helps a little but not enough. Versions tried: 1. Stop rule applies | Cost is small against an hour-scale move, but no way of entering a run after it starts beat random. Pass bar written in `docs/strategies/S011_trend_run.md` before the run, not run on validation |
| 2026-11-27 | S010 v0.2 (same signal, exit changed by the user to a 1:2 stop and target: stop at half the first candle's body, target 2R, 60-minute cap, R under one cost skipped) rejected at step 0. Medium: 807 trades, net -$0.02, t +1.18, halves +0.32 / -0.33, target hit 31%, stop 67%. Big: 201 trades, net +$0.22, t +0.28, halves +0.53 / -0.07, under the placebo 95th percentile (+$0.60). Hit rate is the 1-in-3 a random walk gives. Versions tried: 2. Stop rule applies | User asked for 1:2 instead of a fixed hold after seeing a chart. Pass bar written in spec section 8 before the run. Not run on validation |
| 2026-11-27 | S010 (user's signal: follow the first 5-minute candle of every hour, enter at the :05 open, hold 5, 10, 15 minutes) rejected at step 0. Medium (z 1.0 or more): 825 trades, gross +$0.02 to +$0.32, net -$0.15 to -$0.45, t within noise, below the placebo 95th percentile, under the 1,000-trade floor. Big (z 2.0 or more): 202 trades, net +$0.35 and +$0.61 at 10 and 15 minutes but t -0.05 and +0.38, far below the placebo bar: not enough data, not an edge. Hours and sessions are noise (reported only). Versions tried: 1. Stop rule applies | User supplied the signal. Pass bar written in the spec before the run. Spec in `docs/strategies/S010_hourly_first_candle.md` |
| 2026-11-27 | S009 volatility coin flip, all sessions (random side, target and stop one forecast move D away, V001 forecast, 20 seeds) rejected at step 0. Net -$0.39 per trade, t -12.8, every session negative (overlap -$0.33 to New York -$0.43), target reached before stop 44.5%. It is the S007 R1 benchmark again, same number. Versions tried: 1. Stop rule applies | User asked for it as a real strategy. Spec reused the S004 bar. A coin on a random walk loses about one cost. Spec kept in `docs/strategies/S009_vol_coin_flip.md` |
| 2026-11-27 | **All S00x strategy specs, code, tests and result records deleted** (S001 to S008). Only V001 stays under `docs/strategies/`. This log keeps what each one found, so nothing is retried by mistake. The files are in git history up to commit `7b4d0ba` | User decision. Every strategy had been rejected at step 0 (S008 at research: positive but under the bar) |
| 2026-11-27 | S008 (daily time-series momentum, lookbacks 20, 60, 120 days, volatility-targeted) rejected at research step 0. All three positive net, monthly t at most 1.46 against a bar of 2.1. 60-day is closest: Sharpe 0.60 against 0.54 always-long, placebo p 0.009. Validation not run, per the spec. Versions tried: 1. Stop rule applies | Pass bar written in the spec before the run, approved by the user. Daily bars from 2017 collected for this. Spec removed 2026-11-27, see git history (last commit with it: 7b4d0ba) |
| 2026-11-27 | **Slow-horizon data added.** D1 (dataset 5) and H1 (dataset 6) bars from 2017-10-11 collected from HFM. The 2026-only rule stays for M1 research, the slow studies use their own periods in the spec. The stored spread field is 0 before 2020, so cost is a fixed assumption there | User said yes to the slow-horizon test after scalping was rejected five times. Daily cost is under 2% of a move |
| 2026-11-27 | S007 random-walk strategies. R1 random-side benchmark loses $0.39 per trade (about one cost), so the simulator is unbiased. R2 (trade against or with the last 10-minute move depending on a 6-hour variance ratio) loses $0.13 per trade, t -0.16, halves flip sign, rejected at step 0. R3: a direction call must be right about 55% of the time at a typical D to pay the $0.47 cost. Versions tried: 1. Stop rule applies | User asked for all three kinds. Pass bar written in the spec before the code. Spec removed 2026-11-27, see git history (last commit with it: 7b4d0ba) |
| 2026-11-27 | S004 (volatility-driven order structures, D from the V001 forecast) rejected at step 0, both. A breakout straddle -$0.98 per trade (conservative), B limit fade -$0.45 (t -2.7, same under both ordering rules). B's loss is about one round-trip cost, so before cost it is near zero, as a random walk gives. Forecast beats plain volatility by $0.02 to $0.03 only. Versions tried: 1. Stop rule applies, no new idea without the user's say | Pass bar written in the spec before the run, approved by the user. Spec removed 2026-11-27, see git history (last commit with it: 7b4d0ba) |
| 2026-11-27 | **V001 volatility forecast passed** research (R-squared 0.37 to 0.49, t above 5.9 against persistence) and validation (R-squared 0.38 to 0.52, top decile 3.2 to 3.6 times the bottom) at 5, 10 and 30 minutes. It forecasts size, not direction. Next: decide how to use it (gate, stops, sizing) as its own spec | User asked for a volatility-based model after gold_behavior showed volatility clusters and direction does not. Pass bar written before the run. Details in `docs/strategies/V001_volatility_forecast.md` |
| 2026-11-27 | S003 (momentum after a large 5-minute move, all sessions) rejected at step 0. Continuation -$0.08, -$0.19, -$0.24 at 3, 5, 10 minutes against a $0.47 bar, the sign leaned to reversal, t inside noise. Versions tried: 1. Stop rule applies, no new idea without the user's say | Pass bar written in the spec before the run, approved by the user. Spec removed 2026-11-27, see git history (last commit with it: 7b4d0ba) |
| 2026-11-27 | **Research uses 2026 only and the 2026 lock is removed.** Research 2026-01-01 to 2026-06-30, validation 2026-07-01 to 2026-12-31. Only data after 2026-12-31 is locked (none exists yet). Earlier years were deleted from `hfm.db` on the same day | User decision. About 11 months of data, so t statistics are weaker, and nothing unseen remains for a final test. Any later pass needs a forward test on new data | 
| 2026-11-27 | Spread state is now in points against the recent median (normal up to 2 above, so 34 to 36; abnormal more than 12 above). Slippage is 5 points in and 8 points out, widening up to 4 times in fast markets. Round trip at 34 points is $0.47 | User decision, from the real HFM deal history: entry median 1 point (p90 22), exit median 3 (p90 30), stops and targets filled at the level, 97 market deals, rough. Replaces the 5-points-a-side guess |
| 2026-11-27 | **Research data is HFM only** (`XAUUSDc`, `hfm.db`, 2023-01-03 onward). Research 2023 to 2024, validation 2025, final test 2026 locked. The earlier broker and its databases were removed. Reports not yet rerun | User decision. HFM spread rose from 22 to 34 points and is flat at 34 in 2026, so the old strategy verdicts (cheaper earlier-broker 2025 data) need a rerun | 
| 2026-11-27 | HFM connected through its own MT5 build, chosen by `ZXCV_MT5_PATH` and `ZXCV_MT5_SYMBOL`. Own database `hfm.db`. Spread is a flat 34 points. No orders, read-only | The generic MT5 does not list HFM. The code never guesses between `XAUUSDc` and `XAUUSD247c` |
| 2026-11-27 | **Research data switched to the live account** (earlier broker, since removed, history from 2024-11-15). Periods: research 2024-11-15 to 2025-06-30, validation 2025-07-01 to 2025-12-31, final test 2026 onward locked. Demo data (2023 to 2025) no longer used. All reports rerun: vol_state works, trend fails, S001 v0.2 and v0.3 and S002 still rejected | User decision. The live spread was 4 to 5 points in 2025 against 18 on the demo, but it is 26 now. Only 13.5 months of history, so t statistics are weaker. Commission and swap 0 per the user |
| 2026-11-27 | S002 (compression breakout) rejected at step 0. No continuation after a quiet spell: +$0.002, -$0.024, -$0.015 at 5, 10, 15 minutes against a $0.29 bar. Both scheduled ideas are now rejected, so the stop rule applies: stop and rethink | Pass bar written in the spec before the run, approved by the user. Details in the spec |
| 2026-11-27 | Adaptive slippage added (`adaptive_slippage`, `spread_gate(..., adaptive=True)`): 5 points a side in a calm market, rising up to 4 times that as 15-minute volatility rises above its recent norm, blank data gives the cap. Off by default | Slippage is unmeasured, so the shape is an assumption. Replace it with measured fills in Phase 5. Effect on the gate is small: 3-minute hold at 41 points opens 14% of bars against 19% |
| 2026-11-27 | Gate and entry plan minimum changed from 3 times cost to 2 times cost (`MIN_RATIO`) | User decision, made after seeing the S001 v0.3 result. The S001 v0.3 rejection used 3 and was not rerun at 2 |
| 2026-11-27 | Adaptive entry plan added (`research/entry_plan.py`): at the moment of a signal it reads bid and ask, costs the round trip, refuses a wide or abnormal spread against the recent baseline or a move under 2 times cost, and moves the target and stop by the spread and slippage. Stop is one expected move net. Placeholders, no strategy uses it yet | User asked for entry that adapts to the current spread (for example 34 points). Sizing stays in Phase 4 |
| 2026-11-28 | Cost checks on the real account history: commission, swap and fee are 0 in all 2,320 deals. Market slippage mean 2.6 points in and 3.6 out (p90 9 and 15), below the model of 5 and 8. Stop and target slippage is not measurable from history. Spread is a stepped broker value: 17 points in 2021, 25 in 2023, 27 to 33 in 2025, 34 in 2026. In basis points of price and against the typical H1 range it is lower now than in 2020 to 2023 | Asked by the user. Details in `docs/ROADMAP.md` Phase 3 |
| 2026-11-27 | S001 v0.3 (spread gate on) rejected at step 0. Best tail reversal $0.038 against a $0.29 bar. Versions tried: 3. Idea B next only if the user says so | Pass bar written in the spec before the run. The gate did not raise the reversal. Details in the spec section 13 |
| 2026-11-27 | Spread gate added (`research/spread_gate.py`). A round trip pays one spread plus slippage on both sides. Gate opens only if the spread is normal against its own trailing median and the expected move (one sd, root-time) is at least 3 times cost. 3, 1.5, 3 and the 5-point slippage guess were fixed before running, not tuned. **Changed the same day by the user to 2 times cost** (see the next row) | Makes a strategy adapt to the spread of the day. Says nothing about direction, so a gate that opens is necessary, not sufficient for an edge |
| 2026-11-27 | Session and news-day cost report added. News is proxied by big-range days (after the fact) and first Fridays, since there is no calendar. Spread is flat across sessions, so only movement differs | Answers where cost against movement is lowest. Adding a news calendar would need `dev-new-dependency` |
| 2026-11-27 | Config is TOML plus `.env`, no YAML. Account identity is checked by login and server, no password stored | TOML is in the standard library, so no new dependency. The terminal is already logged in |
| 2026-11-27 | Time: raw broker server time is stored. Reports convert it to UTC via `broker_timezone = Europe/Athens` and show Malaysia time. Each run checks the zone against a live tick | User is in Malaysia (UTC+8, no summer time). Broker clock and market open both change with summer time. Measured: weekly reopen is Monday 01:00 broker time all year except a few weeks in March and October |
| 2026-11-27 | **Replaces the row below it.** Use 2023 to 2025, lock 2026. Research 2023-01-01 to 2024-12-31, validation 2025, final test from 2026-01-01. Bars recollected as dataset 3. Ticks exist only from 2026-07-08 (all locked), so no tick research yet. 2026 Q1 and 2026 spreads were seen in aggregate before this change, so the lock is not fully clean | User decision. Reports rerun on the new split, same verdicts |
| 2026-11-27 | (Old, replaced) Only data from 2024-01-01 is used. Periods: research to 2025-06-30, validation to 2026-03-31, final test after, locked until Phase 3. Database moved out of OneDrive via `ZXCV_DB_PATH` | User chose 2024 to 2026. The PRD requires separate research, validation and final test data. A synced folder would re-upload a 200 MB file on every write |
| 2026-11-27 | Regime baseline: use `vol_state` only. `trend_state` failed out of sample and is rejected as defined. Regime thresholds are trailing quantiles from earlier bars, never fixed numbers | Volatility rose 46% between periods, so fixed thresholds break. Forward volatility ordered correctly by `vol_state` in both periods. Forward efficiency did not follow `trend_state` |
| 2026-11-27 | S001 (reversal after a large 1-minute move) rejected at step 0. Real but tiny reversal after sharp drops ($0.04 against a $0.19 spread). No backtester built. Next idea (B, breakout) only if the user says so | Pre-declared gate not met on research data. Spec removed 2026-11-27, see git history (last commit with it: 7b4d0ba) |
| 2026-11-27 | Ticks from 2026-07-08 stored as dataset 4, not analysed. The collector fetches a week at a time | They age out of the broker's history. All lie inside the locked 2026 period |
| 2026-11-27 | Every result that feeds a decision is saved as a record in `results/` (commit, data fingerprint, parameters, results) | Reproducibility is a Phase 2 exit criterion. Records are committed |
| 2026-11-27 | Broker tick history starts 2026-07-08, all inside the locked final-test period. Open: how to split ticks, see ROADMAP Phase 3 | Probed with 10-minute samples from 2024 to 2026 |
| 2026-11-27 | Goal confirmed by the user: scalping, holding seconds to a few minutes. Phase 3 strategies target that hold time, tested at the current ~41-point spread as well as a lower one | Answers the open scalping question. Cost is the main hurdle (see ROADMAP Phase 3) |
| 2026-11-27 | No trend label at M5, M15 or H1. Efficiency does not persist at any of them (all t within noise, both periods). Do not build trend-regime filters on it | Pre-declared test, pass bar t > 2.4 in both periods. Details in `docs/ROADMAP.md` |
| 2026-11-27 | Every feature and label function must pass the future-data test in `research/leakage.py` | Prevents look-ahead bias (PRD engine 2 and 8) |
| 2026-11-27 | The research loader cannot load the final-test period. Costs for Phase 3 must not use the research-period spread (18 points). Use a recent or conservative value | Spread was 18 to 20 points through 2025 and is 26 to 41 now, so the locked test period costs about double |
| 2026-11-27 | `pandas` and `numpy` declared as dependencies | Approved by the user for Phase 2, already installed |
| 2026-11-27 | Broker zone `Europe/Athens` confirmed on 148 weekly reopens from 2024 to 2026 (147 exact) | Reopen converts to Sunday 18:00 New York time in every normal week |
| 2026-11-27 | Phase 2 plan refined: costs first, bar features before tick features, leakage test per feature, `pandas` and `numpy` approved as dependencies | See `docs/ROADMAP.md` |
| 2026-11-27 | Storage is SQLite (`data/zxcv.db`, not committed). Added `tzdata` to dependencies | SQLite is in the standard library. Windows has no time zone database of its own, and `tzdata` was already installed |
| 2026-11-27 | Phase 0 built: config, logging, safe entry point, read-only MT5 inspection, 30 tests | PRD section 20 first task |
| 2026-11-27 | Project folder created with the PRD v0.1 and the nine `dev-*` skills. Skills are mandatory (see top of this file) | Same working rules as earlier projects, written to work for any project |
