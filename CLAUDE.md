# CLAUDE.md

Working context for Claude in this repository.

## What this is

A reference implementation of a secure, retrieval-grounded LLM assistant in
Slack, using MEDDPICC deal-qualification coaching as the worked example. All
content is synthetic. The security layer around the model is the substance of
the project; the coaching domain is the vehicle.

Current state: repository scaffold and synthetic content pack only. The engine,
security gateway, and eval harness are not built yet.

## How we work

- Test-first. Write the failing test, then the code to pass it. Do not scaffold
  module bodies ahead of the tests that require them.
- Evals accompany each step; behaviour is measured per phase, not asserted once.
- Keep to the phase in hand; do not build later phases early.
- British English throughout. Short paragraphs; semicolons rather than em dashes;
  a dry, mechanism-first register.
- James runs all code and owns all git operations. Stage files for him to place;
  do not commit.
- Conventional Commits, with `Refs JAM-NNN` in the body; `Closes JAM-NNN` only in
  a PR description.

## Tracking

Linear, team James, issue prefix JAM. Parent epic: JAM-231. Phase issues hang off
it (content pack, foundations, engine, gateway, eval harness). Confirm state
strings against Linear rather than assuming.

## Architecture (target)

Slack Bolt receives a slash command. A deterministic security gateway handles the
request before and after the model: verify the Slack signature, redact PII, apply
RBAC, screen for prompt injection, dispatch to the engine, then audit the outcome.
The engine assembles a prompt, retrieves from a Bedrock Knowledge Base, calls
Claude on Bedrock, and returns a structured MEDDPICC assessment. The model sits
behind the gateway; it is never the first or last thing to touch a request.

None of this is implemented yet; it is the shape the tests will build toward.

## Content and the ingestion boundary

The content pack lives under `content/` and is contracted in `content/schema.md`.
Three subtrees: `kb/` (retrieval corpus), `eval/` (transcripts and ground truth),
`fixtures/` (security fixtures).

Hard rule for the ingestion and IAM step, held for later: only `content/kb/` is
synced to S3, and the ingestion role's S3 read scope is pinned to that prefix.
`eval/` and `fixtures/` must never reach the bucket; otherwise the evaluation
ground truth leaks and the injection fixtures become a self-inflicted retrieval
attack (schema.md section 5).

## Stack and commands

Python 3.13, uv, Slack Bolt, AWS Bedrock and Knowledge Bases, S3. Tooling: ruff,
pytest, GitHub Actions.

```
make install   # uv sync --group dev
make test      # pytest
make lint      # ruff check + format check
make fmt       # ruff autofix + format
```

## Repository structure

```
src/se_coach/   application package (currently a bare marker; grows test-first)
tests/          test suite
content/        synthetic content pack
.github/        CI and repo config
```

## Environment

AWS region eu-west-1; Bedrock for inference and retrieval. Secrets come from
`.env` locally (gitignored) and from the host or CI environment in deployment;
see `.env.example`. This repository is public: no real account identifiers,
customer names, or employer references in committed files. Content is synthetic
by design.

## Working mode (this repo)

Environment: macOS (Apple Silicon), VSCode/Cursor, `.py` files and notebooks.

Review lens: Python is a newer skill, so flag non-Pythonic patterns and explain
why the better approach is better; AWS and infrastructure are familiar ground.

Process and cadence (test-first, evals per step, branch/PR rules, agent gates) live
in `docs/process.md`.
