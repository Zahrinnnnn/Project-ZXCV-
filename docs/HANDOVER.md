# Handover: Project ZXCV (2026-11-27)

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

126 tests pass (`python -m pytest -q`).

## Results so far (all in `docs/ROADMAP.md` with numbers)

- **Periods (UTC, `config/app.toml`):** research 2024-11-15 to 2025-06-30, validation 2025-07-01 to 2025-12-31, final test 2026 onward,
  LOCKED. **All research now uses the live account's data (`C:\ZXCV-data\live.db`).** The research loader refuses to load the test period. Caveat: 2026 Q1 and 2026 spreads were seen in
  aggregate before the split changed, so the lock is not fully clean (no strategy was tuned on it).
- **Cost:** broker spread was a flat 18 to 20 points ($0.18 to $0.20) through 2025, then 24 to 28 points in 2026
  and about 41 points ($0.41) in Nov 2026. Do not use $0.19 alone as the cost for any 2026 claim.
  Commission and slippage are unknown.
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

1. Install Python 3.12, git and MetaTrader 5. Log in to the same demo account (JustMarkets-Demo6, a USC cent
   account, symbol `XAUUSD.c`) and keep the terminal running.
2. `git clone https://github.com/Zahrinnnnn/Project-ZXCV-.git`, then `python -m pip install -e ".[dev]"`.
3. Copy `.env.example` to `.env`. Set `ZXCV_DB_PATH` to a folder outside OneDrive (for example `C:\ZXCV-data\zxcv.db`).
   Leave login and server empty unless you want the account check on. Never commit `.env`.
4. `python -m pytest -q` should pass (126 tests, no terminal needed).
5. `python scripts/inspect_mt5.py` should exit 0 (read-only).
6. (Old, demo data.) Rebuild the data. The database is NOT in git (2.4 GB). **Now:** log in to the live account, set `ZXCV_DB_PATH=C:\ZXCV-data\live.db` and run `python scripts/collect_history.py --timeframe M1 --since config --tick-hours 0`. The live broker has history from 2024-11-15 only. Older steps below describe the demo database. Either copy `C:\ZXCV-data\zxcv.db` from the old laptop
   (best, it keeps the ticks), or recollect:
   - `python scripts/collect_history.py --timeframe M1 --since config --tick-hours 0` (about a minute, about 1.38 million bars)
   - `python scripts/collect_history.py --bars 0 --tick-hours 3700` (ticks, takes over 10 minutes, about 2 GB)
   The broker only keeps about 4.7 months of ticks (from 2026-07-08 as of today) and that window slides, so ticks
   you do not copy over may age out. Dataset ids will differ on a new database. Scripts pick the latest M1 bars.
   Recollected bars may differ slightly from the old ones, so `verify()` on old `results/` records can report a changed fingerprint.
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
- On the demo account the spread is a broker-set constant (26 points, flat 8 points from 2026-07-22 to 08-27, then 26 again, 41 to 43 in Nov). A live account may price differently. See ROADMAP, Phase 2.
- Live account data lives in `C:\ZXCV-data\live.db`, not the main database. User states commission and swap are 0 there. Live spread was 4 to 5 points in 2025 and is 26 now. See ROADMAP, Phase 2.
- Research now runs on HFM only (2023 to 2024 research, 2025 validation, 2026 locked); rerun the reports before trusting old verdicts. HFM (own MT5 build) is connected read-only: set `ZXCV_MT5_PATH`, `ZXCV_MT5_SYMBOL=XAUUSDc`, `ZXCV_DB_PATH` to `hfm.db`. Its spread is a flat 34 points. Set "Max bars in chart" to Unlimited in its terminal to get more than 99,999 bars.
- Slippage for a live account is unknown. The demo cent account's spreads may differ from live.
- Broker choice (HFM or JustMarkets) and whether the broker allows or reprices scalping. The user must read the terms.
- Ticks (dataset 4, from 2026-07-08) are stored but unused, since all of them sit in the locked 2026 period.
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
