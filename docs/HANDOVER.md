# Handover: Project ZXCV (2026-11-27)

> 2026-11-27: S001 to S008 (specs, code, tests, records) were deleted at the user's request. All were rejected. They are in git history up to commit `7b4d0ba`, and the decisions log in `.claude/CLAUDE.md` keeps what each found. Only V001 remains. References to them below are history.

Read this first in a new Claude Code session, then `.claude/CLAUDE.md` (project rules, mandatory skills,
decisions log) and `docs/ROADMAP.md` (phase status and every result). This file is the short version.

## One-paragraph state

Project ZXCV is a research system for systematic XAUUSD (gold) trading through MetaTrader 5, built in Python.
The goal the user confirmed is **scalping** (holds of seconds to a few minutes), but the evidence so far says
the cost per trade ($0.19 now $0.41) is too high at that horizon. Phases 0 to 2 are built and pushed. Phase 3
(backtesting and the first strategy) started: strategy S001 was written up and **rejected** at its first test (again as v0.3 with the spread gate, and idea B, S002, was rejected too),
so no backtester exists. No order code exists anywhere, and a test fails if any is added. Nothing trades.

## Where things stand

| Phase | Status |
|-------|--------|
| 0 Foundation | Built, pushed |
| 1 Data engine | Built, pushed. MT5 read-only, SQLite storage, validation, time zone rules |
| 2 Research foundation | Built, pushed. Costs, features, future-data test, sessions, regimes, versioning. Not done: tick features (impossible yet), charts |
| 3 Backtest and first strategy | Started. S001 rejected at step 0. Backtester not built (not justified yet) |
| 4 to 7 | Not started |

133 tests pass (`python -m pytest -q`).

## Results so far (all in `docs/ROADMAP.md` with numbers)

- **Periods (UTC, `config/app.toml`):** research 2026-01-01 to 2026-06-30, validation 2026-07-01 to 2026-12-31, final test after 2026-12-31 (locked, no data yet). **All research uses HFM XAUUSDc, 2026 only (`C:\ZXCV-data\hfm.db`).** The user removed the old 2026 lock on 2026-11-27, so no unseen data is left. Honest limit: choices made on research and checked on validation, with nothing untouched behind them. The only clean test now is new data after 2026-12-31 or a forward test.
- **Cost:** HFM spread is a flat 22 to 34 points (median 22 in 2023, 30 in 2024, 34 since late 2025). Old verdicts below came from an earlier broker's cheaper data and need a rerun on HFM.
- **Volatility regime (`vol_state`):** works out of sample. Forward volatility orders low < normal < high < abnormal
  in both periods. Usable as a filter.
- **Trend regime (`trend_state`):** fails out of sample and is rejected. Trend persistence also fails at M5, M15
  and H1 (all |t| under 2 in both periods, `scripts/horizon_report.py`).
- **S001 (reversal after a big 1-minute move):** rejected at step 0 (`scripts/shape_study.py`). Reversal after
  sharp drops is real but only $0.039 over 3 minutes (t 3.97) against a $0.19 spread. No reversal after rises.
- **London and New York overlap** has the lowest cost against movement (about 17% of ATR against 35% to 51% elsewhere).

## Decisions that were made (do not re-litigate without the user)

- Config is TOML plus `.env`. No YAML. Only `research` and `simulation` modes are accepted. Demo and live are refused.
- Time: the broker clock is stored raw. Reports convert via `Europe/Athens` (broker summer time) and show Malaysia
  time (UTC+8). The market follows US daylight saving: it reopens Sunday 18:00 New York time, which is Monday 07:00
  Malaysia time in US winter and 06:00 in US summer. Conversion lives only in `src/zxcv/core/clock.py`.
- Regime thresholds are trailing quantiles from earlier bars, never fixed numbers.
- Every feature and label function must pass the future-data test (`research/leakage.py`).
- Search cap: S001, then idea B (compression breakout), then stop and rethink. Both are rejected, so the cap is reached. No new idea without the user's say.
- Any result that feeds a decision is saved in `results/` with the commit and a data fingerprint.

## How the user wants me to work

- The skills in `.claude/skills/` (in the repo) are mandatory: `dev-terse`, `dev-lean`, `dev-code`, `dev-docs`,
  `dev-commit`, `dev-report`, plus `dev-review`, `dev-ship-check`, `dev-new-dependency` when they apply.
- Terse, plain English, answer first. Report honestly, including failures and what was not checked.
- Commits: plain human messages, **no AI attribution lines**, stage named files only (never `git add -A`),
  push only when the user says so. Always update `docs/ROADMAP.md` in the same commit as the work.
- The user wanted results judged on pre-declared bars, with the number of tries limited. Keep that discipline.
- Claude's own memory does not travel between laptops. This file and `.claude/CLAUDE.md` are the record.

## Set up on the new laptop

1. Install Python 3.12, git and MetaTrader 5. Use HFM's own MT5 build (not the generic one), log in to the HFM real
   cent account (symbol `XAUUSDc`) and keep the terminal running.
2. `git clone https://github.com/Zahrinnnnn/Project-ZXCV-.git`, then `python -m pip install -e ".[dev]"`.
3. Copy `.env.example` to `.env`. Set `ZXCV_DB_PATH` to a folder outside OneDrive (for example `C:\ZXCV-data\hfm.db`), plus `ZXCV_MT5_PATH` and `ZXCV_MT5_SYMBOL=XAUUSDc`.
   Leave login and server empty unless you want the account check on. Never commit `.env`.
4. `python -m pytest -q` should pass (133 tests, no terminal needed).
5. `python scripts/inspect_mt5.py` should exit 0 (read-only).
6. Rebuild the data. The database is NOT in git. Set "Max bars in chart" to Unlimited in the HFM terminal, restart it and scroll back on an XAUUSDc M1 chart, then run
   `python scripts/collect_history.py --timeframe M1 --since config --tick-hours 0` (about 322,000 bars, 2026 only, since `data_start` is 2026-01-01).
   Ticks (`--bars 0 --tick-hours 3700`) are optional and age out of the broker's history. Dataset ids differ on a new database. Scripts pick the latest M1 bars.
   Recollected bars may differ slightly, so `verify()` on old `results/` records can report a changed fingerprint.
7. `python scripts/validate_data.py` checks bars (it is too slow on the full tick set, skip ticks).

## Gotchas

- Tool notes: PowerShell redirects write UTF-16. `git` prints LF/CRLF warnings and sometimes exit code 255 harmlessly,
  so check pushes with `git ls-remote origin main`. Scripts use a `sys.path.insert` hack (marked `# shortcut`).
- `.gitignore` uses `/data/`, anchored. An unanchored `data/` once hid `src/zxcv/data/`. Do not change it back.
- `.vscode/` is untracked on purpose. That is why saved records say `uncommitted_changes: true`.
- Spread of 0 appears on some bars at closures. Cost code leaves those bars out.
- MT5 bar and tick times are server wall time labelled UTC. Never treat them as real UTC. Use `core/clock.py`.
- The repeated hour when European summer time ends maps to its first pass (a known shortcut).

## Open items

- Why the market reopened an hour late on 2025-10-26 and had a 2.1 hour daily break in late Oct 2025 and 2026 (not checked).
- Commission and swap are stated as 0 by the user (not checked against HFM's terms).
- Research now runs on HFM 2026 only (Jan to Jun research, Jul to Dec validation); rerun the reports before trusting old verdicts. HFM (own MT5 build) is connected read-only: set `ZXCV_MT5_PATH`, `ZXCV_MT5_SYMBOL=XAUUSDc`, `ZXCV_DB_PATH` to `hfm.db`. Its spread is a flat 34 points. Set "Max bars in chart" to Unlimited in its terminal to get more than 99,999 bars.
- Slippage for a live account is unknown.
- Whether HFM the broker allows or reprices scalping. The user must read the terms.
- Ticks (dataset 4, `hfm.db`): 3,769,939 ticks, 2026-11-16 to 2026-11-27 (about 8 trading days). HFM serves no older ticks. They sit in the validation period, so they are too few and too late for research. Tick spread is 34 to 36 (61% at 36). Collect more daily if wanted: `python scripts/collect_history.py --bars 0 --tick-hours 336`.
- `trade_tick_value` read 0.0 once. Check before Phase 4 sizing. The terminal reported `trade_allowed: false`.
- `dev-review` and `dev-ship-check` have not been run, because no order, sizing or secrets code exists yet.
- Charts and a notebook (needs a yes to a plotting package, see `dev-new-dependency`). CSV export.

## What to do next (ask the user, do not assume)

S001 (with and without the spread gate) and S002 (compression breakout) are all rejected at step 0, so the stop rule
says stop and rethink. Options:

1. **Slower holds** (tens of minutes to hours), where a $0.19 to $0.41 cost matters much less. This departs from
   the scalping goal, so it needs the user's decision. A new spec first.
2. **Check the broker side**: lower-spread or ECN account, commission, scalping rules. August 2026 showed a median
   spread of 8 points on this account, cause unknown. This could change the economics more than any strategy.
3. **Not trading**: a valid result. The data, cost tools and spread gate remain useful.
4. Possible use of the validated volatility regime as a risk filter in Phase 4, and a placebo (random entry) benchmark when a backtester is built.

Nothing should be built for live trading before a strategy passes validation and the user decides to open the 2026 test.
