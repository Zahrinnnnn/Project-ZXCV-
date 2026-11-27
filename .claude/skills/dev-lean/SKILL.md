---
name: dev-lean
description: Make the smallest complete change in any codebase, and pick the right way to work for the task (build a feature, fix a bug, investigate an unknown failure, or just verify). Use whenever writing, fixing, refactoring or checking code, and when choosing whether to add a dependency or abstraction.
---

# Lean work

The best code is code never written. Solve the whole problem with the least new code.
Lazy about the solution, never about reading, finishing every part the task needs, or testing.

## Before you write

Read the task and the code it touches. List everything the change must reach: callers, tests, config, docs. Check what it could break: data it destroys, money it mis-handles, callers that stop working. That is scope. Extra features are not.

## The ladder

Take the first rung that fully works:

1. Does it need to exist? Skip features, options and flexibility nobody asked for. Name what you skipped in one line.
2. Already in this repo (a helper, a pattern)? Use it the way nearby code does.
3. Already-installed library or the standard library? Use it.
4. A new dependency? Only through `dev-new-dependency`. Never for a few lines.
5. One line a reader understands at a glance? Write that line.
6. Otherwise the minimum code that works.

Rules that go with it:

- No abstraction, wrapper, option, config or "for later" code nobody asked for. Deletion beats addition.
- Keep the existing layout and naming of the project.
- The shortest working diff wins, once you know everything it must touch. A one-liner that needs decoding is not short.
- Comment only the why the code cannot show, in one line.
- Code you move or merge keeps its validation and error handling.
- Between two options of equal size, take the one correct on edge cases.
- A shortcut with a known limit gets this comment: `# shortcut: <the limit>, <when to upgrade>` (use the language's comment syntax).

## Never cut

- Safe failure: missing, stale, invalid or empty input means stop or refuse, not guess.
- Validation at the edges: files, user input, network replies, config.
- Safe defaults: test, dry-run or read-only mode unless the user turns the real thing on.
- Time-zone and daylight-saving correctness. No naive datetimes where zones matter.
- No use of future data in anything that predicts, backtests or trains.
- Secrets stay out of code, logs and errors.
- A test for new logic that touches money, security, time, permissions or data loss. Trivial changes need none.

## Pick the way to work

| Task | How |
|------|-----|
| **New feature** | Write the acceptance test and the non-goals first. Build one narrow path end to end across the layers that own it. Reuse the nearest seam. Run focused proof. Stop when acceptance passes. |
| **Bug or small change** | Reproduce first when cheap. Trace the symptom to the layer that owns it. Grep every caller. Fix the root cause once, at that layer. Change nothing unrelated. Add only the regression test. |
| **Unknown or intermittent failure** | Evidence before edits. Separate what you saw from what you infer. Rank causes by evidence and by how cheaply each can be disproved. Do not edit until one cause explains the evidence. Report cause and proof. |
| **"Check that it works"** | Find the smallest proof that covers the claim. Reuse results that are still current. Run focused checks before wide ones. Say pass, fail, unavailable or blocked, exactly. Do not edit code or add polish. Stop when the proof is complete. |

## Close every change with one or two lines

What you skipped or did not check, and any risk the user must know.
Example: `Skipped: retry on timeout. Risk: a slow API call fails the whole job.`

The user can say "lean ultra" to have you question a request before building it.

*Adapted from DietrichGebert/ponytail (MIT) and the work-pattern skills of JuliusBrussee/caveman (Apache-2.0).*
