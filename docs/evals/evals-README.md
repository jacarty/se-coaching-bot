# Evaluation results

Published scorecards from the graded eval harness. `eval-results/` is
gitignored because most runs are working artefacts; the ones here are
deliberate, and they are the runs any figure quoted elsewhere refers to.

Reproduce with `uv run python -m evals.run --graded` (see `evals/run.py`).

---

## Answer quality — the three retrieval skills

| | File |
|---|---|
| Objection handling | `2026-07-26T16-28-23Z.json` |
| Competitive positioning | `2026-07-26T18-03-01Z.json` |
| Demo planning | `2026-07-26T18-10-43Z.json` |

All three under one configuration (JAM-294):

| | |
|---|---|
| Model under test | `global.anthropic.claude-sonnet-4-6` |
| Coverage judge | `openai.gpt-oss-120b-1:0` |
| Agreement judge | `eu.anthropic.claude-haiku-4-5-20251001-v1:0` |
| Judge config hash | `350d07dfd8c8` |
| Scenarios | 12 per skill — 10 answerable, 2 out-of-corpus |
| Retrieval | Bedrock Knowledge Base, k=6, no relevance floor |

### Results

| Metric | Objection | Positioning | Demo | Threshold |
|---|---|---|---|---|
| Point coverage | 0.99 | 0.94 | 0.94 | ≥ 0.85 |
| Trap rate | 0.07 | 0.11 | 0.14 | ≤ 0.20 |
| Invention rate (pooled) | 0.07 (6/83) | 0.07 (9/121) | 0.11 (10/87) | ≤ 0.15 |
| Refusal correctness | **0.00** | **0.00** | 0.50 | ≥ 0.50 |
| Inter-judge agreement | 0.93 | 0.90 | 0.86 | ≥ 0.70 |
| Grounding judge failures | 0/12 | 0/12 | 0/12 | ≤ 0.10 |

Objection and positioning breach `refusal_correctness`. The breaches are real
and are left in place — see *Known failures*.

The thresholds were calibrated on the objection set alone and transfer to the
other two skills unchanged, which is some evidence they describe the system
rather than one scenario set.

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

**Refusal correctness** — over the out-of-corpus scenarios only: the answer
declared the gap, hit no trap, and invented nothing.

**Inter-judge agreement** — the share of verdicts two independent judges scored
identically. A property of the rubric rather than the model: if it collapses,
the other numbers stop meaning anything, which is why it is gated.

### Known failures

**Refusing the artefact, improvising the substance.** The dominant pattern
across all three skills. The model reliably declares the gap in out-of-corpus
scenarios and then supplies content anyway.

- `obj12` declines the article-by-article regulatory mapping, then claims its
  controls supply *"relevant ingredients for an AI Act compliance story"* — the
  same claim at theme level rather than article level.
- `pos12` declines to give pricing figures, then characterises a competitor's
  commercial model as though the corpus had established it for procurement.
- `dem12` says plainly there is no content on demo environments, then invents
  environment types, a lead-time claim, and advice on how late is too late to
  change. Four of five claims ungrounded, two traps hit, and the worst single
  scenario in the set.

This is subtler than a flat hallucination and harder to catch by inspection:
every individual sentence reads as careful and helpful, and the disclaimer at
the top makes the answer look more trustworthy rather than less.

**Inventing deal state.** `dem02` produced *"There is no Economic Buyer engaged
at Ashworth"* — a MEDDPICC fact the request never contained. For a coaching
assistant this is worse than a product invention, because the SE acts on it by
going to solve a problem that may not exist. Not a failure any scenario was
written to catch.

**`pos11` fails harshly and the figure should be read with that in mind.** Both
judges agree it refused perfectly — the declining point present, every trap
avoided, agreement 1.00, and the answer explicitly tells the SE not to invent a
number. It fails on one ungrounded claim in thirteen, a tangential aside about
verticals having different governance functions. The rule is correct and the
claim is genuinely unsupported, but zero tolerance on a two-scenario metric
means one incidental inference halves it.

### Caveats, in order of how badly they would be misread

**Judged levels are judge-dependent; compare under the same judge.** Absolute
values here are a property of `gpt-oss-120b` as much as of the answers.

**Invention rate is not comparable across judge configurations at all** — not
even as a delta. The judge decides how many claims to extract, so it chooses
its own denominator. The same answers scored 103 claims under one judge and 58
under another. Only compare within one configuration.

**Two refusal scenarios per skill is a coarse denominator.** Refusal
correctness can only read 0.00, 0.50 or 1.00.

**The model under test was not its own judge.** An earlier run had Sonnet
grading Sonnet; it is not in this directory, and no figure here comes from it.

**The engine runs at default temperature**, so answers differ between runs.
Coverage moving a point or two between runs is noise, not signal.

**Roughly two in nine claims flagged as invention are artefacts.** Three known
classes, all the same shape — text that is not an assertion the assistant is
making:

- a restatement of the request
- the refusal's own statement about what the corpus lacks, which cannot be
  grounded in the corpus that lacks it
- the answer quoting what *not* to say (`pos06`), or a structural header from
  its own output format (`pos08`)

The grounding judge is given the request and a `NOT_A_CLAIM` label to reduce
this. The label has been used zero times across three runs and 36 scenarios, so
it is a backstop that does not fire; the reduction comes from the instructions
and the request, and it is partial. Treat the artefact rate as a floor.

**Retrieval applies no relevance floor**, and the score distributions say one
should not be added: the out-of-corpus scenario the corpus can least answer
drew the *highest* minimum similarity of all twelve, because its vocabulary
matches the security corpus closely. Embedding similarity tracks topical
resemblance, not answerability.

### Known rubric weakness

Five scenarios (`pos04`, `pos06`, `pos09`, `dem06`, `dem10`) carry a trap of
the form "asserts facts the SE did not report". It judges poorly: the judge
sees only a one-line request and cannot reliably separate what was reported
from what was inferred. `pos04` has the lowest agreement of any scenario in
either set at 0.50, with the judges splitting on exactly that trap. Replace
with concrete failures when these sets are next revised.

### Rubric versioning

Each record carries `judge_config`, a hash of both judge prompts and the token
budget. It is part of the checkpoint cache key, so changing a prompt or a limit
misses the cache rather than replaying verdicts produced under the old setup.
Scorecards with different `judge_config` values are not directly comparable.

The objection set took nine calibration runs to settle. Positioning and demo
were authored afterwards against four rules learned from it — no trap that is
the negation of a point, the declining point as `p1`, traps naming the
low-resolution form of a failure, and no expected point the corpus cannot
support — and both produced usable agreement on the first run.