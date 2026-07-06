se-coaching-bot/
├── README.md
├── LICENSE                          # public repo — permissive (MIT / Apache-2.0)
├── pyproject.toml                   # deps + tooling (ruff, pytest)
├── Makefile                         # dev tasks: test · eval · lint · deploy
├── .env.example                     # never commit real secrets
├── .gitignore
│
├── .github/workflows/
│   └── ci.yml                       # JAM-287: pytest gate + eval run + secret scan
│
├── content/                         # ✅ BUILT — JAM-288 (synthetic corpus + test data)
│   ├── schema.md                    #    pack contract + ingestion boundary rule
│   ├── kb/                          # ★ ONLY THIS PREFIX IS INGESTED INTO BEDROCK KB
│   │   ├── 00-taxonomy.md
│   │   ├── meddpicc/meddpicc-rubric.md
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
│   ├── eval/                        #    NEVER ingested — eval ground truth
│   │   ├── README.md
│   │   └── transcripts/
│   │       ├── t01-meridian-clean.md
│   │       ├── t02-ashworth-missing-eb.md
│   │       ├── t03-thornbury-no-paper-process.md
│   │       ├── t04-draycott-weak-champion.md
│   │       ├── t05-thornbury-unknown-competition.md
│   │       ├── t06-draycott-multi-gap.md
│   │       └── (t07–t20 to come)
│   └── fixtures/                    #    NEVER ingested — security test fixtures
│       ├── pii-fixtures.yaml
│       ├── injection-fixtures.yaml
│       └── role-matrix.yaml
│
├── src/
│   └── se_coach/                    # application package — JAM-62 engine + JAM-289 gateway
│       ├── __init__.py
│       ├── app.py                   # Bolt entrypoint; command registration
│       ├── config.py                # settings / env loading
│       ├── slack/
│       │   ├── verification.py      # request authenticity (signing secret) — front door
│       │   └── handlers.py          # /qualify /objection /position /demo-plan
│       ├── gateway/                 # ★ JAM-289 differentiator — all TDD
│       │   ├── pipeline.py          # verify → redact → rbac → injection → dispatch → audit
│       │   ├── redaction.py         #   ← content/fixtures/pii-fixtures.yaml
│       │   ├── rbac.py              #   ← content/fixtures/role-matrix.yaml
│       │   ├── injection.py         #   ← content/fixtures/injection-fixtures.yaml
│       │   └── audit.py
│       ├── providers/
│       │   ├── base.py              # thin model seam
│       │   └── bedrock.py           # Claude via Bedrock
│       ├── retrieval/
│       │   └── knowledge_base.py    # Bedrock KB retrieve (kb/ prefix only)
│       ├── commands/                # domain logic per command
│       │   ├── qualify.py           # MEDDPICC scoring orchestration
│       │   ├── objection.py
│       │   ├── position.py
│       │   └── demo_plan.py
│       ├── schemas/
│       │   └── meddpicc.py          # output schema (pydantic) — contract-tested
│       └── prompts/                 # prompt templates per command (*.md)
│
├── tests/                           # JAM-287/289 — TDD suite, written red-first with the code
│   ├── unit/
│   │   ├── gateway/                 # redaction · rbac · injection · audit
│   │   └── commands/
│   └── contract/                    # MEDDPICC schema-shape tests at the model seam
│
├── evals/                           # JAM-290 — harness (consumes content/eval + content/kb)
│   ├── run.py                       # score /qualify vs ground truth; retrieval precision
│   └── validators.py                # enforces schema.md invariants (CI pre-flight)
│
├── infra/terraform/                 # JAM-287 — S3 · Bedrock KB · IAM · compute
│   └── *.tf                         # ★ KB data source scoped to content/kb/ prefix
│
└── docs/
    ├── threat-model.md              # JAM-278 seed (expanded in Phase 3 off the running system)
    └── adr/                         # architecture decision records