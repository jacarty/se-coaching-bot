"""Reaper Lambda: the apology for a failure that preceded the worker's code.

Case 3 of the worker's failure contract (JAM-293). The worker's try/finally
resolves the eyes for anything that happens inside its handler. What it
cannot resolve is a failure that happened before its handler was entered: an
async delivery failure, an init error while the runtime was importing the
module, or a throttle that exhausts Lambda's retries. In those cases the
receiver's eyes reaction sits on the user's message forever, and the user
believes the assistant is still working. That is a worse outcome than an
error, because an error prompts a retry and a hanging reaction does not.

Lambda's async on-failure destination routes those invocations to an SQS
queue; this function drains it. The apology comes from a different Lambda
precisely because the first one never ran, and it carries the narrowest
credentials in the project: a Slack token and nothing else. No Bedrock, no
Knowledge Base, no SSM, no corpus. There is nothing left to compute at this
point, so there is nothing to grant.

The reaper stays dumb, on purpose. A cold-start init failure has no reason
written into the event that a user could act on, so a reaper that promised
detail would be inventing it a good share of the time. It swaps the reaction,
posts one honest sentence, and writes the real story to CloudWatch where the
requestId joins this record to the worker's own log stream.

It also never raises. An exception would return the message to the queue and
every redelivery would re-run the reaction swap before failing again; with
the queue's deliberately short retention that is churn without a better
chance of success. Slack failures get the same bounded retry the worker uses;
a message that cannot be parsed is logged and dropped.

Stdlib plus the runtime's boto3, like the receiver: no layer, no staging,
zips straight from src/reaper/. The Slack helper below is copied from its
siblings rather than shared, deliberately — three handlers that each depend
on nothing are worth more here than twenty deduplicated lines and a build
step the receiver does not currently need.
"""

import json
import logging
import os
import time
import urllib.request

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

BOT_TOKEN_ARN = os.environ["SLACK_BOT_TOKEN_ARN"]

# One sentence, no detail, no echo of the request. The request text is in the
# envelope and repeating it is the obvious way to seem helpful; it is also the
# one path in the system where that text has passed no redaction at all,
# because the gateway never ran.
APOLOGY = (
    "\N{CROSS MARK} Something went wrong before I could start on that, so I "
    "haven't answered it. Please try again; if it keeps happening, the "
    "details are in my logs."
)

_secrets = boto3.client("secretsmanager")
_secret_cache: dict[str, str] = {}


def _get_secret(arn: str) -> str:
    """Fetch and cache a secret for the lifetime of the execution environment."""
    if arn not in _secret_cache:
        _secret_cache[arn] = _secrets.get_secret_value(SecretId=arn)["SecretString"]
    return _secret_cache[arn]


def _slack_api(method: str, payload: dict) -> dict:
    """Minimal Slack Web API call; urllib keeps the reaper dependency-free."""
    request = urllib.request.Request(
        f"https://slack.com/api/{method}",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {_get_secret(BOT_TOKEN_ARN)}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        return json.loads(response.read())


def _react(method: str, channel: str, ts: str, name: str) -> None:
    """Non-fatal by construction: the posted sentence is the real signal."""
    try:
        result = _slack_api(method, {"channel": channel, "timestamp": ts, "name": name})
        if not result.get("ok") and result.get("error") not in ("already_reacted", "no_reaction"):
            logger.warning("%s(%s) rejected: %s", method, name, result.get("error"))
    except Exception:
        logger.exception("%s(%s) failed", method, name)


def _post_with_retry(payload: dict, attempts: int = 3) -> bool:
    """Three attempts, 0.5s/1s. The same bounded retry the worker uses.

    Exponential rather than flat: a flat retry against a rate limit spends the
    budget faster without improving the odds. Beyond three the failure is
    Slack-side or network-side and unfixable from here, and the reaction swap
    attempted above may already have signalled the outcome.
    """
    for attempt in range(attempts):
        try:
            result = _slack_api("chat.postMessage", payload)
            if result.get("ok"):
                return True
            logger.warning("apology rejected (attempt %d): %s", attempt + 1, result.get("error"))
        except Exception:
            logger.exception("apology post failed (attempt %d)", attempt + 1)
        if attempt < attempts - 1:
            time.sleep(0.5 * (2**attempt))
    logger.error("apology could not be posted after %d attempts", attempts)
    return False


def _reap(envelope: dict) -> None:
    """Resolve one abandoned invocation.

    Order is load-bearing. SQS delivers at least once, so a redelivery re-runs
    everything here; the two reaction calls tolerate already_reacted and
    no_reaction and are effectively idempotent, while a second post is a
    visible duplicate. Posting last keeps the only non-idempotent step in the
    smallest window.
    """
    context = envelope.get("requestContext") or {}

    # The operator's record, written before any Slack work, so it survives
    # even if everything below fails. requestId is what joins this line to the
    # worker's own log stream.
    logger.error(
        "reaping abandoned worker invocation: request_id=%s condition=%s attempts=%s error=%r",
        context.get("requestId", "unknown"),
        context.get("condition", "unknown"),
        context.get("approximateInvokeCount", "unknown"),
        envelope.get("responsePayload"),
    )

    payload = envelope.get("requestPayload")
    if not isinstance(payload, dict):
        logger.error("no requestPayload in destination envelope; nothing to reap")
        return

    channel = payload.get("channel", "")
    ts = payload.get("ts", "")
    if not channel or not ts:
        # Without a channel and a message timestamp there is no reaction to
        # swap and nowhere to post: the apology has no address.
        logger.error("requestPayload has no Slack coordinates; nothing to reap")
        return

    _react("reactions.remove", channel, ts, "eyes")
    _react("reactions.add", channel, ts, "x")
    _post_with_retry(
        {"channel": channel, "thread_ts": payload.get("thread_ts") or ts, "text": APOLOGY}
    )


def handler(event: dict, _context) -> None:
    for record in event.get("Records") or []:
        try:
            _reap(json.loads(record.get("body", "")))
        except Exception:
            # Per-record isolation. A malformed neighbour must not cost a
            # reapable event its apology, and retrying an unparseable message
            # accomplishes nothing but churn against the queue's retention.
            logger.exception("could not reap message %s", record.get("messageId", "unknown"))
