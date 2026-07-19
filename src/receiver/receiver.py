"""Receiver Lambda: the public front door, on the Slack Events API.

The bot is addressed by @mention in a channel (app_mention) or by talking to
it in a DM (message.im). Both arrive here as signed JSON events. The receiver
verifies the signature, adds the eyes reaction to the triggering message,
async-invokes the worker, and returns 200 inside Slack's 3-second window.
Holds the signing secret and the bot token; deliberately has no Bedrock, KB,
SSM, or corpus access (JAM-62 topology).

Stdlib plus the runtime's boto3 only. No third-party dependencies, no layer,
and that should stay true: the moment this file needs a package, something
that belongs in the worker has leaked forward.

Unlike slash commands, mentions and DMs are real channel messages with a ts,
so the eyes acknowledgement is a literal reaction on the user's message, as
JAM-62 describes. The worker resolves it by swapping the reaction and
replying in-thread.

Events API mechanics handled here, in order:
  1. url_verification: Slack's one-time challenge when the Request URL is
     saved in the app config; echo the challenge back.
  2. Retry-drop: Slack retries events it thinks were not acknowledged in
     time (X-Slack-Retry-Num). A slow cold start must not become a second
     worker invocation, so retries are acknowledged and dropped.
  3. Bot-ignore: the worker's own replies in a DM come back as message.im
     events. Reacting to those would invoke the worker on its own output,
     which is an infinite loop with an AWS bill. Anything with a bot_id or a
     message subtype is acknowledged and dropped.
"""

import base64
import hashlib
import hmac
import json
import logging
import os
import time
import urllib.request

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SIGNING_SECRET_ARN = os.environ["SLACK_SIGNING_SECRET_ARN"]
BOT_TOKEN_ARN = os.environ["SLACK_BOT_TOKEN_ARN"]
WORKER_FUNCTION_NAME = os.environ["WORKER_FUNCTION_NAME"]

# Slack's replay-protection window, per their signature verification docs.
MAX_TIMESTAMP_SKEW_SECONDS = 300

_secrets = boto3.client("secretsmanager")
_lambda = boto3.client("lambda")
_secret_cache: dict[str, str] = {}

OK = {"statusCode": 200, "body": ""}


def _get_secret(arn: str) -> str:
    """Fetch and cache a secret for the lifetime of the execution environment."""
    if arn not in _secret_cache:
        _secret_cache[arn] = _secrets.get_secret_value(SecretId=arn)["SecretString"]
    return _secret_cache[arn]


def _verify_signature(headers: dict[str, str], raw_body: str) -> bool:
    """Slack v0 HMAC check: reject stale timestamps, then constant-time compare."""
    timestamp = headers.get("x-slack-request-timestamp", "")
    provided = headers.get("x-slack-signature", "")
    if not timestamp or not provided:
        return False

    try:
        if abs(time.time() - int(timestamp)) > MAX_TIMESTAMP_SKEW_SECONDS:
            return False
    except ValueError:
        return False

    basestring = f"v0:{timestamp}:{raw_body}"
    secret = _get_secret(SIGNING_SECRET_ARN)
    expected = "v0=" + hmac.new(secret.encode(), basestring.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, provided)


def _slack_api(method: str, payload: dict) -> dict:
    """Minimal Slack Web API call; urllib keeps the receiver dependency-free."""
    request = urllib.request.Request(
        f"https://slack.com/api/{method}",
        data=json.dumps(payload).encode(),
        headers={
            "Authorization": f"Bearer {_get_secret(BOT_TOKEN_ARN)}",
            "Content-Type": "application/json; charset=utf-8",
        },
    )
    with urllib.request.urlopen(request, timeout=3) as response:
        return json.loads(response.read())


def _add_eyes(channel: str, ts: str) -> None:
    """React to the triggering message. Non-fatal: the worker replies either way."""
    try:
        result = _slack_api("reactions.add", {"channel": channel, "timestamp": ts, "name": "eyes"})
        # already_reacted means a duplicate delivery beat us here; harmless.
        if not result.get("ok") and result.get("error") != "already_reacted":
            logger.warning("eyes reaction rejected by Slack: %s", result.get("error"))
    except Exception:
        logger.exception("eyes reaction failed")


def _wanted(event: dict) -> bool:
    """True only for a human's mention or DM; everything else is dropped."""
    if event.get("bot_id") or event.get("subtype"):
        return False
    if event.get("type") == "app_mention":
        return True
    return event.get("type") == "message" and event.get("channel_type") == "im"


def handler(event: dict, _context) -> dict:
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}

    raw_body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw_body = base64.b64decode(raw_body).decode()

    # Authenticity is this HMAC check, not the (necessarily open) API route.
    # Everything Slack sends, the challenge included, is signed.
    if not _verify_signature(headers, raw_body):
        logger.warning("signature verification failed")
        return {"statusCode": 401, "body": ""}

    body = json.loads(raw_body)

    # One-time handshake when the Request URL is saved in the Slack console.
    if body.get("type") == "url_verification":
        return {"statusCode": 200, "body": body.get("challenge", "")}

    # Idempotency: a slow first attempt must not become a second invocation.
    if "x-slack-retry-num" in headers:
        logger.info("dropping Slack retry %s", headers["x-slack-retry-num"])
        return OK

    slack_event = body.get("event") or {}
    if not _wanted(slack_event):
        return OK

    channel = slack_event.get("channel", "")
    ts = slack_event.get("ts", "")

    _add_eyes(channel, ts)

    # Hand off everything the worker needs; it has no access to the original
    # HTTP request and must not need one. Raw text goes across as-is: parsing
    # (mention-stripping, command keyword) is the worker's job, and later the
    # gateway's, not the front door's.
    _lambda.invoke(
        FunctionName=WORKER_FUNCTION_NAME,
        InvocationType="Event",
        Payload=json.dumps(
            {
                "text": slack_event.get("text", ""),
                "user_id": slack_event.get("user", ""),
                "channel": channel,
                "ts": ts,
                "thread_ts": slack_event.get("thread_ts") or ts,
                "channel_type": slack_event.get("channel_type", ""),
            }
        ).encode(),
    )

    return OK
