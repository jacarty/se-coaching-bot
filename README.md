# SE Coaching Bot

This is a reference implementation of a secure, retrieval-grounded LLM assistant
delivered into Slack. I'm using MEDDPICC deal-qualification coaching for sales
engineers as the worked example, with entirely synthetic content. The point of
the project is not the coaching; it is the security layer around the model.

## Status

Early. I have the repository scaffold and the synthetic content pack in place.
The engine (Slack plus Bedrock plus Knowledge Base retrieval), the security
gateway, and the eval harness follow in later phases. Work is tracked in Linear
under the JAM project (epic JAM-231).

## Approach

Test-first, with evaluations at each step. The deterministic core is unit-tested
directly; the model seam is contract-tested; behaviour is measured by evals per
phase rather than asserted once. Code arrives when a test calls for it, so the
package grows deliberately rather than being stubbed ahead of need.

## Stack

Python 3.13 with uv; Slack Bolt; AWS Bedrock and Bedrock Knowledge Bases over S3.
Tooling is ruff and pytest, with GitHub Actions for CI (lint, tests, secret
scanning).

## Getting started

```
uv sync --group dev      # install
cp .env.example .env      # then fill in real values (never commit .env)
make test                 # pytest
make lint                 # ruff check + format check
```

## Layout

```
src/se_coach/       application package (grows test-first)
tests/              test suite
content/            synthetic content pack (contract: content/schema.md)
  kb/               knowledge base corpus (the only subtree ingested to S3)
  eval/             transcripts and ground truth for evaluation
  fixtures/         security fixtures (injection, PII, role matrix)
.github/workflows/  CI
```

Only `content/kb/` is ingested to S3 for retrieval; `eval/` and `fixtures/` are
deliberately kept out, so the evaluation ground truth and the security fixtures
never enter the retrieval path.

## Licence

MIT.