# ⚡ Project ZXCV

### *Is there a real edge in gold, or is it just noise with a spread attached?*

A research-first quant system for **XAUUSD**, built in Python on MetaTrader 5. It does not assume gold can be beaten. It tests whether it can, with the costs left in.

![Python](https://img.shields.io/badge/python-3.12+-3776AB?logo=python&logoColor=white)
![Tests](https://img.shields.io/badge/tests-146%20passing-2ea44f)
![Mode](https://img.shields.io/badge/mode-research%20only-blue)
![Orders](https://img.shields.io/badge/order%20code-none%20exists-critical)
![Phase](https://img.shields.io/badge/phase-3%20of%207-orange)

> **A rejected strategy is a valid result.** Nine were. See the scoreboard below.

---

## 🎯 The idea

Most retail bots start with a strategy and hope. ZXCV starts with the question and tries to kill every answer.

| Principle | What it means here |
|-----------|--------------------|
| 🔬 **Evidence over hope** | Every strategy is a hypothesis. It gets a written spec and a pass bar *before* any code |
| 🔒 **A locked final exam** | Only data after 2026-12-31 is sealed (nothing exists there yet). The data loader refuses to open it |
| 💸 **Costs are not optional** | Spread, commission and slippage are in every number, at today's level and not just the cheap past |
| 🛑 **Risk has veto power** | No signal can bypass risk control (Phase 4) |
| 🧾 **Everything is reproducible** | Every result saves its git commit and a data fingerprint |
| 🚫 **No order code** | None exists. A test fails the build if any is added |

---

## 🏁 Scoreboard

*All numbers are HFM XAUUSDc, 2026 only: research Jan to Jun, validation Jul to Dec (updated 2026-11-28). Cost per round trip is about $0.47. Strategies are judged on research data against a bar written first. A pass would still need validation and a forward test.*

| Question | Verdict | The number |
|----------|---------|------------|
| Does volatility regime (`vol_state`) predict what comes next? | ✅ **Works** | Forward volatility ranks low < normal < high < abnormal in both periods |
| Does a trend regime (`trend_state`) predict trendiness? | ❌ Rejected | Wrong way round out of sample |
| Does trendiness persist at M5, M15 or H1? | ❌ Rejected | No size passes in both periods |
| **V001**: forecast the size of the next 5, 10, 30 minutes of movement | ✅ **Passed** research and validation | R-squared 0.37 to 0.52, beats persistence at every horizon. Size only, not direction |
| S001 to S004, S007, S009 (reversal, breakout, momentum, volatility structures, random-walk and coin-flip benchmarks, 1 to 15 minute holds) | ❌ All rejected | Gold is close to a random walk at these horizons (variance ratio 0.90 to 0.96). A coin flip loses about one cost per trade, -$0.39 |
| S008 daily momentum (20, 60, 120 days) | 🟡 Closest, still rejected | All positive, but monthly t at most 1.46 against a bar of 2.1. 60-day Sharpe 0.60 against 0.54 always-long |
| S010 follow the first 5-minute candle of the hour (fixed hold, then 1:2 stop and target) | ❌ Rejected | Net -$0.15 to -$0.45 (medium), noise on big candles, target hit 31% (a random walk gives about 33%) |
| S011 catch hour-long runs: A ride a 15-minute move, B straddle sized by V001 | ❌ Rejected | A net -$1.10 per trade. B net -$0.49, but $0.08 before cost, so no edge |
| When is trading cheapest? | 📍 London and New York overlap | Spread is the smallest share of movement there |

### 🩸 The cost problem

```
HFM XAUUSDc spread, median (points, 100 points = $1.00)

2023            ██████████████████████       22 to 30
2024            ██████████████████████████▌  27 to 32
2025            ███████████████████████████  30 to 34
2026            ██████████████████████████████ 34
```

Gold moves a few dollars in a few minutes. A round trip pays the full spread once (buy at the ask, sell at the bid), plus slippage. At $0.34 for the spread alone (about $0.44 with slippage), a tiny edge is invisible. The spread gate (`research/spread_gate.py`) checks, bar by bar, whether the expected move beats that cost, and the entry plan (`research/entry_plan.py`) sets entry, stop and target from the live bid and ask. That is the main enemy of this project.

---

## 🧠 How it works

```mermaid
flowchart LR
    MT5[MetaTrader 5<br/>read-only] --> D[Data Engine<br/>validate and store]
    D --> M[Microstructure<br/>features]
    D --> R[Regime Engine<br/>vol_state]
    M --> S[Signal Engine]
    R --> S
    S --> K{{Risk Engine<br/>has the veto}}
    K --> E[Execution<br/>Phase 5]
    E --> T[Trade Mgmt]
    D -.-> X[Research Engine<br/>backtest and validation]
    classDef built fill:#1f6feb,color:#fff,stroke:#1f6feb;
    classDef todo fill:#30363d,color:#8b949e,stroke:#30363d;
    class MT5,D,M,R,X built;
    class S,K,E,T todo;
```

🟦 built or started · ⬜ not built yet

### 🗓️ The roadmap

| Phase | What | Status |
|-------|------|--------|
| 0 | Foundation: config, logging, safe entry point | ✅ Built |
| 1 | Data engine: MT5 bars and ticks, validation, SQLite, time zones | ✅ Built |
| 2 | Research foundation: costs, features, future-data test, regimes | ✅ Built (no tick features, no charts) |
| 3 | Backtesting and first strategy | 🟡 Started. nine strategies rejected at step 0, no backtester |
| 4 | Risk engine and simulation | ⬜ |
| 5 | MT5 demo execution | ⬜ |
| 6 | Live readiness (needs your explicit approval) | ⬜ |
| 7 | Ongoing research | ⬜ |

Full detail and every result: `docs/ROADMAP.md`. Spec: `docs/Project_ZXCV_PRD.md`.

---

## 🛡️ Safety rails

- **Research mode by default.** Only `research` and `simulation` are accepted. Demo and live stop startup.
- **Fail closed.** Bad, stale or missing data means no trade.
- **No LLM in the trading path.** Plain Python.
- **Look-ahead is tested.** Every feature and label must pass the future-data test in `research/leakage.py`. A test checks that it catches a planted peek.
- **Secrets stay in `.env`.** Logs mask them and the account number.
- **No auto-tuning.** Parameter changes are never applied automatically.

---

## 🚀 Quick start (Windows)

1. Install Python 3.12 or newer.
2. Install the MetaTrader 5 terminal, log in to your broker account, and leave it open.
3. From the project folder:

```
python -m pip install -e ".[dev]"
copy .env.example .env
python -m pytest -q
python scripts/inspect_mt5.py
```

4. Optional: put your account number and server name in `.env`. The inspection then checks you are on the right account. No password is ever needed.

New session or new laptop? Read `docs/HANDOVER.md` first. The database is not in git, so it must be copied or recollected.

---

## 🧰 Command deck

| Command | What it does |
|---------|--------------|
| `python -m zxcv.main` | Starts the app in research mode. Places no orders. |
| `python scripts/inspect_mt5.py` | Reads terminal, account and XAUUSD symbol info and prints a report. Exit code 0 means every check passed. |
| `python scripts/collect_history.py --timeframe M1 --since config --tick-hours 336` | Stores closed bars from `data_start` and 14 days of ticks (`--tick-hours 3700` takes everything the broker holds, a week at a time). Use `--bars 1000` for the latest bars instead. `0` skips either part. |
| `python scripts/check_history.py` | Lists unusual bar gaps and checks the weekly reopen against the broker time zone. |
| `python scripts/monitor_quotes.py --seconds 60` | Stores every live quote change and counts stale stretches. |
| `python scripts/cost_profile.py` | Spread by New York hour for the research and validation periods, compared with typical 5-minute moves. Writes CSV to `reports/`. |
| `python scripts/feature_report.py` | Builds bar features on the research and validation data, runs the future-data test and prints a summary. |
| `python scripts/horizon_report.py` | Does trendiness persist at M5, M15, H1? Writes a record to `results/`: code commit, data fingerprint, parameters, results. |
| `python scripts/regime_report.py` | Sessions and baseline regimes: future-data test, what the next 60 minutes did per label, label length, cost by session. |
| `python scripts/session_report.py` | Spread against movement by session, big-range days and the first-Friday data window. Writes a record to `results/`. |
| `python scripts/spread_gate_report.py` | How often the spread gate is open: expected move at least 2 times the round-trip cost. Writes a record to `results/`. |
| `python scripts/validate_data.py` | Prints a quality report for every stored dataset, with UTC and Malaysia times. Exit 0 only if all are ok. |
| `python -m pytest -q` | Runs the tests. They use a fake MT5 and never touch a real terminal. |

---

## 🕰️ Time zones

Raw rows keep the broker's own server time, exactly as MT5 reports it. Reports convert it to UTC and then to Malaysia time. The broker's zone is `broker_timezone` in `config/app.toml`. It follows the broker's summer time, so UTC+2 in winter and UTC+3 in summer. Malaysia has no summer time. Each run compares the zone with a live tick and records the result as `tz_verified`. A closed market gives "not verified", which is a warning, not an error.

Checked against 148 weekly market reopens from 2024 to 2026: 147 convert exactly to Sunday 18:00 New York time.

## ⚙️ Settings

- `config/app.toml`: mode, symbol, log level, database path, time zones. Only `research` and `simulation` are accepted. Anything else stops startup.
- `config/app.toml` also holds the research periods: research 2026-01-01 to 2026-06-30, validation 2026-07-01 to 2026-12-31 (HFM XAUUSDc only). The old 2026 lock was removed by the user, so there is no unseen data left. Only data after 2026-12-31 is locked.
- `.env`: `ZXCV_MT5_LOGIN`, `ZXCV_MT5_SERVER`, `ZXCV_MT5_PATH` (which `terminal64.exe` when more than one MT5 is installed), `ZXCV_MT5_SYMBOL` (exact broker symbol when the name is ambiguous), `ZXCV_DB_PATH` (keep the database out of OneDrive, for example `C:\ZXCV-data\zxcv.db`). Never commit this file.

## 🔍 What the inspection script does and does not do

It only reads. It calls `initialize`, `terminal_info`, `account_info`, `symbol_info`, `symbols_get`, `symbol_info_tick` and `shutdown`. It sends, changes and closes no orders. It does not add symbols to Market Watch. The account number is masked in the output. Tick time is shown as a raw server epoch because the broker timezone is not assumed.

If the symbol name has a broker suffix (for example `XAUUSD.c`), it is found automatically. If several symbols match, the script reports a problem and does not pick one.

## 📁 Map

| Path | What lives there |
|------|------------------|
| `src/zxcv/core/` | Config, JSON logging, the clock (the only place broker time becomes UTC), research splits |
| `src/zxcv/broker/` | Read-only MT5 inspection |
| `src/zxcv/data/` | Storage (the one database module), validation, collection |
| `src/zxcv/research/` | Features, regimes, sessions, costs, leakage test, experiment records, V001 forecast, strategy studies S009 to S011 |
| `docs/strategies/` | One spec per strategy, pass bar written before any run. V001, S009, S010, S011 live here, S001 to S008 are in git history up to `7b4d0ba` |
| `results/` | Saved experiment records |
| `.claude/` | Project rules and the `dev-*` skills |

## ⚠️ Honest limits

- Logs go to the console only. No log file yet.
- Tests use a fake MT5. The real scripts were run against HFM's terminal on 2026-11-27.
- Data is XAUUSDc from one broker (HFM, real cent account). Spread is a broker-set constant, not a market quote. No CSV export yet.
- Commission, slippage and swap are unknown.
- Ticks exist only from 2026-07-08, now inside the validation period, so tick research is possible but small.
- The database holds raw rows, duplicates included. Re-running a collection adds a new dataset, it does not merge.
- `scripts/inspect_mt5.py` adds `src` to the import path itself, so it also works without the install step.
- Nothing here is financial advice, and nothing here is a profitable system. Profit is never assumed.

---

<sub>*The system should be comfortable doing nothing. A robust no-trade decision is a successful decision.*</sub>
