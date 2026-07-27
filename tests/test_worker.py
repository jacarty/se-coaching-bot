"""A failed config load must not be cached.

`_config` used to assign into the shared `_state` dict field by field. If
the second of three parameter reads failed, `_state` was left holding
`model_id` alone, every later invocation in that execution environment
read `if not _state` as False, returned the half-built config, and died on
`cfg["assignments"]` — a different error, from a path that no longer
touched SSM, so it could not heal once SSM recovered.
"""

import json
import logging

import pytest

import worker
from se_coach.engine import EngineReply
from se_coach.gateway import Cleared, Rejected
from se_coach.gateway.intent import Skill
from se_coach.retrieval import RETRIEVAL_K
from tests.fakes import FakeSlack

MODEL_ID = "eu.anthropic.claude-haiku-4-5-20251001-v1:0"
KB_ID = "TESTKB0001"
RUBRIC = "FAKE RUBRIC: covered means evidenced; partial means weak; gap means absent."

# Slack user IDs are uppercase alphanumeric with no separators, which is what
# `_MENTION` matches. Fake IDs have to obey that format or the mention tests
# assert against a regex that was never going to fire.
USER = "U07S3ENG01"
BOT = "U07BOTC0DE"
COLLEAGUE = "U07C0LL3AG"

ASSIGNMENTS = {USER: "se"}

CHANNEL = "C_DEAL_ROOM"
TS = "1700000000.000100"
PARENT_TS = "1699999999.000001"

FAILURE_TEXT = "Something went wrong on my side"

_PARAMETERS = {
    "inference-model-id": MODEL_ID,
    "kb-id": KB_ID,
    "rbac-assignments": json.dumps(ASSIGNMENTS),
}


# --- Fakes for the boto3 clients ---------------------------------------------


class _FakeSSM:
    """`raises` fails every call; `fail_on` fails one parameter by leaf name.

    Two knobs because two different failures matter: SSM being unreachable,
    and one parameter of three being missing. The second is the one that finds
    bugs.
    """

    def __init__(self) -> None:
        self.calls: list[str] = []
        self.raises: Exception | None = None
        self.fail_on: str | None = None

    def get_parameter(self, Name: str) -> dict:
        # Capitalised parameter because that is the keyword boto3 is called with.
        self.calls.append(Name)
        leaf = Name.rsplit("/", 1)[-1]
        if self.raises:
            raise self.raises
        if self.fail_on == leaf:
            raise RuntimeError(f"induced SSM failure on {leaf}")
        return {"Parameter": {"Value": _PARAMETERS[leaf]}}


class _FakeSecrets:
    def get_secret_value(self, SecretId: str) -> dict:
        return {"SecretString": "xoxb-test-token"}


# --- Controllers for the faked collaborators ---------------------------------
#
# The worker builds Gateway and Engine itself, so a test cannot hold the
# instance before the handler runs. Each fake class closes over a control
# object the test configures up front and reads assertions from afterwards.


class GatewayControl:
    def __init__(self) -> None:
        self.instances: list = []
        self.commands: list = []
        self.outbound_calls: list[str] = []
        self.raises: Exception | None = None
        self.outcome: Cleared | Rejected = Cleared(
            skill=Skill.QUALIFY,
            text="qualify the Meridian deal",
            role="se",
            user_id=USER,
        )


class EngineControl:
    def __init__(self) -> None:
        self.instances: list = []
        self.cleared: list[Cleared] = []
        self.raises: Exception | None = None
        self.rubric: str | None = None
        self.retriever = None
        self.context_screen = None
        self.reply = EngineReply(text="Grounded coaching answer.", reaction="white_check_mark")


# --- Fixtures ----------------------------------------------------------------


@pytest.fixture
def slack(monkeypatch) -> FakeSlack:
    fake = FakeSlack()
    monkeypatch.setattr(worker, "_slack_api", fake)
    return fake


@pytest.fixture
def ssm(monkeypatch) -> _FakeSSM:
    fake_ssm = _FakeSSM()
    clients = {"ssm": fake_ssm, "secretsmanager": _FakeSecrets()}
    monkeypatch.setattr(worker, "_client", lambda service: clients[service])
    # The rubric is a file bundled into the Lambda package by the build script;
    # off-Lambda there is no package root, and its contents are the engine's
    # business rather than the worker's.
    monkeypatch.setattr(worker, "load_rubric", lambda: RUBRIC)
    return fake_ssm


@pytest.fixture
def gateway(monkeypatch) -> GatewayControl:
    control = GatewayControl()

    class _FakeGateway:
        def __init__(self, model, assignments) -> None:
            control.instances.append(self)
            self.model = model
            self.assignments = assignments

        def process(self, command):
            control.commands.append(command)
            if control.raises:
                raise control.raises
            return control.outcome

        def outbound(self, text: str) -> str:
            control.outbound_calls.append(text)
            return f"[outbound]{text}"

        def screen_context(self, chunks):
            return []

    monkeypatch.setattr(worker, "Gateway", _FakeGateway)
    return control


@pytest.fixture
def engine(monkeypatch) -> EngineControl:
    control = EngineControl()

    class _FakeEngine:
        def __init__(self, model, rubric, retriever, context_screen) -> None:
            control.instances.append(self)
            control.rubric = rubric
            control.retriever = retriever
            control.context_screen = context_screen

        def respond(self, cleared):
            control.cleared.append(cleared)
            if control.raises:
                raise control.raises
            return control.reply

    monkeypatch.setattr(worker, "Engine", _FakeEngine)
    return control


@pytest.fixture
def model(monkeypatch) -> list[tuple[str, str]]:
    built: list[tuple[str, str]] = []

    def _fake(model_id: str, region: str):
        built.append((model_id, region))
        return object()

    monkeypatch.setattr(worker, "BedrockModelClient", _fake)
    return built


@pytest.fixture
def retrieve(monkeypatch) -> list[tuple]:
    calls: list[tuple] = []

    def _fake(kb_id, query, region, k):
        calls.append((kb_id, query, region, k))
        return []

    monkeypatch.setattr(worker, "retrieve", _fake)
    return calls


@pytest.fixture
def sleeps(monkeypatch) -> list[float]:
    """Backoff is recorded, not served. Three failed posts would otherwise
    cost 1.5 seconds of real time for no information."""
    recorded: list[float] = []
    monkeypatch.setattr(worker.time, "sleep", recorded.append)
    return recorded


@pytest.fixture(autouse=True)
def _isolate(slack, ssm, gateway, engine, model, retrieve, sleeps):
    """Every test gets every fake, and a cold execution environment.

    The module-level caches are what "cached for the lifetime of the execution
    environment" means; leaving them populated between tests would make the
    caching test pass for the wrong reason and every other test depend on
    ordering.
    """
    _clear_module_state()
    yield
    _clear_module_state()


def _clear_module_state() -> None:
    worker._state.clear()
    worker._secret_cache.clear()
    worker._clients.clear()


# --- Helpers -----------------------------------------------------------------


def _event(**overrides) -> dict:
    """The receiver's handoff payload, as the worker receives it."""
    event = {
        "text": f"<@{BOT}> qualify the Meridian deal",
        "user_id": USER,
        "channel": CHANNEL,
        "ts": TS,
        "thread_ts": TS,
        "channel_type": "im",
    }
    event.update(overrides)
    return event


def _reaction(slack: FakeSlack) -> str:
    return slack.payloads("reactions.add")[0]["name"]


def _posted(slack: FakeSlack) -> str:
    return slack.payloads("chat.postMessage")[-1]["text"]


# --- Configuration -----------------------------------------------------------


def test_config_is_fetched_once_per_execution_environment(ssm):
    for _ in range(3):
        worker.handler(_event(), None)

    # Three parameters, fetched on the first invocation only. A cold start pays
    # for configuration once; the two warm invocations pay nothing.
    assert len(ssm.calls) == 3
    assert ssm.calls.count(f"{worker.SSM_PREFIX}/inference-model-id") == 1
    assert ssm.calls.count(f"{worker.SSM_PREFIX}/rbac-assignments") == 1


def test_a_partial_config_failure_does_not_poison_the_cache(ssm, slack):
    """EXPECTED RED — see the note in chat.

    `_config` assigns into the shared `_state` dict as it goes. If the second
    of three parameter reads fails, `_state` is left holding `model_id` alone,
    and every later invocation in that execution environment sees `if not
    _state` as False, returns the half-built config, and dies on
    `cfg["assignments"]` instead of retrying. One transient SSM blip poisons
    the container until Lambda recycles it, which can be hours.
    """
    ssm.fail_on = "kb-id"
    worker.handler(_event(), None)
    assert FAILURE_TEXT in _posted(slack)

    ssm.fail_on = None
    worker.handler(_event(), None)

    assert FAILURE_TEXT not in _posted(slack)


def test_model_client_is_built_from_the_configured_id_and_region(model):
    worker.handler(_event(), None)

    assert model == [(MODEL_ID, worker.REGION)]


def test_rbac_assignments_are_parsed_from_the_ssm_json(gateway):
    worker.handler(_event(), None)

    assert gateway.instances[0].assignments == ASSIGNMENTS


# --- What reaches the gateway ------------------------------------------------


def test_every_user_mention_is_stripped_before_the_gateway(gateway):
    """Deliberately broader than "the bot's own mention".

    The regex strips any `<@U…>`, not just the bot's, so a colleague named in
    a coaching question is removed too. That is privacy-conservative — Slack
    user IDs never reach Bedrock — at the cost of a little content fidelity in
    a case the coaching domain barely produces. Pinned here so a later
    tightening is a decision rather than a drive-by.
    """
    worker.handler(_event(text=f"<@{BOT}> qualify <@{COLLEAGUE}> on Meridian"), None)

    assert gateway.commands[0].text == "qualify  on Meridian"


@pytest.mark.parametrize("user_id", ["U07S3ENG01", "W07GR1D0RG"])
def test_both_slack_id_prefixes_are_stripped(gateway, user_id):
    """`U…` is a workspace member; `W…` is an Enterprise Grid org-level user.
    The regex matches on shape rather than prefix, so both are handled; pinned
    because a future tightening to `U` would silently leak Grid IDs to the
    model."""
    worker.handler(_event(text=f"<@{user_id}> qualify the deal"), None)

    assert gateway.commands[0].text == "qualify the deal"


def test_the_command_carries_the_slack_identity_and_location(gateway):
    worker.handler(_event(), None)

    command = gateway.commands[0]
    assert command.user_id == USER
    assert command.channel == CHANNEL
    assert command.ts == TS


# --- Rejections --------------------------------------------------------------


@pytest.mark.parametrize(
    ("stage", "reaction"),
    [
        ("injection_screen", "no_entry"),
        ("rbac", "no_entry"),
        ("classify", "grey_question"),
        ("a_stage_added_later", "x"),
    ],
)
def test_rejection_stage_maps_to_its_terminal_reaction(gateway, slack, stage, reaction):
    """The last case is the one worth having: an unmapped stage must degrade to
    the failure reaction, not to a KeyError inside the try block."""
    gateway.outcome = Rejected(stage=stage, reason="whatever", user_message="I can't do that.")

    worker.handler(_event(), None)

    assert _reaction(slack) == reaction


def test_the_rejection_message_is_posted_verbatim(gateway, slack):
    gateway.outcome = Rejected(
        stage="rbac",
        reason="role se denied skill demo_plan",
        user_message="You're not authorised to use that capability.",
    )

    worker.handler(_event(), None)

    assert _posted(slack) == "You're not authorised to use that capability."


def test_a_rejection_never_reaches_the_engine(gateway, engine):
    """The "never run open" property, asserted at the worker rather than by the
    type system: no engine construction, no respond call."""
    gateway.outcome = Rejected(stage="injection_screen", reason="flagged", user_message="No.")

    worker.handler(_event(), None)

    assert engine.instances == []
    assert engine.cleared == []


def test_rejection_messages_bypass_outbound_redaction(gateway):
    """Deliberate asymmetry. Rejection text is a code-owned constant from the
    gateway, never model output, so the redactor has nothing to find. Named so
    its absence is a decision rather than an oversight."""
    gateway.outcome = Rejected(stage="rbac", reason="denied", user_message="Not authorised.")

    worker.handler(_event(), None)

    assert gateway.outbound_calls == []


# --- Clearances --------------------------------------------------------------


def test_a_cleared_outcome_reaches_the_engine_unchanged(gateway, engine):
    worker.handler(_event(), None)

    assert engine.cleared == [gateway.outcome]


def test_the_engines_reaction_and_text_are_what_the_user_sees(engine, slack):
    engine.reply = EngineReply(text="Here is the qualification.", reaction="white_check_mark")

    worker.handler(_event(), None)

    assert _reaction(slack) == "white_check_mark"
    assert "Here is the qualification." in _posted(slack)


def test_the_engine_reply_passes_outbound_redaction_on_the_way_out(gateway, engine, slack):
    """Belt and braces: the reply is model output, so it goes through the
    redactor before it reaches Slack even though its inputs were clean."""
    answer = "Answer mentioning 4111111111111111."
    engine.reply = EngineReply(text=answer, reaction="white_check_mark")

    worker.handler(_event(), None)

    assert gateway.outbound_calls == [answer]
    assert _posted(slack) == f"[outbound]{answer}"


def test_the_engine_screens_context_with_the_gateways_own_screen(gateway, engine):
    """The indirect-injection defence is only real if the engine calls the
    gateway's screen — the code the fixtures test, and the one that audits
    each hit with the chunk's provenance."""
    worker.handler(_event(), None)

    assert engine.context_screen == gateway.instances[0].screen_context


def test_the_engine_gets_the_bundled_rubric(engine):
    worker.handler(_event(), None)

    assert engine.rubric == RUBRIC


def test_the_retriever_is_bound_to_the_configured_knowledge_base(engine, retrieve):
    """The engine is handed a callable, not a KB id; this checks what that
    callable closes over.

    The width is asserted against the shared constant rather than a literal 6.
    A literal here would be a third copy of the number the seam exists to hold
    (JAM-295), and it would make this test fail confusingly on a deliberate
    change to the context width rather than pinning what it means to pin: that
    the worker binds whatever the eval also binds.
    """
    worker.handler(_event(), None)
    engine.retriever("data residency objection")

    assert retrieve == [(KB_ID, "data residency objection", worker.REGION, RETRIEVAL_K)]


# --- Case 1: this code throws ------------------------------------------------


@pytest.mark.parametrize("failure_point", ["config", "gateway", "engine"])
def test_case_1_any_failure_still_resolves_the_eyes(ssm, gateway, engine, slack, failure_point):
    """The finally block, from three different depths.

    The config case is the interesting one: it fails before Gateway or Engine
    is constructed, so the handler resolves the reaction with nothing built.
    A hanging eyes reaction is the worst outcome in the system, because the
    user believes it is still working.
    """
    boom = RuntimeError("induced failure")
    {"config": ssm, "gateway": gateway, "engine": engine}[failure_point].raises = boom

    worker.handler(_event(), None)

    assert slack.methods == ["reactions.remove", "reactions.add", "chat.postMessage"]
    assert _reaction(slack) == "x"
    assert FAILURE_TEXT in _posted(slack)


def test_case_1_does_not_leak_the_exception_to_slack(gateway, slack):
    gateway.raises = RuntimeError("ValidationException: arn:aws:bedrock:eu-west-1:9820...")

    worker.handler(_event(), None)

    assert "arn:aws:bedrock" not in _posted(slack)
    assert "ValidationException" not in _posted(slack)


def test_a_handler_failure_does_not_propagate(gateway):
    """An escaping exception would mark the invocation failed and, once the
    DLQ lands later in this issue, send a duplicate apology after the worker
    has already apologised itself."""
    gateway.raises = RuntimeError("induced failure")

    assert worker.handler(_event(), None) is None


# --- Resolution --------------------------------------------------------------


def test_resolution_removes_the_eyes_then_marks_then_replies(slack):
    worker.handler(_event(), None)

    assert slack.methods == ["reactions.remove", "reactions.add", "chat.postMessage"]
    assert slack.payloads("reactions.remove")[0] == {
        "channel": CHANNEL,
        "timestamp": TS,
        "name": "eyes",
    }


def test_the_reply_lands_in_the_originating_thread(slack):
    worker.handler(_event(thread_ts=PARENT_TS), None)

    payload = slack.payloads("chat.postMessage")[0]
    assert payload["channel"] == CHANNEL
    assert payload["thread_ts"] == PARENT_TS


def test_thread_ts_falls_back_to_ts(slack):
    event = _event()
    del event["thread_ts"]

    worker.handler(event, None)

    assert slack.payloads("chat.postMessage")[0]["thread_ts"] == TS


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param({"ok": False, "error": "no_reaction"}, id="slack-says-no"),
        pytest.param(RuntimeError("connection reset"), id="call-raises"),
    ],
)
@pytest.mark.parametrize("method", ["reactions.remove", "reactions.add"])
def test_a_failing_reaction_does_not_swallow_the_reply(slack, method, outcome):
    """The three resolution steps are independently non-fatal. The user gets a
    terminal signal from at least one of them."""
    slack.script[method] = [outcome]

    worker.handler(_event(), None)

    assert len(slack.payloads("chat.postMessage")) == 1


# --- Case 2: the reply post fails --------------------------------------------


def test_case_2_two_failures_then_success_posts_one_reply(slack, sleeps):
    slack.script["chat.postMessage"] = [
        {"ok": False, "error": "rate_limited"},
        RuntimeError("connection reset"),
        {"ok": True},
    ]

    worker.handler(_event(), None)

    # Three attempts, one delivered reply. Both failure modes — Slack refusing,
    # and the call blowing up — are retried the same way.
    assert len(slack.payloads("chat.postMessage")) == 3
    # Exponential, not flat: a flat retry against a rate limit is worse than no
    # retry, because it spends the budget faster.
    assert sleeps == [0.5, 1.0]


def test_case_2_exhausted_retries_give_up_honestly(slack, sleeps, caplog):
    caplog.set_level(logging.ERROR)
    slack.script["chat.postMessage"] = [{"ok": False, "error": "rate_limited"}] * 3

    worker.handler(_event(), None)

    assert len(slack.payloads("chat.postMessage")) == 3
    # Bounded: no fourth attempt, and no sleep after the final failure.
    assert sleeps == [0.5, 1.0]
    assert "could not be posted" in caplog.text
