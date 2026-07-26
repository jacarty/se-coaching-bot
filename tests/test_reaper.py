"""Tests for the reaper Lambda: the apology for a failure nobody could report.

Written before the handler, so the first run fails at import. That is the
point: the reaper is the only genuinely new code in JAM-293, and it is the
one place in this issue where the repo's test-first method applies literally
rather than as characterisation of something already shipped.

What the reaper exists for: the worker resolves its own eyes for anything
that happens inside its handler, but it cannot apologise for a failure that
preceded its code — an async delivery failure, an init error before the
handler is entered, a throttle that exhausts Lambda's retries. In those cases
the receiver's 👀 sits on the user's message forever and the user believes
the bot is still working. That is worse than an error, because an error
prompts a retry and a hanging reaction does not.

The assertions divide in two. Most check that a failure the worker never saw
still reaches the user as a visible outcome. The rest check that the reaper
stays dumb: a cold-start init error carries no reason a user could act on, so
anything the reaper said beyond a generic apology would be invention.
"""

import json
import logging

import pytest

import reaper
from tests.fakes import FakeSlack

USER = "U07S3ENG01"
BOT = "U07BOTC0DE"
CHANNEL = "C07DEALR00M"
TS = "1700000000.000100"
PARENT_TS = "1699999999.000001"

# A realistic init failure: the worker's layer failed to attach, so the
# handler was never entered and nothing inside it could have run.
INIT_ERROR = {
    "errorType": "Runtime.ImportModuleError",
    "errorMessage": "Unable to import module 'worker': No module named 'pydantic'",
}


# --- Fixtures ----------------------------------------------------------------


class _FakeSecrets:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def get_secret_value(self, SecretId: str) -> dict:
        # Capitalised parameter because that is the keyword boto3 is called with.
        self.calls.append(SecretId)
        return {"SecretString": "xoxb-test-token"}


@pytest.fixture
def slack(monkeypatch) -> FakeSlack:
    fake = FakeSlack()
    monkeypatch.setattr(reaper, "_slack_api", fake)
    return fake


@pytest.fixture
def secrets(monkeypatch) -> _FakeSecrets:
    fake = _FakeSecrets()
    monkeypatch.setattr(reaper, "_secrets", fake)
    return fake


@pytest.fixture
def sleeps(monkeypatch) -> list[float]:
    recorded: list[float] = []
    monkeypatch.setattr(reaper.time, "sleep", recorded.append)
    return recorded


@pytest.fixture(autouse=True)
def _isolate(slack, secrets, sleeps):
    reaper._secret_cache.clear()
    yield
    reaper._secret_cache.clear()


# --- Helpers -----------------------------------------------------------------


def _worker_event(**overrides) -> dict:
    """The payload the receiver handed to the worker, as it appears in the
    destination envelope's requestPayload."""
    payload = {
        "text": f"<@{BOT}> qualify the Meridian renewal",
        "user_id": USER,
        "channel": CHANNEL,
        "ts": TS,
        "thread_ts": TS,
        "channel_type": "im",
    }
    payload.update(overrides)
    return payload


def _envelope(request_payload=None, condition="RetriesExhausted") -> dict:
    """Lambda's async on-failure destination envelope.

    Richer than a plain dead-letter queue message, which carries the original
    event alone: this also names why the invocation was abandoned and how many
    attempts it took, which is what makes the CloudWatch trail navigable.
    """
    envelope = {
        "version": "1.0",
        "timestamp": "2026-07-25T12:00:00.000Z",
        "requestContext": {
            "requestId": "8ea1f7c2-0d61-4a35-9c2e-2f5b6d1a0e77",
            "functionArn": "arn:aws:lambda:eu-west-1:000000000000:function:se-coach-worker",
            "condition": condition,
            "approximateInvokeCount": 3,
        },
        "responseContext": {"statusCode": 200, "functionError": "Unhandled"},
        "responsePayload": INIT_ERROR,
    }
    if request_payload is not None:
        envelope["requestPayload"] = request_payload
    return envelope


def _sqs(*envelopes, bodies=None) -> dict:
    """An SQS event source mapping delivery. `bodies` injects raw strings for
    the malformed-record cases."""
    records = [{"messageId": f"m{i}", "body": json.dumps(e)} for i, e in enumerate(envelopes)]
    records += [{"messageId": f"raw{i}", "body": b} for i, b in enumerate(bodies or [])]
    return {"Records": records}


def _posted(slack: FakeSlack) -> str:
    return slack.payloads("chat.postMessage")[-1]["text"]


# --- The apology -------------------------------------------------------------


def test_a_failed_invocation_becomes_a_visible_outcome(slack):
    """The whole purpose: a worker that never ran still ends with the user
    knowing it never ran."""
    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert slack.methods == ["reactions.remove", "reactions.add", "chat.postMessage"]


def test_the_eyes_are_swapped_for_the_failure_reaction(slack):
    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert slack.payloads("reactions.remove")[0] == {
        "channel": CHANNEL,
        "timestamp": TS,
        "name": "eyes",
    }
    assert slack.payloads("reactions.add")[0] == {
        "channel": CHANNEL,
        "timestamp": TS,
        "name": "x",
    }


def test_the_apology_lands_in_the_original_thread(slack):
    reaper.handler(_sqs(_envelope(_worker_event(thread_ts=PARENT_TS))), None)

    payload = slack.payloads("chat.postMessage")[0]
    assert payload["channel"] == CHANNEL
    assert payload["thread_ts"] == PARENT_TS


def test_thread_ts_falls_back_to_ts(slack):
    payload = _worker_event()
    del payload["thread_ts"]

    reaper.handler(_sqs(_envelope(payload)), None)

    assert slack.payloads("chat.postMessage")[0]["thread_ts"] == TS


def test_the_reaper_stays_dumb(slack):
    """It does not report which command failed or why.

    An init error has no reason written into the event that a user could act
    on, so a reaper that promised detail would be inventing it a good share of
    the time. The operator gets the real story from CloudWatch; the user gets
    an honest sentence.
    """
    reaper.handler(_sqs(_envelope(_worker_event())), None)

    reply = _posted(slack)
    assert "ImportModuleError" not in reply
    assert "pydantic" not in reply
    assert "arn:aws:lambda" not in reply
    assert "8ea1f7c2" not in reply


def test_the_apology_does_not_echo_the_users_request(slack):
    """The request text is in the envelope, and repeating it would be the
    obvious way to seem helpful. It is also the one thing guaranteed to have
    passed no redaction on this path, because the gateway never ran."""
    payload = _worker_event(text="Meridian renewal, contact 07700 900123")

    reaper.handler(_sqs(_envelope(payload)), None)

    assert "07700 900123" not in _posted(slack)
    assert "Meridian" not in _posted(slack)


@pytest.mark.parametrize("condition", ["RetriesExhausted", "EventAgeExceeded"])
def test_both_abandonment_conditions_are_reaped(slack, condition):
    """Retries exhausted and max event age reached arrive through the same
    destination and mean the same thing to the user."""
    reaper.handler(_sqs(_envelope(_worker_event(), condition=condition)), None)

    assert len(slack.payloads("chat.postMessage")) == 1


def test_the_failure_context_is_logged_for_the_operator(caplog):
    """The reaper is silent to the user about the cause and loud about it in
    CloudWatch; the requestId is what joins this record to the worker's own
    log stream."""
    caplog.set_level(logging.ERROR)

    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert "8ea1f7c2-0d61-4a35-9c2e-2f5b6d1a0e77" in caplog.text
    assert "RetriesExhausted" in caplog.text


# --- Nothing to reap ---------------------------------------------------------


def test_a_malformed_body_is_logged_and_dropped(slack, caplog):
    """Retrying an unparseable message accomplishes nothing but churn, and the
    queue's short retention means it would churn for the whole window."""
    caplog.set_level(logging.ERROR)

    reaper.handler(_sqs(bodies=["not json at all"]), None)

    assert slack.calls == []


def test_an_envelope_without_a_request_payload_is_dropped(slack):
    reaper.handler(_sqs(_envelope()), None)

    assert slack.calls == []


@pytest.mark.parametrize("missing", ["channel", "ts"])
def test_a_payload_without_slack_coordinates_is_dropped(slack, missing):
    """Without a channel and a message timestamp there is no reaction to swap
    and nowhere to post; the apology has no address."""
    payload = _worker_event()
    del payload[missing]

    reaper.handler(_sqs(_envelope(payload)), None)

    assert slack.calls == []


def test_an_empty_delivery_is_a_no_op(slack):
    reaper.handler({"Records": []}, None)

    assert slack.calls == []


# --- Batch behaviour ---------------------------------------------------------


def test_every_record_in_a_batch_is_reaped(slack):
    """batch_size is 1 in Terraform, so a batch is the exceptional case rather
    than the normal one; it should still not lose events if that changes."""
    other = _worker_event(channel="C07OTHER001", ts="1700000000.000200")

    reaper.handler(_sqs(_envelope(_worker_event()), _envelope(other)), None)

    assert len(slack.payloads("chat.postMessage")) == 2


def test_one_bad_record_does_not_stop_the_next(slack):
    """Per-record isolation. A malformed neighbour must not cost a reapable
    event its apology."""
    event = _sqs(_envelope(_worker_event()), bodies=["not json at all"])
    event["Records"].reverse()  # the bad one first

    reaper.handler(event, None)

    assert len(slack.payloads("chat.postMessage")) == 1


# --- Resilience --------------------------------------------------------------


def test_the_reaper_never_raises(slack):
    """An exception would return the message to the queue, and every
    redelivery would re-run the reaction swap before failing again. With a
    short retention that is a lot of churn for no extra chance of success."""
    slack.script["chat.postMessage"] = [RuntimeError("connection reset")] * 3
    slack.script["reactions.add"] = [RuntimeError("connection reset")]

    assert reaper.handler(_sqs(_envelope(_worker_event())), None) is None


def test_the_apology_post_is_retried_with_backoff(slack, sleeps):
    """Same bounded retry as the worker's Case 2; the reaper is the last line,
    so its one message is worth three attempts."""
    slack.script["chat.postMessage"] = [
        {"ok": False, "error": "rate_limited"},
        RuntimeError("connection reset"),
        {"ok": True},
    ]

    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert len(slack.payloads("chat.postMessage")) == 3
    assert sleeps == [0.5, 1.0]


def test_exhausted_post_retries_give_up_honestly(slack, sleeps, caplog):
    caplog.set_level(logging.ERROR)
    slack.script["chat.postMessage"] = [{"ok": False, "error": "rate_limited"}] * 3

    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert len(slack.payloads("chat.postMessage")) == 3
    assert sleeps == [0.5, 1.0]


@pytest.mark.parametrize(
    "outcome",
    [
        pytest.param({"ok": False, "error": "no_reaction"}, id="slack-says-no"),
        pytest.param(RuntimeError("connection reset"), id="call-raises"),
    ],
)
@pytest.mark.parametrize("method", ["reactions.remove", "reactions.add"])
def test_a_failing_reaction_does_not_cost_the_apology(slack, method, outcome):
    """The reaction swap is the nicer signal; the posted sentence is the one
    that actually tells the user what happened."""
    slack.script[method] = [outcome]

    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert len(slack.payloads("chat.postMessage")) == 1


def test_the_post_is_the_last_thing_attempted(slack):
    """Deliberate ordering, for the redelivery case. SQS is at-least-once, and
    the reactions are idempotent (`already_reacted` and `no_reaction` are
    tolerated) while a second post is a visible duplicate. Doing the post last
    keeps the only non-idempotent step in the smallest possible window.
    """
    reaper.handler(_sqs(_envelope(_worker_event())), None)

    assert slack.methods[-1] == "chat.postMessage"


def test_the_bot_token_is_cached(secrets):
    """Tested at `_get_secret` rather than through the handler: the token is
    only read inside `_slack_api`, which the fixtures replace wholesale, so a
    handler-level assertion would pass on zero fetches and prove nothing."""
    assert reaper._get_secret(reaper.BOT_TOKEN_ARN) == "xoxb-test-token"
    reaper._get_secret(reaper.BOT_TOKEN_ARN)

    assert secrets.calls == [reaper.BOT_TOKEN_ARN]
