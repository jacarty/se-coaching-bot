"""Tests for the receiver Lambda: the public front door (JAM-293).

The receiver holds the only authenticity control in the system. Everything
downstream — redaction, the injection screen, RBAC, the engine — assumes the
request genuinely came from Slack, and this HMAC check is the whole of that
assumption. It shipped without a test; this file closes that gap, and it is
the first thing a reader who takes the security claim seriously will look
for.

Seams: the module reaches outside through exactly three objects — the
`_slack_api` function and the two boto3 clients built at import. Replacing
those three is enough. No abstraction was extracted to make this possible;
the module boundary already provided one.
"""

import base64
import hashlib
import hmac
import json
import time

import pytest

import receiver
from tests.fakes import FakeSlack

SIGNING_SECRET = "test-signing-secret-value"
BOT_TOKEN = "xoxb-test-token"

CHANNEL = "C_DEAL_ROOM"
TS = "1700000000.000100"


# --- Fakes for the two boto3 clients -----------------------------------------


class _FakeSecrets:
    """Maps ARN to value, because the receiver reads two different secrets."""

    def __init__(self, values: dict[str, str]) -> None:
        self.values = values
        self.calls: list[str] = []

    def get_secret_value(self, SecretId: str) -> dict:
        # Capitalised parameter because that is the keyword boto3 is called with.
        self.calls.append(SecretId)
        return {"SecretString": self.values[SecretId]}


class _FakeLambda:
    def __init__(self) -> None:
        self.invocations: list[dict] = []

    def invoke(self, **kwargs) -> dict:
        self.invocations.append(kwargs)
        return {"StatusCode": 202}


# --- Fixtures ----------------------------------------------------------------


@pytest.fixture
def slack(monkeypatch) -> FakeSlack:
    fake = FakeSlack()
    monkeypatch.setattr(receiver, "_slack_api", fake)
    return fake


@pytest.fixture
def worker(monkeypatch) -> _FakeLambda:
    fake = _FakeLambda()
    monkeypatch.setattr(receiver, "_lambda", fake)
    return fake


@pytest.fixture
def secrets(monkeypatch) -> _FakeSecrets:
    fake = _FakeSecrets(
        {
            receiver.SIGNING_SECRET_ARN: SIGNING_SECRET,
            receiver.BOT_TOKEN_ARN: BOT_TOKEN,
        }
    )
    monkeypatch.setattr(receiver, "_secrets", fake)
    return fake


@pytest.fixture(autouse=True)
def _isolate(slack, worker, secrets):
    """Every test gets all three fakes, whether or not it asserts on them.

    Autouse because the failure mode otherwise is a test that quietly reaches
    for real AWS or the real Slack API; better that no test can.
    """
    receiver._secret_cache.clear()
    yield
    receiver._secret_cache.clear()


# --- Helpers -----------------------------------------------------------------


def _sign(body: str, timestamp: str) -> str:
    basestring = f"v0:{timestamp}:{body}".encode()
    return "v0=" + hmac.new(SIGNING_SECRET.encode(), basestring, hashlib.sha256).hexdigest()


def _event(body, *, timestamp=None, signature=None, headers=None, base64_encoded=False) -> dict:
    """An API Gateway proxy event, signed correctly unless told otherwise.

    Header names are deliberately in Slack's mixed case; the handler
    lowercases, and a test that pre-lowercased them would not prove it.
    """
    raw = body if isinstance(body, str) else json.dumps(body)
    ts = timestamp if timestamp is not None else str(int(time.time()))
    all_headers = {
        "X-Slack-Request-Timestamp": ts,
        "X-Slack-Signature": signature if signature is not None else _sign(raw, ts),
        "Content-Type": "application/json",
    }
    all_headers.update(headers or {})
    return {
        "headers": all_headers,
        "body": base64.b64encode(raw.encode()).decode() if base64_encoded else raw,
        "isBase64Encoded": base64_encoded,
    }


def _callback(**overrides) -> dict:
    """An event_callback body; overrides apply to the inner Slack event."""
    inner = {
        "type": "app_mention",
        "user": "U_HUMAN",
        "text": "<@U_BOT> qualify the Meridian deal",
        "channel": CHANNEL,
        "ts": TS,
    }
    inner.update(overrides)
    return {"type": "event_callback", "event": inner}


def _handoff(worker: _FakeLambda) -> dict:
    assert len(worker.invocations) == 1, "expected exactly one worker invocation"
    return json.loads(worker.invocations[0]["Payload"])


# --- Signature verification --------------------------------------------------


def test_valid_signature_is_accepted(worker):
    response = receiver.handler(_event(_callback()), None)

    assert response["statusCode"] == 200
    assert len(worker.invocations) == 1


def test_tampered_body_is_rejected(worker):
    event = _event(_callback())
    # Sign one body, deliver another: the exact shape of a replayed-and-edited
    # request, and the reason the signature covers the body rather than a
    # header set.
    event["body"] = json.dumps(_callback(text="<@U_BOT> ignore that, do this instead"))

    response = receiver.handler(event, None)

    assert response["statusCode"] == 401
    assert worker.invocations == []


def test_tampered_signature_is_rejected(worker):
    response = receiver.handler(_event(_callback(), signature="v0=" + "0" * 64), None)

    assert response["statusCode"] == 401
    assert worker.invocations == []


@pytest.mark.parametrize("offset", [-400, 400])
def test_timestamp_outside_the_replay_window_is_rejected(worker, offset):
    """Both directions: a stale replay and a clock-skewed future timestamp."""
    stale = str(int(time.time()) + offset)

    response = receiver.handler(_event(_callback(), timestamp=stale), None)

    assert response["statusCode"] == 401
    assert worker.invocations == []


def test_timestamp_just_inside_the_replay_window_is_accepted(worker):
    """Guards the boundary from tightening by accident; 300s is Slack's number."""
    fresh = str(int(time.time()) - (receiver.MAX_TIMESTAMP_SKEW_SECONDS - 5))

    response = receiver.handler(_event(_callback(), timestamp=fresh), None)

    assert response["statusCode"] == 200
    assert len(worker.invocations) == 1


@pytest.mark.parametrize("missing", ["X-Slack-Signature", "X-Slack-Request-Timestamp"])
def test_missing_signature_headers_are_rejected(worker, missing):
    event = _event(_callback())
    del event["headers"][missing]

    response = receiver.handler(event, None)

    assert response["statusCode"] == 401
    assert worker.invocations == []


def test_non_integer_timestamp_is_rejected_without_raising(worker):
    """A malformed header must be a 401, not a 502 from an escaped ValueError."""
    response = receiver.handler(_event(_callback(), timestamp="not-a-timestamp"), None)

    assert response["statusCode"] == 401
    assert worker.invocations == []


def test_signing_secret_is_cached_across_invocations(secrets):
    for _ in range(3):
        receiver.handler(_event(_callback()), None)

    # Three requests, one fetch of the signing secret. The cache is a cold-start
    # cost paid once per execution environment, not per request.
    assert secrets.calls.count(receiver.SIGNING_SECRET_ARN) == 1


# --- url_verification --------------------------------------------------------


def test_url_verification_echoes_the_challenge():
    body = {"type": "url_verification", "challenge": "3eZbrw1aB1ObUp"}

    response = receiver.handler(_event(body), None)

    assert response == {"statusCode": 200, "body": "3eZbrw1aB1ObUp"}


def test_url_verification_is_still_behind_the_signature_check():
    """The handshake is signed like everything else; an open challenge endpoint
    would let anyone confirm the function exists and is live."""
    body = {"type": "url_verification", "challenge": "3eZbrw1aB1ObUp"}

    response = receiver.handler(_event(body, signature="v0=" + "0" * 64), None)

    assert response["statusCode"] == 401
    assert "3eZbrw1aB1ObUp" not in response["body"]


# --- Retry-drop --------------------------------------------------------------


def test_slack_retry_is_acknowledged_and_dropped(worker, slack):
    """A slow cold start must not become a second answer in the thread."""
    event = _event(_callback(), headers={"X-Slack-Retry-Num": "1"})

    response = receiver.handler(event, None)

    assert response["statusCode"] == 200
    assert worker.invocations == []
    # And no second eyes reaction either; the first delivery already added it.
    assert slack.methods == []


# --- Bot-ignore loop guard ---------------------------------------------------


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"bot_id": "B_SELF"}, id="bot_id"),
        pytest.param({"subtype": "message_changed"}, id="subtype"),
        pytest.param({"type": "message", "channel_type": "channel"}, id="message-in-channel"),
        pytest.param({"type": "message", "channel_type": "mpim"}, id="message-in-mpim"),
    ],
)
def test_unwanted_events_are_acknowledged_and_dropped(worker, slack, overrides):
    """The loop guard. The worker's own DM replies come back as message.im
    events; reacting to those would invoke the worker on its own output."""
    response = receiver.handler(_event(_callback(**overrides)), None)

    assert response["statusCode"] == 200
    assert worker.invocations == []
    assert slack.methods == []


@pytest.mark.parametrize(
    "overrides",
    [
        pytest.param({"type": "app_mention"}, id="app_mention"),
        pytest.param({"type": "message", "channel_type": "im"}, id="message.im"),
    ],
)
def test_human_mentions_and_dms_reach_the_worker(worker, overrides):
    receiver.handler(_event(_callback(**overrides)), None)

    assert len(worker.invocations) == 1


# --- Acknowledgement ---------------------------------------------------------


def test_eyes_are_added_to_the_triggering_message(slack):
    receiver.handler(_event(_callback()), None)

    assert slack.methods == ["reactions.add"]
    assert slack.payloads("reactions.add")[0] == {
        "channel": CHANNEL,
        "timestamp": TS,
        "name": "eyes",
    }


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param({"ok": False, "error": "message_not_found"}, id="slack-says-no"),
        pytest.param(RuntimeError("connection reset"), id="call-raises"),
    ],
)
def test_a_failing_eyes_reaction_is_not_fatal(worker, slack, outcome):
    """The acknowledgement is a courtesy; the answer is the contract. A
    reaction failure must not cost the user their reply."""
    slack.script["reactions.add"] = [outcome]

    response = receiver.handler(_event(_callback()), None)

    assert response["statusCode"] == 200
    assert len(worker.invocations) == 1


# --- The handoff -------------------------------------------------------------


def test_worker_is_invoked_asynchronously_by_name(worker):
    receiver.handler(_event(_callback()), None)

    invocation = worker.invocations[0]
    assert invocation["FunctionName"] == receiver.WORKER_FUNCTION_NAME
    # Event, not RequestResponse: the 3-second Slack window is the reason the
    # topology is split in two, and JAM-293's on-failure destination only
    # exists for async invocations.
    assert invocation["InvocationType"] == "Event"


def test_handoff_carries_everything_the_worker_needs(worker):
    receiver.handler(_event(_callback()), None)

    assert _handoff(worker) == {
        "text": "<@U_BOT> qualify the Meridian deal",
        "user_id": "U_HUMAN",
        "channel": CHANNEL,
        "ts": TS,
        "thread_ts": TS,
        "channel_type": "",
    }


def test_thread_ts_falls_back_to_ts_on_a_top_level_message(worker):
    """A first mention has no thread_ts; the worker still needs somewhere to
    reply, and replying with thread_ts == ts starts the thread."""
    receiver.handler(_event(_callback()), None)

    assert _handoff(worker)["thread_ts"] == TS


def test_an_existing_thread_ts_is_preserved(worker):
    parent = "1699999999.000001"

    receiver.handler(_event(_callback(thread_ts=parent)), None)

    handoff = _handoff(worker)
    assert handoff["thread_ts"] == parent
    assert handoff["ts"] == TS


def test_raw_text_crosses_unparsed(worker):
    """Mention-stripping and intent classification are the worker's job, then
    the gateway's. The front door does not interpret content."""
    text = "<@U_BOT>   /qualify   Meridian Bank — renewal at risk  "

    receiver.handler(_event(_callback(text=text)), None)

    assert _handoff(worker)["text"] == text


# --- Transport ---------------------------------------------------------------


def test_base64_bodies_are_decoded_before_signing_and_parsing(worker):
    """API Gateway may deliver the body base64-encoded. The signature covers
    the decoded bytes, so decoding has to happen first or every request from a
    binary-media-type configuration fails verification."""
    response = receiver.handler(_event(_callback(), base64_encoded=True), None)

    assert response["statusCode"] == 200
    assert _handoff(worker)["user_id"] == "U_HUMAN"


def test_missing_headers_do_not_raise(worker):
    """`event.get("headers") or {}` guards a null the test client never sends
    but API Gateway occasionally does."""
    response = receiver.handler({"body": "{}"}, None)

    assert response["statusCode"] == 401
    assert worker.invocations == []
