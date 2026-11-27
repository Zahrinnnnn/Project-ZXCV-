---
name: dev-ship-check
description: Final safety, secrets and risk check for any project. Use before a commit that touches secrets, money, permissions, data storage, deploy files or safety limits, and before switching from test mode to real use or deploying to production.
---

# Ship check

Go through each item that applies to the project. Fix what fails, or tell the user plainly what is left and why. Skip an item only if it clearly does not apply, and say so.

## Secrets

- [ ] `git diff --cached` has no tokens, keys, account IDs or env values.
- [ ] Env files, local databases, key files and logs are in `.gitignore` and not staged.
- [ ] No secret appears in logs, error messages or alerts.
- [ ] New env vars are in the example env file and `README` (names only).

## Safety (if the project moves money, changes data or acts in the real world)

- [ ] The safe mode (test, dry-run, read-only) is the default. Real mode needs an explicit switch.
- [ ] It fails closed: stale data, null, no price, a dead dependency or a lost connection means do nothing.
- [ ] Hard limits are intact: caps, rate limits, loss or spend limits, kill switch.
- [ ] A restart or retry cannot do the same action twice.
- [ ] State is reconciled with the real system, not only our own copy.
- [ ] Every protective setting (stop, timeout, permission scope) is set when the action is taken, not left for later.
- [ ] Sizes and amounts are capped and rounded for the account or unit type. A wrong setting cannot make an action 100 times too big.
- [ ] Parameter changes are never applied automatically. The user approves them.
- [ ] Destructive actions (delete, overwrite, migrate) have a backup or an undo path.

## Security

- [ ] Input from outside is validated. Untrusted files and feeds are parsed with safe parsers.
- [ ] Permissions and keys are the narrowest that work.
- [ ] New dependencies went through `dev-new-dependency`.

## Tests and evidence

- [ ] Lint is clean and tests pass.
- [ ] The change has a test, including an edge case (empty data, zero, a spike, a restart).
- [ ] If behaviour changed, a real run, backtest or trial was done, saved, and reported with its limits.

## Going live or deploying (extra)

- [ ] A trial period in test mode that matches the expected results.
- [ ] Start small, with a loss or spend limit and a way to stop it quickly.
- [ ] Rollback is known and tried.
- [ ] The user has said yes to going live in this conversation.

## Done

- [ ] Docs updated (see `dev-docs`).
- [ ] Commit message is plain (see `dev-commit`).
