# CLAUDE.md — Project ZXCV

Source of truth for this project. Keep it short and true.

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
2. New package, API or service: `dev-new-dependency` first, and wait for the user's yes.
3. Before committing risky areas: `dev-review`, then `dev-ship-check`.
4. At the end: `dev-docs`, then `dev-commit`, then `dev-report`.

Working rules on top of the skills:

- Reply terse and in plain English (`dev-terse`, `dev-report`). Plain English wins if the two clash.
- Make the smallest complete change. Close with what you skipped and any risk (`dev-lean`).
- Mark a deliberate shortcut with `# shortcut: <limit>, <when to upgrade>`. List them with `git grep -nE '#\s*shortcut:'`.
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

Nothing else is built yet.

### Commands

Not set up yet. Add install, lint, test and run commands here when the code exists.

### Decisions log

| Date | Decision | Why |
|------|----------|-----|
| 2026-11-27 | Project folder created with the PRD v0.1 and the nine `dev-*` skills. Skills are mandatory (see top of this file) | Same working rules as earlier projects, written to work for any project |
