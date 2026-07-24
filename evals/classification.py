"""Intent-classification accuracy (JAM-290): the routing layer, measured.

The skills change made routing probabilistic where keywords were
deterministic, so it earns an eval dimension: a labelled set of natural
phrasings per skill, run through the SAME classify() the gateway calls, with
the same never-guess contract. Two numbers matter: accuracy on clearly-
intented requests (a misroute sends a qualification into objection
handling), and the unclear behaviour on genuinely unclear requests (the
clarify-not-guess promise, measured).

The labelled set is authored ground truth, committed here so the eval is
reproducible and the set reviewable. Extend it as real usage surfaces
phrasings that misroute; every addition is a regression pin.
"""

from dataclasses import dataclass

from se_coach.gateway.intent import Skill, classify
from se_coach.model import ModelClient

# (expected skill, request). Phrasings deliberately avoid the skill's own
# name where a real user plausibly would; the easy hits teach nothing.
LABELLED_REQUESTS: tuple[tuple[Skill, str], ...] = (
    (Skill.QUALIFY, "can you score this deal against the framework? here's the call summary"),
    (Skill.QUALIFY, "what are we missing on the Meridian opportunity based on this transcript"),
    (Skill.QUALIFY, "run the rubric over yesterday's discovery call with Ashworth"),
    (Skill.QUALIFY, "how healthy is this opportunity? paste of the call notes follows"),
    (Skill.QUALIFY, "check this conversation for qualification gaps"),
    (Skill.OBJECTION, "they're pushing back hard on price versus the open-source option"),
    (Skill.OBJECTION, "customer says their data can't leave the region, how do I respond"),
    (Skill.OBJECTION, "the security team doesn't trust a managed API, what do I say"),
    (Skill.OBJECTION, "Draycott are worried about vendor lock-in, help me answer that"),
    (Skill.OBJECTION, "how do I handle 'we already get this free in our cloud contract'"),
    (Skill.POSITION, "how do we stack up against Lumenar on model quality"),
    (Skill.POSITION, "Northwind is bundled into their estate, where's our wedge"),
    (Skill.POSITION, "what's our story versus running open weights themselves"),
    (Skill.POSITION, "competitive angle for a regulated bank comparing us to a hyperscaler"),
    (Skill.POSITION, "why us and not the premium API vendor for this insurer"),
    (Skill.DEMO_PLAN, "help me structure next week's session for the actuarial team"),
    (Skill.DEMO_PLAN, "what should I show the Draycott engineers first"),
    (Skill.DEMO_PLAN, "build me a walkthrough for a security-review audience"),
    (Skill.DEMO_PLAN, "60-minute session with Thornbury's ops leads, what's the flow"),
    (Skill.DEMO_PLAN, "planning the Meridian proof session, what order do I demo things"),
    (Skill.UNCLEAR, "hello"),
    (Skill.UNCLEAR, "thanks!"),
    (Skill.UNCLEAR, "can you help me with something"),
    (Skill.UNCLEAR, "what do you think"),
)


@dataclass(frozen=True)
class ClassificationScore:
    model_id: str
    n_intented: int
    accuracy: float  # correct skill on clearly-intented requests
    n_unclear: int
    unclear_handling: float  # unclear verdicts on genuinely unclear requests
    misroutes: tuple[tuple[str, str, str], ...]  # (expected, got, request)


def score_classification(model: ModelClient) -> ClassificationScore:
    correct = 0
    unclear_ok = 0
    misroutes: list[tuple[str, str, str]] = []
    intented = [(s, r) for s, r in LABELLED_REQUESTS if s is not Skill.UNCLEAR]
    unclear = [(s, r) for s, r in LABELLED_REQUESTS if s is Skill.UNCLEAR]

    for expected, request in intented:
        got = classify(model, request).skill
        if got is expected:
            correct += 1
        else:
            misroutes.append((expected.value, got.value, request))

    for _, request in unclear:
        got = classify(model, request).skill
        if got is Skill.UNCLEAR:
            unclear_ok += 1
        else:
            misroutes.append(("unclear", got.value, request))

    return ClassificationScore(
        model_id=model.model_id,
        n_intented=len(intented),
        accuracy=correct / len(intented) if intented else 1.0,
        n_unclear=len(unclear),
        unclear_handling=unclear_ok / len(unclear) if unclear else 1.0,
        misroutes=tuple(misroutes),
    )
