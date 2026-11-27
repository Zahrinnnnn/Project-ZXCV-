---
name: dev-new-dependency
description: Checklist before adding any package, library, paid service, external API, data feed or account to any project. Use whenever a task would add a requirement, SDK, API key or cloud service.
---

# Adding a package or service

Every new dependency is a cost, a security risk and one more thing that can break. Add as little as possible.

## Before adding a package

- Is it needed? Could ten lines of our own code, the standard library or an already-installed package do it?
- Is it maintained: a release in the last year, issues answered?
- Does it support the language and runtime versions and operating systems the project runs on?
- Does the licence allow the project's use (commercial, if it is commercial)?
- Is it light? Avoid a heavy package for a small job.
- Does it pull in many sub-dependencies, or run install scripts? Check what it brings.
- Pin it with a minimum or exact version in the project's dependency file.

## Before adding a paid service, API or data feed

Tell the user, in plain words:

1. What it does for the project and why the current stack cannot.
2. Free tier and price after it, read from the vendor's page today, with the link. If not found, say "unknown". Never guess.
3. What happens when the free tier runs out (blocked, billed, or degraded).
4. Whether it needs a card, and whether it keeps or uses our data.
5. A free alternative, if there is one.
6. What the project does when it is down. It must fail safe, not guess.

Wait for a yes before adding it. Then record it in the project notes (dependencies and decisions log).

## Where keys go

- Environment file or secrets store only. Never in the repo, code, logs or error text.
- Add the new variable name (not the value) to the example env file and to the `README`.
- Use read-only or limited-scope keys where the provider allows it.
- Put each outside provider behind one small wrapper in the project, so it can be swapped.

## Also check

- Does it send usage data or prompts to a third party by default? Say so before adding it.
- Does it change files outside the project or auto-update itself? Prefer tools that do not.
