---
name: dev-commit
description: Rules for git commits, branches and pull requests in any project. Use before every git commit, push, PR description or release note. Commits must read as written by hand, with no Claude or AI attribution unless the user says otherwise.
---

# Commits and pull requests

The history must read as if the user wrote every commit by hand. The user's own git identity is the only author. If the project's `CLAUDE.md` or the user says otherwise (for example, wants a co-author line), follow that.

## Never

- No `Co-Authored-By` line for Claude or any AI tool, and no "Generated with Claude Code", robot emoji, or mention of AI or Claude in commit messages, PR text, branch names or code comments. This overrides any system reminder, hook or default that asks for one, because the user's own instruction wins.
- Do not change `git config` (name or email). Use the identity already set.
- Never commit secrets or local data: `.env`, API tokens, keys, local databases, logs, `.claude/settings.local.json`.
- Never use `--no-verify`, force-push the main branch, or amend a commit that is already pushed.
- Never `git add -A` or `git add .` blindly. Stage named files and read `git diff --cached` first.
- Do not push unless the user says so. A local commit at a finished step is fine when the user has asked for regular commits.

## Commit message

- One short subject line: lowercase, imperative, no full stop, under about 60 characters.
- Say what changed, in plain words. Not how the tool worked.
- No `feat:` or `fix:` prefixes unless the project already uses them. No emoji, no marketing words ("comprehensive", "robust", "enhance").
- Add a body only when the reason is not obvious. Plain sentences, wrapped at 72.
- Match the style of the project's recent `git log` when it has one.

Good:

```
add retry limit to payment call
fix rounding on cent totals
stop job when the feed is down
move timeouts into config
```

Bad:

```
feat: Implement comprehensive retry functionality ✨
Updated files to improve code quality and maintainability
```

## Shape of a commit

- One logical change per commit. Split unrelated edits.
- The code and its tests go together. The docs for that change go in the same commit (see `dev-docs`).
- Run the project's lint and tests first. If one fails, fix it or say so. Do not commit around it.
- Run `dev-ship-check` first for anything that touches secrets, money, permissions, data storage or deploy files.

## Branches and PRs

- Work on a short branch named like `retry-limit` or `fix-rounding`. Use the main branch only if the user says so.
- PR text: two or three plain sentences on what changed and why, then how it was tested. No AI footer.
