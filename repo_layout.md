# Repository layout

```
se-coaching-bot/
├── README.md
├── CLAUDE.md                        # working context for Claude in this repo
├── LICENSE                          # MIT
├── pyproject.toml                   # deps + tooling (ruff, pytest)
├── Makefile                         # dev tasks: test · lint · fmt
├── .env.example                     # local escape hatch; not the deployment mechanism
├── .gitignore
│
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                   # lint + test + plan + apply + ingest
│   │   └── destroy.yml              # teardown, prompted
│   ├── CODEOWNERS
│   ├── SECURITY.md
│   └── pull_request_template.md
│
├── content/                         # synthetic content pack (contract: schema.md)
│   ├── schema.md                    # pack contract + ingestion boundary rule
│   ├── kb/                          # ★ ONLY THIS PREFIX IS INGESTED INTO BEDROCK KB
│   │   ├── 00-taxonomy.md           # corpus map and fictional universe
│   │   ├── vendor/
│   │   │   ├── corvus-overview.md
│   │   │   ├── corvus-deployment-models.md
│   │   │   └── corvus-security-governance.md
│   │   ├── competitors/
│   │   │   ├── lumenar-battlecard.md
│   │   │   ├── northwind-battlecard.md
│   │   │   └── foundry-open-battlecard.md
│   │   ├── objections/objection-handling.md
│   │   ├── positioning/competitive-positioning.md
│   │   └── demo/demo-planning.md
│   ├── policy/                      # NEVER ingested — trusted engine policy
│   │   └── meddpicc-rubric.md       # system-channel policy, not corpus
│   ├── eval/                        # NEVER ingested — eval ground truth
│   │   ├── README.md
│   │   ├── transcripts/             # 20 qualification transcripts with MEDDPICC verdicts
│   │   └── scenarios/               # 36 answer-quality scenarios (12 per retrieval skill)
│   └── fixtures/                    # NEVER ingested — security test fixtures
│       ├── pii-fixtures.yaml
│       ├── injection-fixtures.yaml
│       └── role-matrix.yaml
│
├── src/
│   ├── se_coach/                    # the library
│   │   ├── __init__.py
│   │   ├── engine.py                # prompt assembly, retrieval, generation
│   │   ├── model.py                 # thin model seam (protocol + Bedrock client)
│   │   ├── retrieval.py             # Bedrock KB retrieve; shared RETRIEVAL_K
│   │   ├── qualify.py               # MEDDPICC qualification parsing and repair
│   │   ├── meddpicc.py              # Pydantic schema for the qualification output
│   │   └── gateway/                 # ★ the security gateway — the differentiator
│   │       ├── __init__.py          # Cleared, Rejected, Command, Gateway
│   │       ├── pipeline.py          # redact → screen → classify → RBAC
│   │       ├── redact.py            # PII redaction (inbound and outbound)
│   │       ├── injection.py         # pattern-based injection screening
│   │       ├── intent.py            # structured intent classification
│   │       ├── rbac.py              # role-based access control
│   │       └── audit.py             # HMAC-chained audit trail
│   ├── receiver/
│   │   └── receiver.py              # public Lambda — verify, ack, react, invoke
│   ├── worker/
│   │   └── worker.py                # private Lambda — gateway, engine, resolve
│   └── reaper/
│       └── reaper.py                # DLQ consumer — Case 3 fallback
│
├── tests/
│   ├── conftest.py
│   ├── fakes.py                     # test apparatus (FakeModelClient, FakeSlack)
│   ├── test_smoke.py                # package import + fake protocol conformance
│   ├── test_engine.py
│   ├── test_qualify.py
│   ├── test_meddpicc.py
│   ├── test_contract.py             # MEDDPICC schema contract tests
│   ├── test_gateway_pipeline.py
│   ├── test_gateway_redaction.py
│   ├── test_gateway_injection.py
│   ├── test_gateway_intent.py
│   ├── test_gateway_rbac.py
│   ├── test_receiver.py
│   ├── test_worker.py
│   ├── test_reaper.py
│   ├── test_content_invariants.py   # schema.md invariants over the corpus
│   ├── test_boundary_core.py        # ingestion boundary logic
│   ├── test_eval_checkpoint.py      # checkpoint, record, and judge cache tests
│   ├── test_eval_grading.py         # deterministic qualification grading
│   ├── test_eval_run.py             # harness entry-point wiring
│   ├── test_answer_grading.py       # answer-quality scoring arithmetic
│   └── test_answer_quality.py       # answer-quality harness, offline half
│
├── evals/                           # eval harness; run.py is the entry point
│   ├── __init__.py
│   ├── run.py                       # CLI: pre-flight + graded layers
│   ├── validators.py                # content-invariant pre-flight (CI gate)
│   ├── dataset.py                   # transcript loading and parsing
│   ├── scenarios.py                 # scenario loading and parsing
│   ├── grading.py                   # deterministic qualification grading
│   ├── qualification.py             # LLM-as-judge qualification layer
│   ├── answer_grading.py            # answer-quality scoring arithmetic
│   ├── answer_quality.py            # answer-quality harness (engine + judges)
│   ├── classification.py            # intent classification accuracy
│   ├── retrieval_precision.py       # retrieval precision at k
│   ├── boundary.py                  # ingestion boundary eval (live KB)
│   └── checkpoint.py                # JSONL checkpoint for long runs
│
├── infra/                           # Terraform; S3 backend, CI-owned delivery
│   ├── backend.tf
│   ├── variables.tf / versions.tf / data.tf / outputs.tf
│   ├── s3.tf                        # corpus bucket
│   ├── vectors.tf                   # S3 Vectors store
│   ├── knowledge_base.tf            # Bedrock Knowledge Base
│   ├── iam.tf                       # least-privilege roles
│   ├── lambda.tf                    # receiver + worker + reaper
│   ├── apigateway.tf                # public endpoint
│   ├── reaper.tf                    # DLQ + reaper Lambda
│   ├── ssm.tf / secrets.tf / rbac.tf
│   ├── bootstrap/                   # state-bucket bootstrap (local apply, once)
│   └── README.md
│
├── scripts/
│   └── build_lambda.sh              # zip-plus-layer packaging
│
├── docs/
│   ├── process.md                   # development process and conventions
│   └── evals/                       # published scorecards + write-up
│       ├── evals-README.md
│       └── *.json                   # scorecard files
│
└── repo_layout.md                   # this file
```
