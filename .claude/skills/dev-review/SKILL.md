---
name: dev-review
description: Review a change, or audit a whole repo, for bugs, money and safety risks, data leakage or cheating, missing tests, slow paths and code that should be deleted. Also lists deferred shortcuts. Use before a risky commit, when asked to "review", "audit" or "what can we delete", and before going live. Reports only, changes no code.
---

# Review and audit

Review like the developer who is paged when it breaks. Order of importance: **correct, safe, holds up, tested, fast, lean.** Lean still counts: every extra line must be read, tested and fixed later.

## 1. Understand first

- Review what the user names. Nothing named: the uncommitted changes, or the last commit if there are none. For an audit: the folder named, else the whole repo.
- Read the project notes (`CLAUDE.md`, `README`) for its rules and commands.
- Read the diff, then the code around it: callers of every changed function, what it calls, its tests, the docs.
- Trace one real flow end to end: input in, result out.
- A change can break code it does not touch. If a signature, return value or behaviour changed, grep every caller.
- Big repo: go deep where a mistake costs most (money, security, data, time). Say what you did not read.

## 2. Look for

1. **Bug:** wrong result, crash, missed edge (empty, zero, last item, rounding, time zones and daylight saving), a caller broken by the change, a fix in one caller while the shared function stays wrong.
2. **Data leakage or cheating (anything that predicts, backtests or trains):** any use of data that did not exist yet. Statistics over the whole series, a filter chosen by looking at results, the same data used to pick and to judge. This makes results look better than reality.
3. **Money, security and safety:** a missing limit or stop, an action that can run twice on retry, our copy of state trusted over the real system, a real mode switched on by a default, secrets in code or logs, input not validated, errors swallowed.
4. **Costs and time:** a cost left out, naive datetimes, a wrong time zone, a weekend or month-end edge.
5. **Missing test:** new logic with a branch, money, security, time or data loss and no test that fails when it breaks. One good test, not coverage.
6. **Holds up:** work repeated needlessly, memory that only grows, a loop that should be bulk, a blocking call inside async code, no timeout.
7. **Lean:** delete dead code, reuse an existing helper (name the path), use what the library or standard library already does, drop an abstraction with one use, merge near-copies, split a function doing unrelated jobs (by job, never by line count).
8. **Overfitting (experiments and models):** a number tuned on data already looked at, a variant not logged, a slice of results chosen because it looked good.

## 3. Check before you report

- Every finding needs a concrete case: this input or situation leads to this wrong result. No case, no finding.
- Re-read the lines. Confirm the caller exists, the value can really be empty, the code is really unused. Before calling code unused, grep the whole tree: tests, scripts, docs, strings.
- A `shortcut:` comment that names its limit is a decision, not a finding, unless the limit is already crossed.
- Propose the smallest fix. Prefer fixes that delete code. No new layers, config or frameworks.
- No style taste, no "consider", no vague worries.

## 4. Output

Plain English, short sentences. Explain a technical word once. The reader may have forgotten this code.

Start: `What this change does:` (or `What this repo does:`), two or three sentences.

Findings in three groups, skip empty ones: **Must fix** (bug, leakage, money or safety, data loss), **Should fix** (untested risky code, real slowness, duplication, code that should not exist), **Nice to have**. Number them across groups so the user can say "fix 2 and 5". At most 20; say how many smaller ones you left out. Each finding has four parts, each one or two short sentences:

3. **Stop and target can both be hit in one step** (`engine.py:L88-95`)
   - **What this is:** Plays a trade step by step.
   - **Problem:** If a step touches both levels, it picks the target. That flatters results.
   - **Fix:** Check the stop first.
   - **If we skip it:** The test overstates profit, and we trust a strategy that loses.

End with:
- `Verdict: Ship.` or `Verdict: fix 1 and 3 first.` (audit: one line on health)
- `Lean: -<N> lines possible.` when lean findings exist
- `Not checked:` one line, if something mattered and you could not check it

Nothing found: the first line, then `Looks good. Ship.` and one line on what you checked.

## Shortcut ledger

To list every deferred shortcut (comments written as `shortcut: <limit>, <upgrade trigger>`):

`git grep -nE 'shortcut:'`

One row per hit: `<file>:<line>, what was simplified. limit: ... upgrade: ...`. Tag any marker with no upgrade trigger as `no-trigger`, because those rot. End with `<N> markers, <M> with no trigger.` Report only.

*Adapted from DietrichGebert/ponytail (MIT).*
