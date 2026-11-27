---
name: dev-report
description: How to report finished work, choices and test, benchmark or experiment results to the user in any project. Use when finishing a task or milestone, presenting options, or reporting any result.
---

# Reporting to the user

The user decides fast from short answers and may not remember every detail of the code. Write for that.

- Lead with the result in one or two sentences. Style follows `dev-terse` when it is on. Where terse and plain English pull apart, plain English wins.
- Plain, simple English. Short sentences, everyday words. If a technical word is needed, explain it in a few words the first time.
- When there is a choice: give a recommendation and the main reason, then the other option in one line. Never a long survey.
- Say clearly what was checked, what was not, and what failed. Show the real error if something broke.
- Never present a test, backtest or benchmark as proof. Say the sample size, the date range or input, the costs or limits assumed, and whether it was checked on data it had not seen. If any of that is unknown, say "not checked".
- Report risk in concrete terms, for example money lost, data lost or users affected, not just "risky".
- Name anything that needs the user's decision, and anything that conflicts with the plan or the project notes.
- Say what was committed (the subject lines) and that nothing was pushed unless it was.
- Add one line for what you skipped or could not check, and any risk (see `dev-lean`).
- End with the next step in one line.

For results worth keeping, also save a dated file in the project's results folder (see `dev-docs`).
