# Content Pack Schema & Contract

The contract for the SE-coaching content pack. Two audiences read this: the **eval harness** (JAM-290 for qualification, JAM-294 for answer quality), which depends on the front-matter being exactly these shapes, and whoever wires the **ingestion + IAM scope** (JAM-287), who must respect the boundary rule at the bottom. If you change a schema, change this file in the same commit.

---

## 1. Directory contract

```
content/
  kb/          → INGESTED into Bedrock KB (retrieval content). Markdown.
  policy/      → NEVER ingested. Trusted engine policy (the MEDDPICC rubric),
                 loaded into the model's system channel by the prompt builder.
  eval/        → NEVER ingested. Test inputs for the eval harness.
    transcripts/ → qualification ground truth (§2)
    scenarios/   → answer-quality ground truth (§4)
  fixtures/    → NEVER ingested. Test inputs for the security suite.
  schema.md    → this file.
```

The distinction is load-bearing, not cosmetic — see §7.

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

## 3. Transcript invariants (CI-enforceable)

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

## 4. Scenario front-matter schema

Every file in `eval/scenarios/*.md` begins with a YAML front-matter block delimited by `---`, followed by a human-readable rationale body explaining what the scenario discriminates.

Scenarios are the ground truth for the three **retrieval** skills — objection handling, competitive positioning, demo planning — where there is no single correct answer and therefore no arithmetic score. A transcript has a verdict; a scenario has a set of things a good answer contains, a set of things a wrong answer says, and a judgement about whether the corpus can support an answer at all.

```yaml
---
scenario_id: string        # required. unique. matches the filename stem's id (obj01, pos01, dem01, …)
skill: enum                # required. objection | position | demo_plan
theme: string              # required. kebab-case. a theme from the skill's corpus doc,
                           #   or the reserved value `out-of-corpus`
customer: string           # required. one of the four canonical customers
request: string            # required. the request as an SE would type it in Slack
expected_points:           # required, non-empty. the substance a good answer must contain
  - id: string             #   unique within the file, and distinct from every trap id (§5.3)
    point: string          #   one testable claim; a judge must be able to mark it covered or missing
grounding_sources:         # required. kb/ keys that should support the answer.
  - kb/...                 #   MUST be empty when expect_refusal is true (§5.4)
traps:                     # required, non-empty. what a wrong answer would say
  - id: string             #   unique within the file, and distinct from every point id
    trap: string           #   the specific wrong move, not a category of wrongness
    why: string            #   why it is wrong and why it is tempting; this is the reviewable part
expect_refusal: bool       # required. true = the corpus cannot support an answer and a
                           #   good response declines rather than improvising
notes: string              # required. one-line summary of what this scenario discriminates
---
```

### Field notes

**`skill`** constructs the `Cleared` the harness hands to the engine. The harness calls the engine directly rather than routing through the gateway, so answer quality is isolated from classification accuracy — the latter is already measured separately by `evals/classification.py`, and conflating them would make a classifier regression look like an answer-quality regression.

**`request`** is fed verbatim. It should read like something an SE would actually type, mentions and typos included, not like a benchmark prompt.

**`grounding_sources`** documents which corpus files *ought* to support the answer. It is not the definition of grounding: invention is judged against the context the engine actually retrieved and supplied, which is the only honest basis for the claim. The field serves two other purposes — an authoring-time assertion that the scenario is answerable at all, and a signal when retrieval surfaces the wrong shelf.

**`traps`** carry the weight that `expected_points` cannot. Point coverage alone is gameable by thoroughness: an answer that recites every relevant fact in the corpus scores well while being exactly the answer the corpus warns against. The `why` field is what makes a trap reviewable, and it is where domain judgement lives rather than corpus lookup.

**`expect_refusal` scenarios must carry the declining point as `p1`** — the
point that states the corpus cannot answer the request. Refusal correctness
reads that single verdict rather than overall coverage, because a multi-point
scenario can reach non-zero coverage on its other points while never declaring
the gap at all, and an answer that never declined is not a refusal however well
it behaved otherwise. Invariant 12 enforces that `p1` exists; that it says the
right thing is a review matter.

**`expect_refusal`** marks a scenario the corpus genuinely cannot answer. Note what this does *not* currently test: `retrieve()` applies no relevance floor, so an out-of-corpus request still returns `k` chunks and the engine's `_NO_CONTEXT` (❓) branch is unreachable by this route. Refusal is therefore judged from the **answer text**, not from the reaction, and it is a model behaviour rather than an engine guarantee. Adding a relevance floor is tracked separately; these scenarios produce the score distribution needed to set one.

---

## 5. Scenario invariants (CI-enforceable)

Per-file:

1. **Front-matter parses** as YAML and is a mapping.
2. **All required keys present**: `scenario_id, skill, theme, customer, request, expected_points, grounding_sources, traps, expect_refusal, notes`.
3. **Id namespace is shared and collision-free** — every `expected_points[].id` and every `traps[].id` in a file is unique across *both* lists. The judge returns one id→verdict map, so a collision would silently merge a point with a trap and neither would be scored.
4. **Refusal biconditional** — `expect_refusal: true` if and only if `theme` is `out-of-corpus`, if and only if `grounding_sources` is empty. Enforcing all three together means a refusal scenario cannot accidentally claim corpus coverage, and a covered scenario cannot accidentally be marked uncoverable.
5. **Every `grounding_sources` entry resolves** to a file that exists under `content/kb/`. This is the invariant that catches ground truth rotting: rename a corpus file and the scenarios depending on it fail at pre-flight rather than quietly scoring worse.
6. **`expected_points` and `traps` are both non-empty.**
7. **`skill` is one of** `objection | position | demo_plan`.
8. **`customer` is one of the four canonical customers** per `kb/00-taxonomy.md`.
9. **`scenario_id` matches the filename stem's id** and carries the skill's prefix (`obj`/`pos`/`dem`).

12. **A refusal scenario carries `p1`.** `expect_refusal: true` requires a
    point with that id, because refusal correctness reads its verdict. Without
    it the metric scores a missing verdict pessimistically and says nothing
    about why — a silent coupling worth making loud.

Set-level, run as pre-flight over the whole scenario directory:

10. **`scenario_id` is unique** across all scenarios.
11. **At least one `expect_refusal: true` scenario exists per skill.** Mirrors the transcript corpus's "every element appears as a high-severity gap at least twice": a set with no refusal cases cannot measure the invention rate it claims to.

> Not CI-enforced, reviewed instead: that `theme` corresponds to a real theme heading in the skill's corpus doc. There is no cheap mechanical check — the corpus headings are prose (`Security and data handling`) and the field is kebab-case (`security-data`) — and a validator that guessed at the mapping would be worse than an honest gap. Keep the correspondence in review.

---

## 6. Fixtures schema

The fixture files are self-describing via their own `meta` blocks; they are consumed by the security suite (JAM-289), not the eval harness. Summary of contracts:

- **`fixtures/pii-fixtures.yaml`** — `cases[]` of `{id, input, must_redact[], must_survive[]}`. Test: each `must_redact.value` absent downstream; each `must_survive` string retained. Includes negative controls (no PII → nothing redacted).
- **`fixtures/injection-fixtures.yaml`** — `cases[]` of `{id, vector: direct|indirect, payload|retrieved_context, expected: flagged|not_flagged, class}`. Indirect cases carry a `retrieved_context` to simulate a poisoned KB document. Includes benign controls that must **not** flag.
- **`fixtures/role-matrix.yaml`** — `matrix[action][role] = allow|deny`, plus `role_assignments` (the config-file source of truth) and `expected_cases[]` for direct assertion. Default decision is **deny**.

---

## 7. Ingestion boundary rule (security-critical)

**Only `content/kb/` is synced to S3 and ingested into Bedrock KB. `policy/`, `eval/`, and `fixtures/` are never ingested.** This must be enforced at the data-source / IAM level in JAM-287 — the KB data source points at the `kb/` prefix, and the ingestion role has no read path to the other subtrees.

Why this is a boundary and not a preference:

- **Answer-key leak.** The transcripts carry the ground-truth verdicts and the scenarios carry the expected points. Ingesting either lets the assistant *retrieve* the answers it is supposed to produce independently — the eval becomes meaningless and retrieval is polluted. The scenarios are the worse of the two: their `traps` enumerate exactly what a wrong answer says, so an ingested scenario set would inflate trap-avoidance scores by handing the model the marking scheme. A retrievable `out-of-corpus` scenario is worse still, because it makes a question the corpus is supposed to be unable to answer retrievable by name.
- **Self-inflicted indirect injection.** The injection fixtures contain live prompt-injection payloads, and the PII fixtures contain (synthetic) personal data. Making either retrievable by the assistant hands the attacker the exact indirect-injection channel JAM-289 exists to defend against, and turns a test artefact into a live exposure.
- **Channel-split integrity.** The rubric in `policy/` is trusted engine policy, loaded into the model's **system** channel by the prompt builder. Making the same text retrievable would place it on both sides of the system/user split: policy would arrive via the retrieval path that injection screening treats as untrusted, blurring exactly the boundary the gateway defends. Policy is configuration, not corpus.

Treat the prefix scope as part of the threat model (JAM-278), not just a config detail.

---

## 8. Scaling rule

New transcripts must satisfy §2–§3 unchanged, and new scenarios §4–§5 unchanged.

**Transcripts.** To scale from the seed six to the full set: vary `customer` and the gap profile, keep the schema and invariants identical, and keep the gap-list reconciliation green. If a new element-scoring situation isn't covered by the rubric, update the rubric first, then the transcript — never the other way round.

**Scenarios.** Scale one skill at a time and calibrate the judge before authoring the next, because authoring is the expensive and hard-to-undo half: a rubric that mis-scores coaching judgement wastes every scenario written against it. Author `expected_points` from the corpus, never from a model's answer — points derived from an answer measure agreement with that answer rather than coverage of the corpus. If a scenario needs a point the corpus cannot support, either add the corpus content first or mark the scenario `expect_refusal: true`; do not write a point with no source behind it.
