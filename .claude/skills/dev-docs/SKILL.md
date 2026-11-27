---
name: dev-docs
description: Keep a project's docs in step with the work. Use at the end of every milestone or task that changes code, rules, setup, parameters or experiment results, before reporting it done or committing.
---

# Update the docs at every milestone

A milestone is not done until the docs say so. Update them in the same change, before reporting it finished and before the commit.

First find the project's docs: `CLAUDE.md`, `README`, a plan or roadmap, a changelog, a results or decisions folder. Update what exists. Do not invent new doc files unless the user asks or a result needs a home.

## Which doc to update

| What happened | Update |
| --- | --- |
| A plan step started, finished, or changed order | The plan or roadmap: tick the box, change the status, add the date |
| A rule, command, config value, file layout or design decision changed | The project notes (`CLAUDE.md` or equivalent): this is the source of truth. Add a decisions-log line with the reason |
| Setup changed: new env var, install step, how to run, how to deploy | `README` |
| An experiment, benchmark, backtest or live check finished | A dated file in the results folder (format below) |
| A tunable number changed | The config file (with its note) and the decisions log |
| Scope changed | The plan and the project notes. Tell the user before changing scope |

## How to write it

- Plain, short sentences. Say what is true now.
- Date every result and decision (YYYY-MM-DD).
- Facts only. If something was not tested, write "not tested". If a number came from an unverified run, say so.
- Edit the existing line rather than adding a second, conflicting one. Docs must not contradict each other or the code.
- Do not copy numbers by hand into several docs. Point to the config file as the source.
- Remove what is no longer true. Stale docs are worse than none.

## Result file format

```
# <what was run>  (YYYY-MM-DD)

Settings: the parameters and options used.
Data or input: source, size, date range.
Costs or limits assumed: anything that changes how to read the numbers.
Results: counts, averages, ranges, error bars.
Reading: what this does and does not prove. Sample size and whether it was checked on unseen data.
Next step: one line.
```

## Check before finishing

- The plan shows the true state of every step.
- The project notes match the code (files, commands, config).
- The `README` setup steps still work from a fresh clone.
