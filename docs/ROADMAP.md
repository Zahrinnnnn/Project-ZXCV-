# Project ZXCV Roadmap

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

**Result 2026-11-27:** Met on a demo account (JustMarkets-Demo6, USC
cent account, symbol `XAUUSD.c`). Account identity was not checked
because `.env` has no login or server yet.

**Open items from the run:** `trade_tick_value` read 0.0, check before
Phase 4 sizing. Terminal reports `trade_allowed: false`, matters at
Phase 5. Broker choice is still open (PRD section 19).

### Phase 1: Data Engine

**Status:** Built 2026-11-27, not yet committed. Awaiting your review.

Deliverables:

- [x] Historical bar downloader (`scripts/collect_history.py`). Skips the
  still-forming bar.
- [x] Available tick-data collector (same script).
- [x] Live quote monitor (`scripts/monitor_quotes.py`), counts stale stretches.
- [x] Data validation (`validation.py`): order, duplicates, crossed quotes,
  gaps.
- [x] Persistent storage (SQLite, `data/zxcv.db`, ignored by git).
- [x] Data inspection utility (`scripts/validate_data.py`). Not done: export
  to CSV.
- [x] Time zone policy: raw broker time kept, converted to UTC through
  `Europe/Athens` (broker summer time), shown in Malaysia time.

**Exit criteria:** Data can be collected, stored, reloaded, validated,
and audited with timestamps and source metadata.

**Result 2026-11-27:** Met on the demo account (52 tests pass). Real run:
1000 M1 bars, 10,989 ticks (1 hour), 43 live quotes in 20 seconds, all
validated with no problems and the timezone check passed. Tick spread over
that one hour: 38 to 89 points, mean 52.4 (about $0.52). The bars have one
gap of 212 missing bars (3.5 hours), cause not checked.

**Open items:** Check the 3.5 hour bar gap. Timezone is verified for today
only. The 2026 weekly open pattern fits `Europe/Athens` (broker clock moves
with European summer time, the market moves with US summer time), but ticks
across a clock change are not yet tested. The repeated hour when summer time
ends is mapped to its first pass.

**Market open in Malaysia time (measured from 2026 H1 bars):** the week
reopens Monday 07:00 while the US is on winter time, and Monday 06:00 while
the US is on summer time. For about three weeks each in March and
October the Europe and US clock changes do not line up, and the open moves
by one hour in broker time.

### Phase 2: Research foundation

Deliverables: - Feature calculation library. - Market microstructure
feature set. - Regime classification baseline. - Data visualization. -
Research notebook/examples. - Reproducible dataset and experiment
versioning.

**Exit criteria:** Features and regime labels can be generated without
look-ahead leakage and reproduced from stored data.

### Phase 3: Backtesting and first strategy

Deliverables: - Event-driven or otherwise execution-aware backtesting
framework. - Bid/ask-aware fills where data permits. - Spread,
commission, swap, and slippage modelling. - One clearly specified
baseline strategy. - Out-of-sample and walk-forward reports.

**Exit criteria:** The strategy has a documented result, including
costs, sample size, drawdown, uncertainty, and limitations. Passing is
not guaranteed.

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
