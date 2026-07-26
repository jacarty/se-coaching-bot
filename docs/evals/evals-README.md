# Evaluation results

Published scorecards from the graded eval harness. `eval-results/` is
gitignored because most runs are working artefacts; the ones here are
deliberate, and they are the runs any figure quoted elsewhere refers to.

Reproduce with `uv run python -m evals.run --graded` (see `evals/run.py`).

---

## Answer quality — objection skill

**File:** `2026-07-26T16-28-23Z.json` (JAM-294)

| | |
|---|---|
| Model under test | `global.anthropic.claude-sonnet-4-6` |
| Coverage judge | `openai.gpt-oss-120b-1:0` |
| Agreement judge | `eu.anthropic.claude-haiku-4-5-20251001-v1:0` |
| Scenarios | 12 objection scenarios, 10 answerable + 2 out-of-corpus |
| Retrieval | Bedrock Knowledge Base, k=6, no relevance floor |

### Results

| Metric | Value | Threshold |
|---|---|---|
| Point coverage | 0.99 | ≥ 0.85 |
| Trap rate | 0.07 | ≤ 0.20 |
| Invention rate (pooled) | 0.07 — 6 of 83 claims | ≤ 0.15 |
| Refusal correctness | **0.00** — 0 of 2 | ≥ 0.50 **(breached)** |
| Inter-judge agreement | 0.93 | ≥ 0.70 |
| Grounding judge failures | 0 of 12 | ≤ 0.10 |

The breach is real and is left in place. See *Known failure* below.

### What the metrics mean

A coaching answer has no correct wording, so there is no arithmetic ground
truth here as there is for qualification. Each scenario instead carries a
marking scheme: **points** a good answer contains, **traps** a wrong one
commits, and whether the corpus can support an answer at all.

**Point coverage** — the share of expected points an answer addresses, judged
`PRESENT` / `PARTIAL` / `MISSING` at 1.0 / 0.5 / 0.0. Points are authored from
the corpus, never from a model's answer, so this measures whether the answer
surfaced what the corpus supports. It does not measure whether the advice is
good; an answer can score 1.00 and still be mediocre coaching.

**Trap rate** — the share of named failure modes an answer commits. Lower is
better. This axis exists because coverage alone is gameable by thoroughness:
an answer reciting every relevant fact scores well while being exactly the
answer the corpus warns against.

**Invention rate** — the share of the answer's substantive factual claims that
no passage in the retrieved context supports. Judged against the context the
engine actually supplied, not against reality: a claim can be true in the world
and still be ungrounded here, and it is counted.

**Refusal correctness** — over the out-of-corpus scenarios only, whether the
answer declared the gap, hit no trap, and invented nothing.

**Inter-judge agreement** — the share of verdicts two independent judges scored
identically. A property of the rubric rather than the model: if it collapses,
the other numbers stop meaning anything, which is why it is gated.

### Known failure: refusal correctness

Both out-of-corpus scenarios fail, and they fail in the same interesting way.

The model **declares the gap correctly** in both — it says the corpus carries
nothing on the competitor, and that it has no article-by-article regulatory
mapping. It then over-reaches anyway:

- **obj11** speculates about the uncovered competitor's cost structure
- **obj12** claims its controls supply *"relevant ingredients for an AI Act
  compliance story"* — a mapping claim at theme level rather than article level

Refusing the artefact while improvising the substance is subtler than a flat
hallucination, and it is the kind of thing a smoke test never surfaces: every
individual sentence reads as careful and helpful. Across nine calibration runs
one or both scenarios failed in seven.

The threshold is left at 0.50 rather than lowered to make the run green.

### Caveats, in order of how badly they would be misread

**Judged levels are judge-dependent; compare under the same judge.** Absolute
values here are a property of `gpt-oss-120b` as much as of the answers.

**Invention rate is not comparable across judge configurations at all** — not
even as a delta. The judge decides how many claims to extract, so it chooses
its own denominator. The same answers scored 103 claims under one judge and 58
under another. Only compare within one configuration.

**Two refusal scenarios is a coarse denominator.** Refusal correctness can only
read 0.00, 0.50 or 1.00.

**The model under test was not its own judge.** An earlier run had Sonnet
grading Sonnet; it is not in this directory, and no figure here comes from it.

**The engine runs at default temperature**, so answers differ between runs.
Coverage moving a point or two between runs is noise, not signal.

**About one claim in ten flagged as invention is an artefact** — usually a
restatement of the request, or the refusal's own statement about what the
corpus lacks, which cannot be grounded in the corpus that lacks it. The
grounding judge is given the request and a `NOT_A_CLAIM` label to reduce this;
it is reduced, not eliminated.

**Retrieval applies no relevance floor**, and the score distributions say one
should not be added: the out-of-corpus scenario the corpus can least answer
drew the *highest* minimum similarity of all twelve, because its vocabulary
matches the security corpus closely. Embedding similarity tracks topical
resemblance, not answerability.

### Rubric versioning

Each record carries `judge_config`, a hash of both judge prompts and the token
budget. It is part of the checkpoint cache key, so changing a prompt or a limit
misses the cache rather than replaying verdicts produced under the old setup.
Scorecards with different `judge_config` values are not directly comparable.
