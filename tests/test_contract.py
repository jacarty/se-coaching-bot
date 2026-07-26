"""The receiver/worker contract, offline (JAM-293).

Nothing exercised the join between the two halves. Each has its own unit
tests now, and both pass while agreeing on nothing: the receiver emits a
payload and the worker reads one, and the only thing that made those the same
shape was that one person wrote both on the same afternoon. A key renamed on
one side would leave every test in both files green, and fail in production
as a silently empty string — because both handlers read with `.get(key, "")`,
which is right for robustness and terrible for detecting drift.

So this file runs the real receiver, takes the bytes it actually handed to
`lambda:Invoke`, deserialises them the way the Lambda runtime would, and
feeds the result to the real worker handler. The two halves are faked only at
their outer edges: Slack, boto3, and the gateway. The payload between them is
genuine.

The structural test is `test_the_worker_reads_only_keys_the_receiver_emits`.
The others check that specific values survive; that one checks that no key
the worker reaches for is absent from what the receiver sends, which is the
property that actually breaks.
"""

import hashlib
import hmac
import json
import time

import pytest

import receiver
import worker
from se_coach.gateway import Rejected
from tests.fakes import FakeSlack

SIGNING_SECRET = "test-signing-secret-value"

USER = "U07S3ENG01"
BOT = "U07BOTC0DE"
CHANNEL = "C07DEALR00M"
TS = "1700000000.000100"
PARENT_TS = "1699999999.000001"

MODEL_ID = "eu.anthropic.claude-haiku-4-5-20251001-v1:0"
RUBRIC = "FAKE RUBRIC"

_PARAMETERS = {
    "inference-model-id": MODEL_ID,
    "kb-id": "TESTKB0001",
    "rbac-assignments": json.dumps({USER: "se"}),
}

# The worker's rejection path is the shortest route through the handler that
# still consumes every field of the handoff, so the contract is exercised
# without needing an engine, a retriever, or a model.
REJECTION = Rejected(stage="rbac", reason="contract test", user_message="Not authorised.")


# --- Edge fakes --------------------------------------------------------------


class _RecordingEvent(dict):
    """A dict that remembers which keys were read.

    The worker reads its event with `.get(key, "")`, so a key the receiver
    never sends returns an empty string rather than raising. That is the right
    behaviour at runtime and the reason a contract break is invisible; this
    subclass makes the read set observable so a test can assert it.
    """

    def __init__(self, data: dict) -> None:
        super().__init__(data)
        self.accessed: set[str] = set()

    def get(self, key, default=None):
        self.accessed.add(key)
        return super().get(key, default)

    def __getitem__(self, key):
        self.accessed.add(key)
        return super().__getitem__(key)


class _FakeSecrets:
    def __init__(self, values: dict[str, str] | None = None) -> None:
        self.values = values or {}

    def get_secret_value(self, SecretId: str) -> dict:
        return {"SecretString": self.values.get(SecretId, "xoxb-test-token")}


class _FakeSSM:
    def get_parameter(self, Name: str) -> dict:
        return {"Parameter": {"Value": _PARAMETERS[Name.rsplit("/", 1)[-1]]}}


class _CapturingLambda:
    """Stands in for the Lambda service between the two handlers."""

    def __init__(self) -> None:
        self.invocations: list[dict] = []

    def invoke(self, **kwargs) -> dict:
        self.invocations.append(kwargs)
        return {"StatusCode": 202}


# --- Fixtures ----------------------------------------------------------------


@pytest.fixture
def transport(monkeypatch) -> _CapturingLambda:
    fake = _CapturingLambda()
    monkeypatch.setattr(receiver, "_lambda", fake)
    monkeypatch.setattr(
        receiver,
        "_secrets",
        _FakeSecrets({receiver.SIGNING_SECRET_ARN: SIGNING_SECRET}),
    )
    monkeypatch.setattr(receiver, "_slack_api", FakeSlack())
    receiver._secret_cache.clear()
    yield fake
    receiver._secret_cache.clear()


@pytest.fixture
def commands(monkeypatch) -> list:
    """Install the worker's edge fakes; return the Commands the gateway saw."""
    seen: list = []

    class _FakeGateway:
        def __init__(self, model, assignments) -> None:
            pass

        def process(self, command):
            seen.append(command)
            return REJECTION

        def outbound(self, text: str) -> str:
            return text

        def screen_context(self, chunks):
            return []

    clients = {"ssm": _FakeSSM(), "secretsmanager": _FakeSecrets()}
    monkeypatch.setattr(worker, "_client", lambda service: clients[service])
    monkeypatch.setattr(worker, "load_rubric", lambda: RUBRIC)
    monkeypatch.setattr(worker, "BedrockModelClient", lambda model_id, region: object())
    monkeypatch.setattr(worker, "Gateway", _FakeGateway)

    worker._state.clear()
    worker._secret_cache.clear()
    worker._clients.clear()
    yield seen
    worker._state.clear()
    worker._secret_cache.clear()
    worker._clients.clear()


@pytest.fixture
def slack(monkeypatch) -> FakeSlack:
    """The worker's Slack calls; the receiver's are discarded in `transport`."""
    fake = FakeSlack()
    monkeypatch.setattr(worker, "_slack_api", fake)
    return fake


# --- Helpers -----------------------------------------------------------------


def _signed_request(slack_event: dict) -> dict:
    body = json.dumps({"type": "event_callback", "event": slack_event})
    timestamp = str(int(time.time()))
    signature = (
        "v0="
        + hmac.new(
            SIGNING_SECRET.encode(), f"v0:{timestamp}:{body}".encode(), hashlib.sha256
        ).hexdigest()
    )
    return {
        "headers": {
            "X-Slack-Request-Timestamp": timestamp,
            "X-Slack-Signature": signature,
        },
        "body": body,
        "isBase64Encoded": False,
    }


def _mention(**overrides) -> dict:
    event = {
        "type": "app_mention",
        "user": USER,
        "text": f"<@{BOT}> qualify the Meridian renewal",
        "channel": CHANNEL,
        "ts": TS,
    }
    event.update(overrides)
    return event


def _handoff(transport: _CapturingLambda) -> dict:
    """Deserialise the receiver's payload the way the Lambda runtime does.

    The receiver sends bytes; the runtime parses them to a dict and passes
    that as the worker's `event`. Doing the same here is the whole point of
    the file — no hand-built dict stands in for what the receiver produced.
    """
    assert len(transport.invocations) == 1
    invocation = transport.invocations[0]
    assert invocation["InvocationType"] == "Event"
    return json.loads(invocation["Payload"])


def _round_trip(transport, slack_event: dict) -> _RecordingEvent:
    receiver.handler(_signed_request(slack_event), None)
    event = _RecordingEvent(_handoff(transport))
    worker.handler(event, None)
    return event


# --- The contract ------------------------------------------------------------


def test_the_worker_reads_only_keys_the_receiver_emits(transport, commands, slack):
    """The test that catches drift.

    Every key the worker reaches for must be one the receiver sends. If the
    worker grows a read for, say, `team_id`, this fails immediately rather
    than in production, where `.get` would hand it an empty string and the
    symptom would surface somewhere else entirely.
    """
    event = _round_trip(transport, _mention())

    assert event.accessed <= set(event.keys()), (
        f"worker read keys the receiver does not send: {event.accessed - set(event.keys())}"
    )


def test_the_receiver_sends_no_key_the_worker_ignores(transport, commands, slack):
    """The other direction, and the softer of the two.

    An unread key is dead weight rather than a bug, but it is usually the
    fossil of a removed feature. `channel_type` is the current one: the
    receiver sends it, the worker has never read it.
    """
    event = _round_trip(transport, _mention())

    assert set(event.keys()) - event.accessed == {"channel_type"}


def test_the_handoff_survives_a_real_json_round_trip(transport, commands, slack):
    """Bytes out, dict in, no exception, and a reply posted."""
    _round_trip(transport, _mention())

    assert len(commands) == 1
    assert len(slack.payloads("chat.postMessage")) == 1


def test_the_slack_coordinates_survive(transport, commands, slack):
    """Channel and message timestamp reach the worker's own Slack calls, so
    the reaction swap lands on the message the user actually sent."""
    _round_trip(transport, _mention())

    assert slack.payloads("reactions.remove")[0]["channel"] == CHANNEL
    assert slack.payloads("reactions.remove")[0]["timestamp"] == TS
    assert slack.payloads("reactions.add")[0]["timestamp"] == TS


def test_the_user_identity_survives(transport, commands, slack):
    """The receiver's `user` becomes the worker's `user_id`, and RBAC resolves
    a role from it — a rename on either side would silently make every request
    anonymous and default-deny."""
    _round_trip(transport, _mention())

    assert commands[0].user_id == USER


def test_text_crosses_raw_and_is_stripped_once_on_arrival(transport, commands, slack):
    """The division of labour, end to end: the front door does not interpret
    content, and the worker strips mentions exactly once."""
    event = _round_trip(transport, _mention())

    assert event["text"] == f"<@{BOT}> qualify the Meridian renewal"
    assert commands[0].text == "qualify the Meridian renewal"


def test_a_top_level_mention_starts_its_own_thread(transport, commands, slack):
    """No `thread_ts` on the Slack event; the receiver falls back to `ts`, and
    the worker replies there, which is what starts the thread."""
    _round_trip(transport, _mention())

    assert slack.payloads("chat.postMessage")[0]["thread_ts"] == TS


def test_a_threaded_mention_replies_in_its_parent_thread(transport, commands, slack):
    """The fallback must not overwrite a real parent; a reply landing outside
    the thread it was asked in is the visible symptom."""
    _round_trip(transport, _mention(thread_ts=PARENT_TS))

    payload = slack.payloads("chat.postMessage")[0]
    assert payload["thread_ts"] == PARENT_TS
    assert payload["channel"] == CHANNEL


def test_a_dm_crosses_the_same_way_as_a_mention(transport, commands, slack):
    """message.im is the other entry point and uses a different branch of the
    receiver's filter; the payload it produces must be identical in shape."""
    event = _round_trip(
        transport, _mention(type="message", channel_type="im", text="qualify the renewal")
    )

    assert event.accessed <= set(event.keys())
    assert commands[0].user_id == USER
    assert commands[0].text == "qualify the renewal"
