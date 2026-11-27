# Project ZXCV

Research-first Python and MT5 system for XAUUSD. Spec: `docs/Project_ZXCV_PRD.md`. Phases: `docs/ROADMAP.md`.

Current state: Phase 0. The app starts in research mode only. No order code exists.

## Setup (Windows)

1. Install Python 3.12 or newer.
2. Install the MetaTrader 5 terminal, log in to your broker account, and leave it open.
3. From the project folder:

```
python -m pip install -e ".[dev]"
copy .env.example .env
```

4. Optional: put your account number and server name in `.env`. The inspection then checks you are on the right account. No password is ever needed.

## Run

| Command | What it does |
|---------|--------------|
| `python -m zxcv.main` | Starts the app in research mode. Places no orders. |
| `python scripts/inspect_mt5.py` | Reads terminal, account and XAUUSD symbol info and prints a report. Exit code 0 means every check passed. |
| `python -m pytest -q` | Runs the tests. They use a fake MT5 and never touch a real terminal. |

## Settings

- `config/app.toml`: mode, symbol, log level. Only `research` and `simulation` are accepted. Anything else stops startup.
- `.env`: `ZXCV_MT5_LOGIN`, `ZXCV_MT5_SERVER`. Never commit this file.

## What the inspection script does and does not do

It only reads. It calls `initialize`, `terminal_info`, `account_info`, `symbol_info`, `symbols_get`, `symbol_info_tick` and `shutdown`. It sends, changes and closes no orders. It does not add symbols to Market Watch. The account number is masked in the output. Tick time is shown as a raw server epoch because the broker timezone is not assumed.

If the symbol name has a broker suffix (for example `XAUUSD.c`), it is found automatically. If several symbols match, the script reports a problem and does not pick one.

## Limits

- Logs go to the console only. No log file yet.
- Tests use a fake MT5. The real script was run once against a demo account on 2026-11-27.
- `scripts/inspect_mt5.py` adds `src` to the import path itself, so it also works without the install step.
