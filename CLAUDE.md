# CLAUDE.md

Working context for Claude in this repository.

## What this is

A reference implementation of a secure, retrieval-grounded LLM assistant in
Slack, using SE coaching — MEDDPICC deal qualification, objection handling,
competitive positioning, demo planning — as the worked example. All content is
synthetic. The security layer around the model is the substance of the project;
the coaching domain is the vehicle.

Current state: built and deployed. Infrastructure, security gateway, engine,
retrieval skills, and the graded eval harness are in place and exercised by CI.
Work now is refinement — rubric calibration, eval hygiene, and the write-up —
rather than new phases.

## How we work

- Test-first. Write the failing test, then the code to pass it. Do not scaffold
  module bodies ahead of the tests that require them.
- Evals accompany each change; behaviour is measured, not asserted once.
- British English throughout. Short paragraphs; semicolons rather than em dashes;
  a dry, mechanism-first register.
- Comments carry the reasoning, not the restatement. A comment that says what the
  next line does is noise; one that says why it is that way, or what broke when it
  was not, is the reason the file is readable in six months.
- James runs all code and owns all git operations. Stage files for him to place;
  do not commit, and do not write into the working tree unless he asks for that
  specific file.
- Conventional Commits, with `Refs JAM-NNN` in the body; `Closes JAM-NNN` only in
  a PR description. Close Linear issues after the push, not before — closing first
  lets the integration reopen them.

## Tracking

Linear, team James, issue prefix JAM. Parent epic: JAM-231. Confirm state strings
against Linear rather than assuming.

## Architecture

Slack sends an app mention to API Gateway. The receiver Lambda verifies the
signature, acknowledges within Slack's three-second budget, adds an eyes
reaction, and invokes the worker asynchronously. The worker walks the security
gateway and, only if the request clears, runs the engine and resolves the eyes
to a terminal reaction with a reply in-thread.

The engine assembles a system prompt, retrieves from a Bedrock Knowledge Base
where the skill calls for it, calls Claude on Bedrock, and returns a reply plus
the reaction that describes its outcome. The model sits behind the gateway; it
is never the first or the last thing to touch a request.

Four skills, classified from natural language rather than slash commands:

| Skill       | Retrieval | Notes                                          |
|-------------|-----------|------------------------------------------------|
| qualify     | no        | MEDDPICC assessment against a transcript       |
| objection   | yes       | objection handling from the corpus             |
| position    | yes       | competitive positioning                        |
| demo_plan   | yes       | demo planning                                  |

Failure is contracted in three cases. If the worker throws, a try/finally still
resolves the reaction. If the reply post fails, it retries with backoff and then
logs honestly. If the worker never starts at all, nothing in it can apologise —
so Lambda's on-failure destination routes the abandoned invocation to SQS, and
the reaper replies instead.

## The security gateway

`src/se_coach/gateway/` — the differentiator, and where effort belongs. The
retrieval layer is deliberately managed (Bedrock Knowledge Bases) so that it is
not where the interesting work goes.

Inbound pipeline: redact → injection screen → classify → RBAC. Retrieved chunks
pass a separate context screen before reaching the prompt, because the indirect
vector is a different attack from the direct one. Replies pass the redactor on
the way out.

Two structural rules, both from the start rather than retrofitted: the
system/user prompt split is a security boundary, not a formatting choice, and
retrieved text is never trusted as instruction.

## Content and the ingestion boundary

`content/`, contracted in `content/schema.md`. Four subtrees:

- `kb/` — the retrieval corpus, and the only thing synced to S3
- `policy/` — the MEDDPICC rubric, injected as a system prompt
- `eval/` — transcripts and scenarios with their ground truth
- `fixtures/` — security fixtures

Hard rule: only `content/kb/` reaches the bucket, and the ingestion role's S3
read scope is pinned to that prefix. `policy/`, `eval/` and `fixtures/` must
never be ingested — otherwise the rubric becomes retrievable content rather
than policy, the evaluation ground truth leaks, and the injection fixtures
become a self-inflicted retrieval attack (schema.md section 5).

`evals/boundary.py` demonstrates the rule against the live KB and fails loudly
the day someone widens the prefix and re-syncs. It is guarded by a positive
control, because an absence test with no presence test passes vacuously against
an empty index.

## Evals

`evals/`, entry point `evals/run.py`.

```
uv run python -m evals.run                    offline pre-flight only (CI gate)
uv run python -m evals.run --graded           pre-flight, then the model-calling layers
  ... --only answer-quality                   one section; comma-separated for several
  ... --models id1,id2                        grade several models on the same inputs
  ... --skill objection|position|demo_plan    which scenario set answer quality runs
  ... --fresh                                 ignore the checkpoint caches
```

The pre-flight hard-stops the graded tiers: grading against malformed ground
truth produces numbers that look like results.

Long runs are checkpointed per item as they land, so an interrupted run resumes
rather than restarts. The cache keys on the model, the judges, and a fingerprint
of what the judges were asked — their prompts, their token budget, and the
marking scheme. Anything else and a cached verdict replays under a configuration
that never produced it, which yields a scorecard that is wrong rather than
absent. That has happened twice; both are fixed and both are tested.

Judged rates are judge-dependent. Compare models under the same judge and trust
deltas, not levels. Thresholds are collapse detectors, not quality certificates,
and are recorded in each scorecard so old results stay interpretable when they
move.

## Stack and commands

Python 3.13, uv, AWS Bedrock and Knowledge Bases, S3, Lambda, API Gateway,
Terraform. Tooling: ruff, pytest, GitHub Actions.

```
make install   # uv sync --group dev
make test      # pytest
make lint      # ruff check + format check
make fmt       # ruff autofix + format
```

pytest collects `tests/test_*.py` only. An assertion written anywhere else in
`tests/` never runs, and looks exactly like one that does.

## Repository structure

```
src/se_coach/       the library: engine, gateway/, model and retrieval seams,
                    meddpicc schema, qualify parsing
src/receiver/       receiver Lambda — verify, ack, react, invoke
src/worker/         worker Lambda — gateway, engine, resolve
src/reaper/         DLQ consumer for invocations that never ran
evals/              eval harness; run.py is the entry point
tests/              test suite; fakes.py is apparatus, not tests
content/            synthetic content pack (see the boundary rule above)
infra/              Terraform; S3 backend, CI-owned delivery
scripts/            build_lambda.sh — zip-plus-layer packaging, no containers
docs/               process.md, and eval scorecards under docs/evals/
```

`repo_layout.md` carries the fuller file-by-file account.

## Infrastructure

Terraform under `infra/`, S3 backend, applied by CI rather than locally — no
tfvars, no local-apply dependency. Lambda packaging is zip-plus-layer; there are
no containers, and that is a KISS decision rather than an oversight.

Values seeded outside Terraform use the shell-parameter pattern with
`ignore_changes`, so the resource is owned without its contents being fought
over.

## Environment

AWS region eu-west-1; Bedrock for inference and retrieval. Secrets come from
`.env` locally (gitignored) and from Secrets Manager or SSM in deployment; see
`.env.example`.

Treat everything committed here as publishable: no real account identifiers,
customer names, or employer references. Content is synthetic by design — Corvus
AI is the fictional vendor, with four fictional customers and three fictional
competitors.

When giving James a command to run, give the bare command. He handles his own
credentials, profile and region; an `export AWS_PROFILE=...` line in front of it
is noise at best and wrong at worst.

## Working mode (this repo)

Environment: macOS (Apple Silicon), VSCode/Cursor, `.py` files and notebooks.

Review lens: Python is a newer skill, so flag non-Pythonic patterns and explain
why the better approach is better; AWS and infrastructure are familiar ground.

Coach-first by default — James writes the code, Claude guides — with standing
exceptions where Claude writes directly: Terraform and CI workflows, the
security gateway, the engine, the eval layer, and the model, retrieval and parse
seams.

Settle design decisions before building. Mid-build forks are the expensive kind
of churn, and this project has paid for that lesson already.

Process and cadence (branch/PR rules, agent gates) live in `docs/process.md`.
