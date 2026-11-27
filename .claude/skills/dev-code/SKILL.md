---
name: dev-code
description: How to write code so it is simple, human-readable, efficient and safe. Use whenever writing or changing code in any project, together with dev-lean. Project rules in CLAUDE.md or README win over this file.
---

# Writing code

Write the plainest code that is correct. A careful human should be able to read any file once and understand it. Quality first, then efficiency, and neither is a reason to be clever.

First read the project's own rules (`CLAUDE.md`, `README`, lint config) and match its style, layout and tools. Where they differ from this file, the project wins.

## Readable

- Name things for what they mean in the domain. Never `data2`, `tmp`, `handle_stuff`.
- Small functions that do one thing. If a function needs a comment to explain its steps, split it.
- Keep a file under about 300 lines. If it grows past that, it is probably doing two jobs.
- Comments explain why only: a quirk, a number with a source, a rule that is not obvious. No comment that repeats the line below it, no banner comments.
- Use type hints or the language's equivalent on public functions when the project does.
- Put tunable numbers in one config or constants place with a short note on where each came from. No magic numbers inside functions.
- Run the project's linter and formatter and fix what they find.

## Simple

The build ladder, what never to cut, and how to approach a feature, a bug or an unknown failure are in `dev-lean`. Follow it.

- No abstraction, base class, plugin system or config option until there is a second real use.
- Prefer what the project already uses over a new dependency. See `dev-new-dependency`.
- Plain functions and small data objects. Avoid deep class trees.
- Delete dead code. Do not comment it out. Git remembers.
- One source of truth for each fact. Docs point at config instead of copying a number.

## Efficient

- Use the vectorised or bulk form of the library (array, dataframe, SQL set operations) over a loop when it does the job.
- Compute once, cache what does not change, and skip work when nothing changed.
- Never block an event loop. Run heavy work only after cheap checks pass.
- Run cheap checks first and bail out early.
- Fetch only the data needed. Batch writes inside one transaction. Keep queries indexed and small.
- Measure before optimising anything non-obvious.

## Safe (money, data, security, real-world actions)

- Keep decision logic pure where you can: data in, result out. No network, database or clock reads inside it. Pass the time in. This makes it testable.
- Fail closed. Missing, stale or invalid data, or an unreachable service, means do nothing, not guess.
- Every network call has a timeout, a retry limit and a clear failure path. Never retry a non-repeatable action (an order, a payment, an email) blindly. Check the real state first so it cannot happen twice.
- The external system is the source of truth for its own state. Reconcile against it. Do not trust only our copy.
- Dry-run, test or paper mode is the default. The real thing is switched on on purpose, never by a code default.
- Hard limits are plain if/else with no override path inside the code they guard.
- Secrets come from the environment or a secrets store. Never in code, logs or error messages.
- Never swallow an error silently. Handle it where something useful can be done. Otherwise log it with context and alert.

## Tests

- Every rule, limit and calculation that matters has a test. New logic gets its test in the same change.
- Prefer real, small fixtures (a temporary database file) over mocks. Never touch a real production service in tests.
- Test the edges: empty data, null, zero, a spike, a restart in the middle of an operation.

## Before saying it is done

- Lint is clean and tests pass (use the project's commands).
- A real run was done if behaviour changed. Say what was and was not run.
- Docs updated (see `dev-docs`).
