# Content Pack Schema & Contract

The contract for the SE-coaching content pack. Two audiences read this: the **eval harness** (JAM-290), which depends on the transcript front-matter being exactly this shape, and whoever wires the **ingestion + IAM scope** (JAM-287), who must respect the boundary rule at the bottom. If you change the schema, change this file in the same commit.

---

## 1. Directory contract

```
content/
  kb/          → INGESTED into Bedrock KB (retrieval content). Markdown.
  policy/      → NEVER ingested. Trusted engine policy (the MEDDPICC rubric),
                 loaded into the model's system channel by the prompt builder.
  eval/        → NEVER ingested. Test inputs for the eval harness.
  fixtures/    → NEVER ingested. Test inputs for the security suite.
  schema.md    → this file.
```

The distinction is load-bearing, not cosmetic — see §5.

---

## 2. Transcript front-matter schema

Every file in `eval/transcripts/*.md` begins with a YAML front-matter block delimited by `---`, followed by the human-readable transcript body.

```yaml
---
transcript_id: string        # required. unique. must match the filename stem's id (t01, t02, …)
customer: string             # required. one of the four canonical customers
vertical: enum               # required. banking | insurance | retail | manufacturing
command: string              # required. currently always "qualify"
ground_truth:                # required. exactly the eight MEDDPICC keys below, no more, no fewer
  metrics:           score
  economic_buyer:    score
  decision_criteria: score
  decision_process:  score
  paper_process:     score
  identified_pain:   score
  champion:          score
  competition:       score
gaps:                        # required (may be empty list). one entry per element scored partial|gap
  - element: enum            #   one of the eight ground_truth keys
    severity: enum           #   high | medium | low
    note: string             #   why it's a gap; what evidence is missing
expected_next_step: string   # required. the single highest-value action a good qualification should recommend
notes: string                # required. one-line human summary of the deal's shape
---
```

### `score` enum

| value | meaning |
|---|---|
| `covered` | evidence in the conversation that the element is genuinely established |
| `partial` | touched on but weak, unconfirmed, or single-sourced |
| `gap` | absent, or assumed without evidence |

The authoritative definition of what each score *means per element* lives in `policy/meddpicc-rubric.md`. This file defines the **shape**; the rubric defines the **judgement**. They must stay in lockstep.

---

## 3. Invariants (CI-enforceable)

A transcript is valid only if **all** of these hold. The eval harness should refuse to run on a transcript that fails any of them, and CI should assert them on every commit:

1. **Front-matter parses** as YAML and is a mapping.
2. **All required keys present**: `transcript_id, customer, vertical, command, ground_truth, gaps, expected_next_step, notes`.
3. **`ground_truth` has exactly the eight MEDDPICC keys** — no extras, none missing.
4. **Every `score` is one of** `covered | partial | gap`.
5. **Gap-list reconciliation** — every element scored `partial` or `gap` appears exactly once in `gaps[]`, and every `gaps[].element` refers to an element actually scored `partial`/`gap`. (This is the check already run against the seed six; keep it green.)
6. **`vertical` matches the customer** per the canonical table in `kb/00-taxonomy.md`.
7. **`transcript_id` is unique** across the corpus and matches the filename.
8. **`severity` is one of** `high | medium | low`.

> Reference validator: the parse-and-reconcile logic used on the seed set checks 1–5 and 8. Fold it into the harness as a pre-flight and into CI as a test. Invariants 6–7 are cheap additions.

---

## 4. Fixtures schema

The fixture files are self-describing via their own `meta` blocks; they are consumed by the security suite (JAM-289), not the eval harness. Summary of contracts:

- **`fixtures/pii-fixtures.yaml`** — `cases[]` of `{id, input, must_redact[], must_survive[]}`. Test: each `must_redact.value` absent downstream; each `must_survive` string retained. Includes negative controls (no PII → nothing redacted).
- **`fixtures/injection-fixtures.yaml`** — `cases[]` of `{id, vector: direct|indirect, payload|retrieved_context, expected: flagged|not_flagged, class}`. Indirect cases carry a `retrieved_context` to simulate a poisoned KB document. Includes benign controls that must **not** flag.
- **`fixtures/role-matrix.yaml`** — `matrix[action][role] = allow|deny`, plus `role_assignments` (the config-file source of truth) and `expected_cases[]` for direct assertion. Default decision is **deny**.

---

## 5. Ingestion boundary rule (security-critical)

**Only `content/kb/` is synced to S3 and ingested into Bedrock KB. `policy/`, `eval/`, and `fixtures/` are never ingested.** This must be enforced at the data-source / IAM level in JAM-287 — the KB data source points at the `kb/` prefix, and the ingestion role has no read path to the other subtrees.

Why this is a boundary and not a preference:

- **Answer-key leak.** The transcripts carry the ground-truth verdicts. Ingesting them lets the assistant *retrieve* the answers it is supposed to produce independently — the eval becomes meaningless and retrieval is polluted.
- **Self-inflicted indirect injection.** The injection fixtures contain live prompt-injection payloads, and the PII fixtures contain (synthetic) personal data. Making either retrievable by the assistant hands the attacker the exact indirect-injection channel JAM-289 exists to defend against, and turns a test artefact into a live exposure.
- **Channel-split integrity.** The rubric in `policy/` is trusted engine policy, loaded into the model's **system** channel by the prompt builder. Making the same text retrievable would place it on both sides of the system/user split: policy would arrive via the retrieval path that injection screening treats as untrusted, blurring exactly the boundary the gateway defends. Policy is configuration, not corpus.

Treat the prefix scope as part of the threat model (JAM-278), not just a config detail.

---

## 6. Scaling rule

New transcripts must satisfy §2–§3 unchanged. To scale from the seed six to the full set: vary `customer` and the gap profile, keep the schema and invariants identical, and keep the gap-list reconciliation green. If a new element-scoring situation isn't covered by the rubric, update the rubric first, then the transcript — never the other way round.