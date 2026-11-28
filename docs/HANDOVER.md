# Handover: Project ZXCV (2026-11-28)

**PROJECT ABANDONED (user decision, 2026-11-28).** Research found no strategy that beats cost on XAUUSD at any hold from
seconds to four hours. Seventeen ideas or searches were tried and none passed (S001 to S004, S007 to S017, several with more
than one version). No code is live, no order code exists, and nothing trades. Do not restart work unless the user says so.
The repo stays as a record: data tools, cost model, the V001 volatility forecast (passed, gives size and not direction),
the regime labels, and every spec and result. The sections below describe the state at the point of stopping. Their
"What to do next" list is for the case the user reopens the project. Latest work not listed below: S012 to S017 (trend
versus reversal, volatility-scaled momentum, intraday momentum, OU mean reversion, a 64-try intraday search on 2025 and 2026,
intraday regime detectors). All rejected. Details are in the decisions log in `.claude/CLAUDE.md`. M1 bars from 2025 are
dataset 4 in the database. `statsmodels` was added as a dependency for the S017 check. 172 tests pass.

Second laptop (2026-11-28): set up with the HFM terminal and `C:\ZXCV-data\hfm.db` (M1 dataset 1, D1 dataset 2, H1 dataset 3). The old JustMarkets database was deleted. V001 reproduces here. Ticks are not collected on this laptop.

Read this first in a new Claude Code session, then `.claude/CLAUDE.md` (project rules, mandatory skills, decisions log with every result) and `docs/ROADMAP.md` (phase status). This file is the short version.

## One-paragraph state

Project ZXCV is a research system for systematic XAUUSD (gold) trading through MetaTrader 5, built in Python. The user wants scalping or short holds. The evidence says no strategy tried so far beats cost: nine ideas (S001 to S004 and S007 to S011, several with more than one version) were rejected at step 0 on the research period. S005 and S006 were dropped at the user's request. Phases 0 to 2 are built. Phase 3 is open with no backtester, because no strategy earned one. No order code exists anywhere, and a test fails if any is added. Nothing trades. Everything is pushed to `origin/main`. 146 tests pass (`python -m pytest -q`).

## Where things stand

| Phase | Status |
|-------|--------|
| 0 Foundation | Built |
| 1 Data engine | Built. MT5 read-only, SQLite storage, validation, time zone rules |
| 2 Research foundation | Built. Costs, features, future-data test, sessions, regimes, versioning. Not done: tick features, charts |
| 3 Backtest and first strategy | Open. Nine strategies rejected at step 0. No backtester |
| 4 to 7 | Not started |

## What the research found (numbers are in the decisions log in `.claude/CLAUDE.md`)

- **Cost:** HFM spread is a flat 34 points ($0.34). With slippage a round trip is about $0.47. Commission and swap 0 (the user's statement). Stops and targets filled at their level in 286 of 286 real fills.
- **Gold is close to a random walk at 1 to 30 minutes** (variance ratio 0.90 to 0.96, slight reversal). A coin flip with any stop and target loses about one cost per trade (-$0.39). A direction call must be right about 55% of the time at a typical move to pay cost.
- **V001 works:** the size of the next 5, 10, 30 minutes of movement is forecastable (R-squared 0.37 to 0.52 on research and validation). It gives size, not direction. It helps sizing stops a little ($0.76 per trade better than a constant distance in S011 B) but pays for nothing by itself.
- **Rejected at step 0:** S001 reversal after a big 1-minute move, S002 compression breakout, S003 momentum after a 5-minute move, S004 volatility order structures, S007 random-walk strategies, S009 volatility coin flip, S010 follow the first 5-minute candle of the hour (fixed holds, then 1:2 stop and target), S011 A ride a 15-minute move with a trailing stop and S011 B straddle sized by V001.
- **S008 (daily momentum, 20, 60, 120 days) was the closest:** all positive, monthly t at most 1.46 against a bar of 2.1, 60-day Sharpe 0.60 against 0.54 always-long, placebo p 0.009. Validation was not run, per its spec.
- **S011 B** is break-even before cost (+$0.08 per trade, t +0.26) and -$0.49 after. A cheaper account would not turn it into an edge.
- **Regimes:** `vol_state` works as a filter. `trend_state` and trend persistence at M5, M15, H1 failed.
- **Time of day:** the London and New York overlap has the lowest cost against movement.

## Files

- Specs: `docs/strategies/` holds V001, S009, S010, S011. S001 to S008 (specs, code, tests, records) were deleted at the user's request on 2026-11-27, and are in git up to commit `7b4d0ba`. The decisions log keeps what each found.
- Research code: `src/zxcv/research/` (`volforecast.py`, `coinflip.py`, `volstructures.py`, `rwstrategies.py`, `hourcandle.py`, `trendrun.py`, `spread_gate.py`, `entry_plan.py`, plus the Phase 2 modules). Scripts in `scripts/`. Records in `results/`.
- Slow-horizon data: D1 (dataset 5) and H1 (dataset 6) bars from 2017-10-11 are in the database for the daily studies. The stored spread is 0 before 2020, so cost is an assumption there.

## Decisions that were made (do not re-litigate without the user)

- Config is TOML plus `.env`. No YAML. Only `research` and `simulation` modes are accepted. Demo and live are refused.
- Time: the broker clock is stored raw. Reports convert via `Europe/Athens` and show Malaysia time (UTC+8). Conversion lives only in `src/zxcv/core/clock.py`. The market reopens Sunday 18:00 New York time (Monday 07:00 Malaysia in US winter, 06:00 in US summer).
- **Periods:** research 2026-01-01 to 2026-06-30, validation 2026-07-01 to 2026-12-31, final test after 2026-12-31 (locked, no data yet). The user removed the old 2026 lock on 2026-11-27, so no unseen data is left. Any pass needs validation plus a forward test on new data.
- Regime thresholds are trailing quantiles from earlier bars, never fixed numbers.
- Every feature and label function must pass the future-data test (`research/leakage.py`).
- Every strategy gets a spec with a pass bar written **before** the run, cell counts and versions tried are recorded, and a rejected result is final for that spec. **Stop rule: no new idea without the user's say.**
- Any result that feeds a decision is saved in `results/` with the commit and a data fingerprint. Validation is only run after a pass.

## How the user wants me to work

- The skills in `.claude/skills/` (in the repo) are mandatory: `dev-terse`, `dev-lean`, `dev-code`, `dev-docs`, `dev-commit`, `dev-report`, plus `dev-review`, `dev-ship-check`, `dev-new-dependency` when they apply.
- Terse, plain English, answer first. Report honestly, including failures and what was not checked. The user sometimes reads a weak result as good (for example S010 big candles, S011 B). Say plainly what the t, the halves and the pre-cost number show.
- Commits: plain human messages, **no AI attribution lines** (project rule, even if a tool reminder asks for one), stage named files only (never `git add -A`), push only when the user says so. Update `docs/ROADMAP.md` and the decisions log in the same commit as the work.
- Claude's own memory does not travel between laptops. This file and `.claude/CLAUDE.md` are the record.
- The user supplies ideas from TradingView charts (OANDA spot, shown in Malaysia time). Charts of Nov 25 to 27 are inside the validation period, so do not tune on those days.

## Set up on the new laptop

1. Install Python 3.12, git and MetaTrader 5. Use HFM's own MT5 build (not the generic one), log in to the HFM real cent account (symbol `XAUUSDc`) and keep the terminal running.
2. `git clone https://github.com/Zahrinnnnn/Project-ZXCV-.git`, then `python -m pip install -e ".[dev]"`.
3. Copy `.env.example` to `.env`. Set `ZXCV_DB_PATH` to a folder outside OneDrive (for example `C:\ZXCV-data\hfm.db`), plus `ZXCV_MT5_PATH` and `ZXCV_MT5_SYMBOL=XAUUSDc`. Leave login and server empty unless you want the account check on. Never commit `.env`.
4. `python -m pytest -q` should pass (146 tests, no terminal needed).
5. `python scripts/inspect_mt5.py` should exit 0 (read-only).
6. Rebuild the data. The database is NOT in git. Set "Max bars in chart" to Unlimited in the HFM terminal, restart it and scroll back on an XAUUSDc M1 chart, then run `python scripts/collect_history.py --timeframe M1 --since config --tick-hours 0` (about 322,000 bars, 2026 only, since `data_start` is 2026-01-01). The D1 and H1 bars from 2017 for the slow studies need their own collection runs (`--timeframe D1` and `--timeframe H1` with `--since 2017-10-11`). Ticks are optional and age out of the broker's history. Dataset ids differ on a new database. Scripts pick the latest M1 bars. Recollected bars may differ slightly, so `verify()` on old `results/` records can report a changed fingerprint. The studies in this file ran on dataset 3.
7. `python scripts/validate_data.py` checks bars (too slow on the full tick set, skip ticks).

## Gotchas

- Tool notes: PowerShell redirects write UTF-16. `git` prints LF/CRLF warnings and sometimes exit code 255 harmlessly, so check pushes with `git ls-remote origin main`. Scripts use a `sys.path.insert` hack (marked `# shortcut`). Long bash heredocs with quotes can fail in this shell, write files with an editor tool instead.
- `.gitignore` uses `/data/`, anchored. An unanchored `data/` once hid `src/zxcv/data/`. Do not change it back.
- `.vscode/` and `src/zxcv.egg-info/` are untracked on purpose. That is why saved records say `uncommitted_changes: true`.
- Spread of 0 appears on some bars at closures. Cost code leaves those bars out.
- MT5 bar and tick times are server wall time labelled UTC. Never treat them as real UTC. Use `core/clock.py`.
- The repeated hour when European summer time ends maps to its first pass (a known shortcut).
- The S010 and S011 placebo runs are slow (minutes). `scripts/hourcandle_rr_study.py` takes about 7 minutes.

## Open items

- Commission and swap: 0 in all 2,320 deals of the account history (checked 2026-11-28, `scripts/fill_check.py`), and the user confirmed 0. HFM's written terms are still not checked. Swap on holds longer than the history covers is untested.
- Slippage measured on 1,148 entries and 798 exits (2026-11-28): mean 2.6 in and 3.6 out, p90 9 and 15. The model (5 in, 8 out) holds for market orders. Stop and target fills cannot be measured from history, so slippage on stops is unknown.
- Whether HFM allows or reprices scalping. The user must read the terms.
- Real balance is about 0.64 USC. `trade_tick_value` read 0.0 once. Check before Phase 4 sizing. The terminal reported `trade_allowed: false`.
- Ticks (dataset 4): 3,769,939 ticks, 2026-11-16 to 2026-11-27, inside the validation period, too few for research. Collect more if wanted: `python scripts/collect_history.py --bars 0 --tick-hours 336`.
- Why the market reopened an hour late on 2025-10-26 and had a 2.1 hour daily break in late Oct 2025 and 2026 (not checked).
- `dev-review` and `dev-ship-check` have not been run, because no order, sizing or secrets code exists yet.
- Charts and a notebook need a yes to a plotting package (`dev-new-dependency`). matplotlib 3.10.8 is installed but not declared in `pyproject.toml`.

## What to do next (ask the user, do not assume)

All scalping and short-hold ideas are rejected, so the stop rule applies. Options, roughly by value:

1. **Check the broker side.** A lower-spread or raw/ECN account could change the economics more than any strategy. The bar spread is a stepped broker value, flat at 34 points all of 2026. The 8 points once seen for August 2026 is not in this laptop's data. Note even at zero cost the intraday ideas here are about break-even, so this helps only a strategy that already has a small edge.
2. **S008 daily momentum, 60-day, one validation look** as an explicit exception to "validation only after a pass". It was the closest idea. Needs the user's decision. Check swap for multi-day holds first.
3. **Restore more history or run a forward test** on new data after 2026-12-31 (Phase 5 demo work).
4. **Hours-scale studies** (time-of-day drift, session opens) were never built. They need a new spec with a bar first.
5. **Not trading.** A valid result. The data, cost tools and spread gate stay useful.

Nothing should be built for live trading before a strategy passes validation and the user decides to open a test.
