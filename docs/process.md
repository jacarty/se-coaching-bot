# Development Process

> Process rules for this repository. Read alongside `CLAUDE.md` (architecture
> context) and the relevant Linear issue (under epic JAM-231) before starting
> work.

## Method: test-first, evals per step

This project is built test-first, and every phase ships with evals.

**Test-first.** Write the failing test, watch it fail for the right reason, then
write the minimum code to pass it, then refactor. This applies to the
deterministic core and to handler logic. The model seam is contract-tested
against its output schema rather than asserted on exact wording. Do not scaffold
module bodies ahead of the tests that require them; code arrives when a test
calls for it.

**Evals per step.** Each phase defines evals that measure behaviour, not just
the presence of tests. They run in CI as a non-blocking pre-flight; the graded
layers run on demand and produce scorecards in `docs/evals/`. A phase is not
accepted until its evals have run and been reviewed. This is separate from the
pytest gate: pytest proves the code is correct; evals show whether the assistant
behaves.

## Branch and PR cadence

- One branch per feature or sub-task.
- One PR per branch, merged to `main`, branch deleted on merge.
- **Docs-only changes** (process doc, README, CLAUDE.md) commit directly to
  `main`. Don't open PRs for doc-only changes.

## Issue tracking — Linear

Every feature PR corresponds to one or more tracked issues. Closing the loop is
part of the PR lifecycle:

1. **When opening the PR** — reference the issue(s) in the PR body with
   `Closes JAM-NNN`. Use `Closes` only in the PR description; use
   `Refs JAM-NNN` in commit bodies. This gives reviewers scope context and
   enables auto-linking.
2. **When the PR merges** — move the corresponding issue(s) to **Done** in the
   same working session. Do not defer this; stale "In Progress" issues make the
   board lie.
3. **If the PR only partially addresses an issue** — leave the issue open, add a
   comment describing what shipped vs what remains, and link the PR.

If no issue exists for the work, create one before opening the PR so the board
reflects reality.

### Closing in Linear vs closing via GitHub

Close Linear issues **after** the push, not before. Closing in Linear before
pushing causes the GitHub integration to reopen the issue when it sees the
`Closes JAM-NNN` reference.

## Commit conventions

Conventional Commits format. `Refs JAM-NNN` in the commit body;
`Closes JAM-NNN` only in a PR description. One atomic fold preferred for larger
branches; two-commit-fold acceptable for small fixes.

## Self-check before every commit

1. `git status` — verify only intended files are staged.
2. `git diff --cached --name-only` — scan the list. If anything looks
   unrelated, unstage it.
3. **No secrets staged** — confirm no `.env`, keys, or credentials are in the
   diff.
4. Run lint and tests locally before pushing.

## Pre-PR review

For PRs touching core business logic, security paths, or IaC: review the diff
before opening. For trivial changes (≤ 50 net lines, ≤ 2 files, no
security/IaC), straight to commit.

## When to update documentation

After each phase closes: refresh `CLAUDE.md` to reflect the post-phase state,
update the README if results or architecture changed, and update `repo_layout.md`
if the tree changed. Commit directly to `main`.

## Updating this document

This file is a living process doc. When a rule doesn't fit the work, update the
rule and commit the change with a short justification in the commit message.
Don't accumulate stale rules.
