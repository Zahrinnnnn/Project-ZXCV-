# Project ZXCV

## Product Requirements Document (PRD) and Technical Blueprint

**Document status:** Living specification. Implementation in progress: Phase 0 and Phase 1 built (see section 5.1 and `ROADMAP.md`)\
**Version:** 0.4 (2026-11-27, see document history at the end)\
**Project type:** Retail quantitative trading system\
**Primary instrument:** XAUUSD (Gold)\
**Core stack:** Python + MetaTrader 5 (MT5)\
**Initial broker:** One broker at a time, selected during configuration\
**Working principle:** Research first, validate second, automate
execution last.

------------------------------------------------------------------------

## 1. Executive Summary

Project ZXCV is a modular, broker-aware quantitative trading system for
researching, evaluating, and executing systematic XAUUSD strategies
through a retail MetaTrader 5 account.

The system is intended to combine market-data collection, market
microstructure analysis, market-regime classification, strategy signals,
risk controls, trade execution, trade management, and quantitative
research.

Project ZXCV is **not intended to compete with institutional
high-frequency trading (HFT) firms on infrastructure or microsecond
execution speed**. It borrows useful principles from systematic and
HFT-style trading---continuous data processing, disciplined execution,
transaction-cost awareness, and statistical evaluation---while targeting
realistic retail-broker capabilities.

The primary objective is to discover whether any repeatable trading edge
exists after realistic spreads, commissions, swaps where applicable,
slippage, and other execution costs. Profitability must never be
assumed.

### Core principles

1.  **Evidence over assumptions:** Every strategy is a hypothesis until
    it passes testing.
2.  **Research before automation:** Build reliable data and validation
    tools before enabling live orders.
3.  **Risk has veto power:** No signal can bypass risk controls.
4.  **One active broker:** Connect to one broker/account at a time. Do
    not split the system across HFM and JustMarkets.
5.  **Broker portability:** Keep broker-specific logic isolated behind
    an adapter so the active broker can be changed without rewriting the
    research and strategy layers.
6.  **No false HFT claims:** The project is a retail quantitative
    trading system, not institutional HFT.
7.  **Auditability:** Every signal, decision, order, fill, rejection,
    and risk event should be logged.

------------------------------------------------------------------------

## 2. Problem Statement

Manual retail trading can be inconsistent, difficult to evaluate
objectively, and vulnerable to emotional decision-making. Basic
indicator-based bots often apply fixed rules without adequately
considering market conditions, transaction costs, execution quality, or
statistical robustness.

Project ZXCV aims to address these weaknesses by providing a structured
research and execution environment that:

-   Collects and stores reliable XAUUSD market data.
-   Measures observable short-term price and quote behaviour.
-   Classifies market conditions.
-   Tests strategy hypotheses against historical data.
-   Evaluates expectancy after trading costs.
-   Enforces consistent risk limits.
-   Executes approved trades through MT5.
-   Monitors live and historical performance.

The system must be useful even when no strategy is approved for live
trading. A valid outcome of research is that a strategy is rejected.

------------------------------------------------------------------------

## 3. Goals and Non-Goals

### 3.1 Goals

-   Build a modular Python application connected to MT5.
-   Support one active broker connection at a time.
-   Initially support XAUUSD only.
-   Collect historical bars and available tick/bid/ask data.
-   Store normalized market data and trading events.
-   Develop reproducible backtesting and walk-forward testing.
-   Research market regimes, microstructure features, and strategy
    hypotheses.
-   Implement centralized risk approval and trade limits.
-   Support simulation, demo, and explicitly enabled live execution
    modes.
-   Measure spread, slippage, latency, rejections, and other execution
    outcomes.
-   Provide clear logs, reports, and operational status.
-   Make it possible to replace the active broker adapter with minimal
    impact on the rest of the system.

### 3.2 Non-goals for the initial release

-   Competing with institutional HFT firms.
-   Direct exchange co-location or proprietary exchange connectivity.
-   Accessing or claiming to observe a complete global gold order book.
-   Assuming MT5 tick volume is centralized traded volume.
-   Running multiple brokers simultaneously.
-   Supporting multiple instruments before the XAUUSD workflow is
    reliable.
-   Deploying machine learning merely for novelty.
-   Automatically optimizing parameters against the same data used to
    report performance.
-   Guaranteeing profits, win rates, or returns.
-   Circumventing broker rules, execution controls, or platform
    restrictions.

------------------------------------------------------------------------

## 4. Users and Operating Context

### Primary user

A retail XAUUSD trader who wants to research and operate systematic
strategies using a retail broker and MT5.

### Operating assumptions

-   Python is the main application and research language.
-   MT5 is the initial broker connectivity and execution interface.
-   The MT5 terminal must be installed, logged in, and available on the
    machine running the connector.
-   The system initially uses one selected broker and one configured
    trading account at a time.
-   The user may later switch between HFM and JustMarkets, subject to
    account eligibility, broker rules, symbol specifications, and
    execution testing.
-   Broker conditions differ. Symbol names, digits, contract sizes,
    volume steps, stops/freeze levels, commission, swaps, margin,
    trading sessions, and execution behaviour must be queried or
    explicitly configured and validated.

------------------------------------------------------------------------

## 5. Product Architecture: Eight Core Engines

The system should be organized into eight logical engines. They may run
as modules or services; they do not need to be eight separate
applications or processes.

### 5.1 Build status (2026-11-27)

| # | Engine | Status | What exists, what is missing |
|---|--------|--------|------------------------------|
| 1 | Data | **Built** (Phases 0 and 1), tested on a demo account | Read-only MT5 connection, account and symbol checks, symbol suffix lookup (`XAUUSD.c`), closed bars, ticks, live quote monitor, validation (order, duplicates, crossed quotes, gaps, stale stretches), SQLite storage with broker, server, symbol and time zone on every dataset. Missing: CSV export |
| 2 | Market Microstructure | **Partly started** (Phase 2) | Bar features built with a future-data test (`research/features.py`, `leakage.py`): returns, volatility, ATR, efficiency, tick activity, spread cost. Not started: tick-level features. The broker has ticks only from 2026-07-08, all inside the locked 2026 period, so tick research is not possible yet. Those ticks are stored (dataset 4) and not analysed |
| 3 | Market Regime | **Partly built** (Phase 2) | Volatility regime (`vol_state`) validated out of sample. Trend regime (`trend_state`) failed out of sample and is rejected as defined. Sessions built in local city time |
| 4 | Signal | **Started** (Phase 3) | One strategy specified (`docs/strategies/S001_short_term_reversal.md`) and rejected at its first test. No signal code exists. Next idea only if the user says so |
| 5 | Risk | Not started | Only the mode guard exists: live and demo modes are refused at startup. Risk engine is Phase 4 |
| 6 | Execution | Not started | No order code exists. A test fails if any order call appears in the source. Phase 5 |
| 7 | Trade Management | Not started | Phase 5 |
| 8 | Research & Intelligence | **Started** (Phase 2) | Research, validation and locked final-test periods defined and enforced in the research loader. Cost profile, trend-persistence test and a shape study built. Experiment records with data fingerprints (`research/experiments.py`, `results/`). Missing: backtesting, walk-forward, metrics, parameter sensitivity |

Supporting code that is built: configuration loading and validation, JSON logging with secrets and the account number masked, the time rules (`core/clock.py`), the safe entry point, and the read-only inspection scripts.

### Engine 1: Data Engine

**Purpose:** Collect, validate, normalize, and persist market and
account data.

Responsibilities: - Connect to the active MT5 terminal. - Verify
terminal status, account identity, server, and trading permissions. -
Subscribe to or poll available XAUUSD quotes and ticks. - Retrieve
historical bars and available tick history. - Capture bid, ask,
timestamp, spread, and available tick attributes. - Normalize timestamps
and symbol metadata. - Detect missing, duplicated, stale, or malformed
observations. - Store raw and normalized data. - Record data-source and
collection metadata.

Requirements: - Never silently invent missing prices or timestamps. -
Preserve raw observations where practical. - Make data gaps visible in
logs and research reports. - Distinguish broker-provided quote/tick data
from exchange-traded volume or order-book data. - Record the broker,
server, symbol, and collection period associated with every dataset.

### Engine 2: Market Microstructure Engine

**Purpose:** Derive measurable features from available quote and tick
data.

Candidate features: - Tick arrival frequency. - Short-horizon price
changes and returns. - Bid and ask changes. - Spread level and spread
change. - Short-term realized volatility. - Tick direction imbalance,
using a clearly documented classification method. - Price velocity and
acceleration. - Quote update frequency. - Short-term range and price
response around recent highs/lows.

Constraints: - Features must be computed only from information available
at the decision timestamp. - Do not describe tick volume as total market
volume. - Do not claim to know true aggressor-side order flow unless the
data source genuinely supports it. - Features must be tested for
stability across sessions and broker conditions. - Avoid look-ahead bias
and timestamp leakage.

### Engine 3: Market Regime Engine

**Purpose:** Classify the current market environment and help determine
which strategy families may be suitable.

Initial regime candidates: - Trending. - Ranging. - High-volatility. -
Low-volatility. - Volatility expansion. - Volatility contraction. -
Unstable or abnormal conditions. - Unknown / insufficient data.

Requirements: - Regime classification must be explainable and logged. -
Use measurable features and documented thresholds or models. - Include
an uncertainty/unknown state. - Permit a no-trade classification. -
Avoid assuming that a regime label guarantees a particular future
movement. - Evaluate regime classification out of sample.

### Engine 4: Signal Engine

**Purpose:** Generate candidate trade signals from tested strategy
modules.

Initial strategy families to research: - Momentum continuation. -
Breakout after compression or consolidation. - Mean reversion in
appropriately identified ranging conditions. - Volatility expansion. -
Session-specific setups. - Price-structure and short-term high/low
interactions.

Signal output should include: - Strategy identifier and version. -
Timestamp. - Symbol and timeframe or observation horizon. - Direction:
buy, sell, or no signal. - Entry reference or order intent. - Stop-loss
and exit logic proposal, where applicable. - Relevant regime and feature
values. - Signal strength or score, if calibrated. - Reason codes
explaining why the signal was generated. - Expected holding horizon, if
defined.

Requirements: - A signal is not an order. - Signals must not bypass the
Risk Engine. - Strategy logic must be deterministic and reproducible for
a given input dataset and configuration. - No strategy should be
labelled profitable until it passes the validation process.

### Engine 5: Risk Engine

**Purpose:** Independently approve, reject, or constrain every trade.

This engine has final authority over whether an order may be sent.

Required controls: - Maximum risk per trade. - Maximum daily loss. -
Maximum total open risk. - Maximum number of open positions. - Maximum
lot size and volume validation. - Maximum spread at entry. - Maximum
permitted slippage, where measurable. - Minimum margin/free-margin
checks. - Stop-loss requirement for strategies that require one. -
Exposure and duplicate-signal checks. - Trading-session restrictions, if
configured. - Cooldown after configured loss or operational events. -
Emergency stop / kill switch. - Daily shutdown and manual re-enable
procedure.

Requirements: - Risk calculations must use the active broker's symbol
contract specifications and account currency. - Position sizing must
account for tick size, tick value, contract size, volume minimum,
maximum, and step. - If required metadata is unavailable or
inconsistent, reject the trade. - Risk limits must be configurable but
have safe defaults. - Risk decisions and rejection reasons must be
logged. - No strategy module may modify risk limits at runtime without
explicit authorization. - The system must fail closed: uncertain risk
state means no new order.

### Engine 6: Execution Engine

**Purpose:** Convert risk-approved order intents into broker orders
through MT5.

Responsibilities: - Validate terminal connection and trading
permissions. - Validate symbol availability and trading status. -
Validate volume, price, stops, filling mode, and broker constraints. -
Check spread and current quote freshness. - Submit, modify, and cancel
orders where supported. - Handle requotes, rejections, partial fills,
timeouts, and disconnects. - Confirm actual order/deal state rather than
assuming submission equals execution. - Record requested and filled
prices, timestamps, costs, and return codes.

Requirements: - All broker-specific behaviour must be isolated behind a
broker adapter. - Never retry an order blindly after a timeout; first
reconcile account/order state to avoid duplicate positions. - Use unique
internal order-intent identifiers and maintain mappings to broker
tickets. - Distinguish order submission, acceptance, execution, and
position state. - Enforce a maximum order-attempt policy. - Provide a
dry-run mode that never submits broker orders. - Live execution must be
disabled by default.

### Engine 7: Trade Management Engine

**Purpose:** Manage positions after execution.

Responsibilities: - Track open positions and pending orders. - Apply
strategy-defined stop and exit logic. - Manage take-profit, trailing
stop, partial close, and time-based exit rules where tested. - Detect
manual changes or broker-side changes. - Reconcile internal state
against MT5 account state. - Handle terminal disconnects and application
restarts. - Avoid conflicting management instructions from multiple
modules.

Requirements: - Every open position must have a known management
policy. - Position state must be recoverable after restart. - The system
must not assume an order modification succeeded until confirmed. -
Emergency risk controls take precedence over strategy preferences.

### Engine 8: Research & Intelligence Engine

**Purpose:** Evaluate strategy quality, robustness, and live
performance.

Responsibilities: - Historical backtesting. - Out-of-sample
evaluation. - Walk-forward validation. - Parameter sensitivity
analysis. - Transaction-cost modelling. - Spread and slippage
analysis. - Session and regime breakdowns. - Drawdown and risk
analysis. - Live-versus-backtest comparison. - Strategy health
monitoring and alerts. - Versioning of datasets, code, parameters, and
results.

Required metrics: - Net expectancy per trade. - Win rate. - Average win
and average loss. - Profit factor. - Maximum drawdown. - Return and
risk-adjusted measures where appropriate. - Number of trades and sample
size. - Average holding time. - Spread, commission, swap, and
slippage. - Performance by session and regime. - Consecutive
wins/losses. - Exposure and time-in-market.

Requirements: - Separate training/research data from validation and
final test data. - Prevent look-ahead bias and
survivorship/data-selection bias where relevant. - Include realistic
costs and execution assumptions. - Report uncertainty and sample size. -
Do not automatically promote a strategy to live trading. - Strategy
promotion requires explicit human approval.

------------------------------------------------------------------------

## 6. System-Wide Architecture

### 6.1 Logical flow

``` text
                         PROJECT ZXCV
                               |
                         MT5 Connector
                               |
                           Data Engine
                               |
                +--------------+--------------+
                |                             |
       Microstructure Engine           Regime Engine
                |                             |
                +--------------+--------------+
                               |
                          Signal Engine
                               |
                          Risk Engine
                       (approval gate)
                               |
                        Execution Engine
                               |
                     Trade Management Engine
                               |
                       MT5 Broker Account
                               |
                    Events, Logs and Results
                               |
                 Research & Intelligence Engine
```

The Research & Intelligence Engine also operates independently on
historical datasets. It must not depend on live trading being enabled.

### 6.2 Broker adapter

Use a broker adapter abstraction so strategy and research code do not
contain broker-specific assumptions.

Conceptual interface:

``` python
class BrokerAdapter:
    def connect(self): ...
    def disconnect(self): ...
    def get_account_info(self): ...
    def get_symbol_info(self, symbol: str): ...
    def get_tick(self, symbol: str): ...
    def get_historical_bars(self, symbol, timeframe, start, end): ...
    def get_historical_ticks(self, symbol, start, end): ...
    def get_positions(self): ...
    def get_orders(self): ...
    def submit_order(self, order_intent): ...
    def modify_order_or_position(self, request): ...
    def close_position(self, request): ...
    def reconcile_state(self): ...
```

This is an architectural contract, not a demand to implement every
method immediately. MT5's actual Python API capabilities and broker
constraints must be verified before implementation.

Only one adapter/account should be active in a runtime instance.
Switching brokers must require an explicit configuration change,
reconnection, metadata refresh, and validation. Do not silently switch
accounts.

------------------------------------------------------------------------

## 7. Trading and Operating Modes

The application must support distinct modes.

### Mode A: Research

-   No broker orders.
-   Historical data and analysis only.
-   Used for feature development, backtesting, and strategy evaluation.

### Mode B: Simulation

-   Uses live or historical data.
-   Generates simulated orders and fills.
-   No broker orders.
-   Execution assumptions must be visible and configurable.

### Mode C: Demo

-   Connects to one demo MT5 account.
-   Uses actual broker quotes and demo execution.
-   All trades and account identity must be clearly labelled DEMO.

### Mode D: Live

-   Explicitly enabled by the operator.
-   Requires confirmation of broker, server, account, symbol, and risk
    configuration.
-   Must display a clear LIVE status.
-   Must enforce all risk controls.
-   Must support an immediate kill switch.
-   Must not be enabled automatically after a restart or configuration
    change unless explicitly designed and approved.

Default mode: **RESEARCH or SIMULATION**. Live trading is disabled by
default.

------------------------------------------------------------------------

## 8. Proposed Technology Stack

**Decided so far (2026-11-27):** TOML config (standard library, no YAML), SQLite, `MetaTrader5`, `python-dotenv`, `tzdata` (Windows has no time zone database), `pytest`. Approved for Phase 2: `pandas`, `numpy`. Not yet approved: SciPy, statsmodels, scikit-learn, plotting packages.

Keep the initial stack simple. Add dependencies only when they solve a
demonstrated need.

  -----------------------------------------------------------------------
  Layer                   Proposed technology     Purpose
  ----------------------- ----------------------- -----------------------
  Main language           Python                  Application, research,
                                                  orchestration

  Broker interface        MetaTrader 5 Python     MT5 terminal
                          package                 communication

  Optional execution      MQL5                    MT5-native EA or
  component                                       execution helper if
                                                  needed

  Data analysis           NumPy, pandas           Numerical processing

  Scientific tools        SciPy, statsmodels      Statistical testing

  Machine learning        scikit-learn, later if  Optional modelling
                          justified               

  Database                SQLite initially;       Persistent storage
                          PostgreSQL when needed  

  Configuration           YAML or TOML            Settings and strategy
                                                  parameters

  Logging                 Python logging /        Diagnostics and audit
                          structured logs         trail

  Testing                 pytest                  Unit and integration
                                                  tests

  Charts/reports          Plotly or matplotlib    Research visualization

  Deployment              Windows initially; VPS  MT5 terminal runtime
                          later                   
  -----------------------------------------------------------------------

Do not introduce a distributed architecture, message broker, Kubernetes,
or complex cloud services in the MVP unless a concrete requirement
justifies them.

------------------------------------------------------------------------

## 9. Data Requirements and Integrity

### Required initial market fields

At minimum, capture where available: - Broker/server identifier. -
Broker symbol name. - Canonical internal symbol (`XAUUSD`). - Timestamp
from source. - Local receive timestamp. - Bid. - Ask. - Mid-price
derived from bid/ask. - Spread in price units and points. - Tick
flags/volume fields where supplied. - Source and data-quality flags.

For bars: - Time. - Open. - High. - Low. - Close. - Tick volume. -
Spread, if supplied. - Real volume, only if genuinely supplied and
correctly interpreted.

### Data quality checks

-   Timestamp monotonicity and timezone handling.
-   Duplicate tick detection.
-   Missing intervals.
-   Stale quote detection.
-   Invalid or crossed bid/ask checks.
-   Outlier detection without silently deleting valid market events.
-   Broker symbol metadata consistency.
-   Historical/live data continuity checks.

Store original timestamps and clearly document timezone conversions.
Never assume the broker's server timezone equals Malaysia time or UTC.

### Time zone policy (decided 2026-11-27)

- The raw broker server time is stored exactly as MT5 reports it. It is never overwritten.
- Reports convert it to UTC through the broker's real zone, `Europe/Athens` (UTC+2 in winter, UTC+3 in summer). This was checked against 148 weekly market reopens from 2024 to 2026: 147 convert exactly to Sunday 18:00 New York time, so the mapping holds through every clock change.
- Each collection run also compares the zone with a live tick and records the result (`tz_verified`). A closed market gives "not verified", which is a warning, not an error.
- Times are shown to the user in Malaysia time (`Asia/Kuala_Lumpur`, UTC+8, no summer time).
- Sessions (Tokyo, London, New York) will be defined in each city's local time so summer time is handled. The gold market reopens Monday 07:00 Malaysia time while the US is on winter time, and 06:00 while it is on summer time.

### Research periods (decided 2026-11-27, changed twice the same day)

Latest change by the user: research uses the live account only (`JustMarkets-Live6`), whose history starts 2024-11-15.
Periods are UTC dates in `config/app.toml`:

| Period | Dates | Use |
|--------|-------|-----|
| Research | 2024-11-15 to 2025-06-30 | Feature and strategy development |
| Validation | 2025-07-01 to 2025-12-31 | Checking choices made in research |
| Final test | 2026-01-01 onward | Locked. Not looked at until Phase 3 and a human decision |

The earlier split (2023 to 2024 research, 2025 validation, demo data) is no longer used. The broker serves ticks only from
2026-07-08, all inside the locked period, so tick research is not possible yet. Spread only (not prices) was read for 2026
to compare live and demo and to describe the cost, so the final test is not fully unseen.

### Data retention

Define retention based on storage capacity and research needs. Raw data
should be retained separately from derived features so features can be
recomputed when logic changes.

------------------------------------------------------------------------

## 10. Strategy Research Framework

Every strategy must have a written research specification before coding.

Each specification should define: 1. Market hypothesis. 2. Required
data. 3. Entry conditions. 4. Exit conditions. 5. Stop-loss logic. 6.
Position sizing assumptions. 7. Eligible market regimes. 8. Eligible
sessions. 9. Transaction-cost assumptions. 10. Invalidation criteria.
11. Validation plan. 12. Strategy version.

### Initial hypotheses to investigate

These are research candidates, not proven edges.

**Hypothesis A: Momentum continuation** - Test whether short-term
directional persistence after a measurable acceleration event has
positive expectancy. - Include spread, volatility, session, and
quote-quality filters.

**Hypothesis B: Compression-to-expansion breakout** - Identify periods
of reduced realized volatility or narrow ranges. - Test whether
subsequent range expansion produces tradable continuation. - Avoid
look-ahead when defining compression and breakout levels.

**Hypothesis C: Range mean reversion** - Identify objectively defined
ranging conditions. - Test whether deviations from a reference price or
range boundary revert sufficiently to cover costs. - Disable when trend
or volatility conditions invalidate the setup.

**Hypothesis D: Session-conditioned behaviour** - Test whether strategy
performance differs by trading session and overlap. - Use broker-local
timestamps converted with explicit timezone rules. - Do not assume
session effects exist before testing.

### Strategy acceptance

A strategy should not proceed to live deployment merely because it has a
high historical win rate.

Review: - Net expectancy after realistic costs. - Sufficient trade count
and uncertainty. - Out-of-sample performance. - Walk-forward
stability. - Parameter sensitivity. - Drawdown and tail-loss
behaviour. - Performance across different market conditions. -
Sensitivity to spread and slippage. - Demo forward-test results. -
Operational reliability.

A strategy that only works under narrow parameter settings or
unrealistic fills should be rejected.

------------------------------------------------------------------------

## 11. Risk Management Requirements

Risk management is a mandatory system layer, not an optional strategy
feature.

### Initial safeguards

All values must be configurable. Final numerical limits must be chosen
by the operator before demo/live use.

-   Maximum risk per trade.
-   Maximum daily realized loss.
-   Maximum daily loss including floating P/L, if configured.
-   Maximum aggregate open risk.
-   Maximum simultaneous positions.
-   Maximum lot size.
-   Maximum spread.
-   Maximum deviation/slippage.
-   Minimum free margin.
-   Maximum consecutive losses, if used.
-   Cooldown period after configured events.
-   Manual emergency stop.

### Fail-safe behaviour

The system must reject new trades if: - MT5 connection is lost or
uncertain. - Account identity does not match configuration. - Symbol
metadata is unavailable. - Quote data is stale. - Risk calculations
fail. - Position/order state cannot be reconciled. - A daily loss limit
or kill switch is active. - The execution engine cannot determine
whether a prior order was filled.

Never automatically increase risk after losses. Never use martingale or
grid recovery as a default risk mechanism.

------------------------------------------------------------------------

## 12. Execution and Broker Compatibility

The system must query and validate broker-specific specifications at
startup and before order placement.

Important fields include: - Symbol name and suffix/prefix. - Digits and
point. - Tick size and tick value. - Contract size. - Minimum, maximum,
and step volume. - Stops level and freeze level. - Allowed order and
filling modes. - Trading sessions and symbol trade status. - Margin
requirements where available. - Commission and swap assumptions. -
Account currency and leverage context.

Do not hardcode assumptions such as a universal XAUUSD contract size or
pip value.

### Broker policy

-   Use one active broker/account at a time.
-   HFM and JustMarkets are potential broker choices, not simultaneous
    connections in the initial design.
-   Before selecting a broker, verify the exact account type,
    contracting entity, MT5 availability, automated trading rules,
    scalping restrictions, and applicable terms.
-   Do not assume all strategies are permitted by every broker.
-   No price manipulation, abusive order traffic, or attempts to exploit
    platform errors.
-   Switching brokers requires a controlled reconfiguration and fresh
    demo validation.

------------------------------------------------------------------------

## 13. Observability, Logging, and Reporting

The system must provide enough information to reconstruct why it did or
did not trade.

Log events such as: - Application start/stop. - Broker connection and
disconnection. - Account and symbol validation. - Data gaps and stale
quotes. - Regime changes. - Signals generated and rejected. - Risk
approvals and rejections. - Order intents and broker responses. - Fills,
modifications, and closes. - Slippage and transaction costs. -
Kill-switch activations. - Exceptions and recovery actions.

Each trade should be traceable to: - Strategy name and version. -
Configuration version. - Signal identifier. - Market data timestamp. -
Risk decision. - Order intent. - Broker order/deal ticket. - Actual fill
and exit details.

Provide a daily report with: - Number of signals. - Number of
accepted/rejected signals. - Trades and outcomes. - Net P/L. - Costs. -
Drawdown. - Average spread and slippage. - Performance by strategy,
session, and regime. - Operational errors.

------------------------------------------------------------------------

## 14. Security and Operational Safety

-   Never commit broker passwords, investor passwords, API keys, or
    personal account details to source control.
-   Use environment variables or a local secrets mechanism.
-   Redact credentials and account-sensitive information from logs.
-   Use least-privilege access where possible.
-   Keep live-trading enablement separate from ordinary configuration.
-   Require explicit operator confirmation before live trading.
-   Protect configuration files from accidental modification.
-   Maintain backups of configuration, database, and research results.
-   Ensure the application can recover safely after a crash or terminal
    restart.
-   Do not assume that an application restart means existing positions
    are closed.

------------------------------------------------------------------------

## 15. Development Roadmap

Moved to [ROADMAP.md](ROADMAP.md). Status 2026-11-27: Phase 0 and Phase 1 are built. Phase 2 is next, after review.

------------------------------------------------------------------------

## 16. Suggested Repository Structure

*This was the plan. The real layout so far is `src/zxcv/core`, `broker`, `data`, plus `config/`, `scripts/` and `tests/`, listed in `.claude/CLAUDE.md`. The `engines/`, `strategies/`, `backtesting/`, `reporting/` and `safety/` folders do not exist yet.*

Start with a clean modular monolith. Avoid premature microservices.

``` text
project-zxcv/
|
|-- README.md
|-- pyproject.toml
|-- .env.example
|-- .gitignore
|
|-- config/
|   |-- app.yaml
|   |-- broker.example.yaml
|   |-- risk.yaml
|   |-- strategies/
|       |-- baseline.example.yaml
|
|-- docs/
|   |-- architecture.md
|   |-- strategy-research-template.md
|   |-- risk-policy.md
|   |-- operations-runbook.md
|
|-- src/
|   |-- zxcv/
|       |-- __init__.py
|       |-- main.py
|       |
|       |-- core/
|       |   |-- config.py
|       |   |-- events.py
|       |   |-- models.py
|       |   |-- clock.py
|       |   |-- logging.py
|       |
|       |-- broker/
|       |   |-- base.py
|       |   |-- mt5_adapter.py
|       |   |-- symbol_specs.py
|       |   |-- reconciliation.py
|       |
|       |-- data/
|       |   |-- collector.py
|       |   |-- historical.py
|       |   |-- validation.py
|       |   |-- storage.py
|       |
|       |-- engines/
|       |   |-- microstructure.py
|       |   |-- regime.py
|       |   |-- signal.py
|       |   |-- risk.py
|       |   |-- execution.py
|       |   |-- trade_management.py
|       |   |-- research.py
|       |
|       |-- strategies/
|       |   |-- base.py
|       |   |-- momentum.py
|       |   |-- breakout.py
|       |   |-- mean_reversion.py
|       |
|       |-- backtesting/
|       |   |-- engine.py
|       |   |-- fills.py
|       |   |-- costs.py
|       |   |-- metrics.py
|       |   |-- validation.py
|       |
|       |-- reporting/
|       |   |-- daily_report.py
|       |   |-- performance.py
|       |
|       |-- safety/
|           |-- kill_switch.py
|           |-- live_guard.py
|           |-- limits.py
|
|-- tests/
|   |-- unit/
|   |-- integration/
|   |-- backtesting/
|   |-- safety/
|
|-- scripts/
|   |-- inspect_mt5.py
|   |-- collect_history.py
|   |-- validate_data.py
|
|-- data/
|   |-- raw/
|   |-- processed/
|   |-- research/
|
|-- logs/
|
|-- reports/
|
|-- notebooks/
```

The exact structure may evolve. Keep business logic independent of
MT5-specific calls wherever practical.

------------------------------------------------------------------------

## 17. MVP Acceptance Criteria

The first usable milestone is a reliable research/data application, not
a live trading bot.

MVP must be able to:

1.  Start in research mode by default.
2.  Load configuration without exposing secrets.
3.  Connect to one MT5 terminal.
4.  Verify the configured account and server.
5.  Locate and validate the broker's XAUUSD symbol, including suffix
    variations.
6.  Read current bid/ask quotes.
7.  Retrieve available historical bars and ticks.
8.  Persist data with source timestamps and broker metadata.
9.  Detect stale quotes, missing data, and malformed observations.
10. Calculate basic spread, returns, volatility, and tick-frequency
    features.
11. Produce a simple data-quality and collection report.
12. Disconnect cleanly.
13. Pass unit tests for validation and risk-related primitives.
14. Demonstrate that research mode cannot place live orders.

No automated live order placement is required for the MVP.

**MVP status (2026-11-27):** 13 of 14 met, 1 met in code but not active (item 4).

| # | Item | Status |
|---|------|--------|
| 1 | Research mode by default | Met |
| 2 | Config without exposing secrets | Met |
| 3 | Connect to one MT5 terminal | Met |
| 4 | Verify account and server | Met in code. Not yet active: `.env` has no login or server set |
| 5 | Find the XAUUSD symbol with suffix | Met (`XAUUSD.c`) |
| 6 | Read bid and ask | Met |
| 7 | Retrieve bars and ticks | Met |
| 8 | Persist with timestamps and broker metadata | Met |
| 9 | Detect stale quotes, missing data, malformed rows | Met |
| 10 | Spread, returns, volatility, tick-frequency features | Met for bars (spread, returns, volatility, ATR, efficiency, tick activity). Tick-level features not possible yet |
| 11 | Data-quality and collection report | Met |
| 12 | Disconnect cleanly | Met |
| 13 | Unit tests for validation and risk primitives | Partly: validation is tested. Risk primitives are Phase 4 |
| 14 | Research mode cannot place live orders | Met: no order code exists, a test checks it, and live mode is refused at startup |

------------------------------------------------------------------------

## 18. Key Risks and Mitigations

  -----------------------------------------------------------------------
  Risk                                Mitigation
  ----------------------------------- -----------------------------------
  Overfitting                         Out-of-sample, walk-forward, and
                                      parameter sensitivity tests

  Poor tick-data quality              Data validation, gap reports,
                                      source metadata

  Unrealistic backtests               Bid/ask-aware fills and realistic
                                      costs

  Broker execution differences        Demo validation and execution
                                      measurement

  Broker rule violations              Review applicable entity/account
                                      terms before deployment

  Duplicate orders after timeout      Reconcile broker state before retry

  MT5 disconnection                   Fail closed, reconnect safely,
                                      reconcile positions

  Incorrect lot sizing                Query symbol specifications and
                                      test calculations

  Strategy degradation                Monitor rolling performance and
                                      disable by policy

  Excessive complexity                Build one phase at a time; justify
                                      every dependency

  Credential exposure                 Local secrets, environment
                                      variables, redacted logs
  -----------------------------------------------------------------------

------------------------------------------------------------------------

## 19. Decisions Still to Be Confirmed

**Status 2026-11-27:**

| Decision | Status |
|----------|--------|
| Initial broker | Open. Development uses a JustMarkets demo account (`JustMarkets-Demo6`). HFM or JustMarkets for live is still to be chosen |
| Broker legal entity and account type | Open for live. The demo account is a cent account |
| MT5 terminal environment | Decided: local Windows 11 machine, terminal installed and logged in |
| Exact XAUUSD symbol name | Decided for the demo account: `XAUUSD.c`. Re-check on any other account |
| Account currency | Demo account is `USC` (US cents). The live account may differ. Sizing code must read it from the broker |
| Initial risk limits | Open. Needed before Phase 4 |
| Sessions and time zone policy | Time zone decided (see section 9). Preferred sessions open: plan is Tokyo, London and New York in local city time |
| Holding horizon and trade frequency | Decided direction 2026-11-27: scalping, holds of seconds to a few minutes. Evidence so far (no trend persistence, tiny reversal) says costs of $0.19 to $0.41 per trade are too high at that horizon. Slower holds are an open option |
| Data storage | Decided: SQLite, kept outside OneDrive |
| Dashboard in MVP | Open. Not needed so far |

The original list follows.

Do not silently invent these values. Ask the user when a decision is
needed.

-   Initial broker: HFM or JustMarkets.
-   Exact broker legal entity and account type.
-   MT5 terminal operating environment.
-   Exact broker XAUUSD symbol name.
-   Account currency.
-   Initial risk limits.
-   Preferred trading sessions and timezone policy.
-   Strategy holding horizon and target trade frequency.
-   Data storage choice for the first release.
-   Whether a dashboard is needed in the MVP.

Until these are confirmed, use safe placeholders and research-only
defaults.

------------------------------------------------------------------------

## 20. Instructions for the AI Coding Agent

You are assisting with implementation of Project ZXCV. Treat this
document as the product and architecture baseline.

### Working rules

1.  **Do not build the entire system in one pass.** Implement the
    roadmap incrementally.
2.  Start by inspecting the repository and current environment before
    changing files.
3.  If the repository is empty, scaffold only the Phase 0 foundation.
4.  Before implementing a phase, summarize the proposed files,
    dependencies, and acceptance criteria.
5.  Prefer small, testable modules and explicit interfaces.
6.  Keep strategy logic independent from broker-specific code.
7.  Do not hardcode broker symbol specifications, contract sizes, pip
    values, lot steps, or account assumptions.
8.  Do not invent MT5 API methods. Verify the installed package and
    official API capabilities before using them.
9.  Do not place live orders during development or testing.
10. Default to research/simulation mode and make live trading opt-in
    with explicit safeguards.
11. Add tests for calculations, state transitions, risk limits, and
    failure handling.
12. Use realistic bid/ask and transaction-cost assumptions in research.
13. Never claim that a strategy has an edge without reproducible
    evidence.
14. Document assumptions, limitations, and unresolved decisions.
15. Do not add machine learning, complex infrastructure, or unnecessary
    dependencies without a measurable reason.
16. If a requirement is ambiguous or affects financial risk, stop and
    ask rather than guessing.
17. Never expose credentials in source code, logs, examples, or commits.

### First task: Phase 0 only (done 2026-11-27)

Begin with the following:

1.  Inspect the existing project directory and Python environment.
2.  Report the available Python version, operating system, MT5 terminal
    availability, and relevant installed packages.
3.  Propose a minimal repository scaffold.
4.  Implement configuration loading, structured logging, a safe
    application entry point, and a basic MT5 connectivity/inspection
    script.
5.  The inspection script may read account and symbol information but
    must not submit, modify, or close orders.
6.  Add tests for configuration validation and safe startup behaviour.
7.  Write setup instructions and a clear explanation of how to run the
    inspection script.
8.  Do not proceed to strategy development or trading execution until
    Phase 0 is reviewed.

### Definition of done for Phase 0

-   Project starts in research-only mode.
-   Configuration is validated.
-   No credentials are committed.
-   MT5 connection status can be inspected.
-   Account identity and XAUUSD symbol metadata can be read when MT5 is
    available.
-   No order-placement code is invoked by the inspection workflow.
-   Tests pass.
-   Setup and limitations are documented.

------------------------------------------------------------------------

## Final Product Principle

**Project ZXCV exists to discover and operate a measurable trading edge,
not to manufacture activity.**

The system should be comfortable doing nothing when data is unreliable,
market conditions are unsuitable, risk limits are reached, or no
validated opportunity exists.

A robust no-trade decision is a successful system decision.

------------------------------------------------------------------------

## Document history

| Version | Date | Change |
|---------|------|--------|
| 0.1 | 2026-11-27 | Initial specification |
| 0.4 | 2026-11-27 | Engine status and MVP status refreshed. Scalping direction recorded. S001 rejected. See `docs/HANDOVER.md` |
| 0.3 | 2026-11-27 | Research periods changed to 2023 to 2025 with all of 2026 locked. Tick limit noted |
| 0.2 | 2026-11-27 | Added build status per engine (5.1), time zone policy and research periods (section 9), decided technology (section 8), MVP status (section 17) and decision status (section 19). Roadmap moved to `ROADMAP.md`. Repository structure marked as a plan |
