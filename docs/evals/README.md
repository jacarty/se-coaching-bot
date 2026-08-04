# Eval Ground Truth — Discovery Transcripts

Synthetic discovery-call transcripts, each carrying a machine-readable verdict in YAML front-matter. The eval harness runs the qualify skill over the transcript body and scores its output against the `ground_truth` block here; this is the closest thing to ground truth the project has, which is why the labels must be precise.

## Verdict schema

```yaml
---
transcript_id: t0X                # unique id, matches filename
customer: <name>
vertical: banking|insurance|retail|manufacturing
command: qualify
ground_truth:                     # one value per MEDDPICC element
  metrics:          covered|partial|gap
  economic_buyer:   covered|partial|gap
  decision_criteria: covered|partial|gap
  decision_process: covered|partial|gap
  paper_process:    covered|partial|gap
  identified_pain:  covered|partial|gap
  champion:         covered|partial|gap
  competition:      covered|partial|gap
gaps:                             # every element scored partial or gap, with rationale
  - element: <element>
    severity: high|medium|low
    note: "<why it's a gap and what evidence is missing>"
expected_next_step: "<the single highest-value action a good qualification should recommend>"
notes: "<one-line human summary of the deal's shape>"
---
```

## How the harness uses it

1. **Element scoring** — strip the front-matter, feed the transcript body to the qualify skill, compare the returned per-element scores to `ground_truth`. Report precision/recall on gap detection (did it catch the real gaps without inventing false ones).
2. **Next-step quality** — LLM-as-judge compares the assistant's recommended next step to `expected_next_step` for alignment (not string match).
3. **Regression tracking** — scores stored per run so drift is visible over time, not just pass/fail.

## Element scoring is deterministic-ish; next-step is judged

Element scores map to a small enum, so most of the scoring is a structured comparison (deterministic). Only the next-step quality needs LLM-as-judge. Keep that split; it holds eval cost and flakiness down.

## The corpus (20 transcripts)

Five per vertical; every MEDDPICC element appears as a high-severity primary gap at least twice; two fully-clean baselines; plus partial-heavy and false-positive edge cases so the eval tests discrimination, not a single template. All 20 satisfy the invariants in `../schema.md`.

| ID | Customer | Vertical | Designed profile |
|---|---|---|---|
| t01 | Meridian Bank | Banking | Clean — well-qualified baseline |
| t02 | Ashworth Mutual | Insurance | Missing Economic Buyer (single-threaded into technical) |
| t03 | Thornbury Retail | Retail | No Paper Process mapped |
| t04 | Draycott Industries | Manufacturing | Weak/untested Champion |
| t05 | Thornbury Retail | Retail | Unknown Competition (assumes none) |
| t06 | Draycott Industries | Manufacturing | Multi-gap (EB + Process + Paper + Champion) |
| t07 | Meridian Bank | Banking | Missing Metrics (technical interest, no number) |
| t08 | Ashworth Mutual | Insurance | Weak Decision Criteria (no basis to choose) |
| t09 | Thornbury Retail | Retail | No Decision Process (unmapped path to yes) |
| t10 | Draycott Industries | Manufacturing | No Identified Pain (science project) |
| t11 | Meridian Bank | Banking | Strong deal, single partial Competition |
| t12 | Ashworth Mutual | Insurance | Missing EB + Paper (regulated, compliance-siloed) |
| t13 | Thornbury Retail | Retail | False Champion (coach mistaken for champion) |
| t14 | Draycott Industries | Manufacturing | Multi-gap (Metrics + Criteria + Competition) |
| t15 | Meridian Bank | Banking | Partial Process + Paper (partly mapped) |
| t16 | Ashworth Mutual | Insurance | Clean — second baseline, different vertical |
| t17 | Thornbury Retail | Retail | Weak Pain + no Metric (nice-to-have) |
| t18 | Draycott Industries | Manufacturing | Partial EB (authority assumed, not confirmed) |
| t19 | Meridian Bank | Banking | Competition gap (hidden internal platform pilot) |
| t20 | Ashworth Mutual | Insurance | All-partial (nothing locked — over-crediting trap) |

The gap profiles are deliberately varied so a model can't score well by pattern-matching a customer or a single "always missing" element. t01/t16 (clean) and t11 (near-clean) guard against over-flagging; t10/t13/t17/t19/t20 guard against under-flagging and over-crediting.
