"""Worker Lambda: the engine behind the gateway (JAM-62 Phase 1a + JAM-289).

The receiver verified and acknowledged; from here the request walks the
gateway (redact -> screen -> classify -> RBAC) and, only if cleared, the
engine executes the classified skill. Every outcome — cleared, rejected,
crashed — resolves the eyes reaction to a terminal state with a reply in the
thread. The reaction tells the story at a glance: white_check_mark for a
result, no_entry for a security rejection, grey_question for unclear intent,
construction for a Phase 2 skill, x for a failure.

Failure contract, all three cases now closed:
  Case 1 (this code throws): the try/finally guarantees the eyes resolve.
  Case 2 (the reply post fails): bounded retry with backoff, then a
    structured log and give up — largely unfixable from in here.
  Case 3 (this Lambda never starts, times out, or is throttled past its
    retries): nothing in this file runs, so the apology cannot come from
    here. Lambda's on-failure destination routes the abandoned invocation
    to SQS and the reaper (src/reaper/, infra/reaper.tf) swaps the eyes for
    a cross and replies in-thread (JAM-293).

Configuration arrives the project's standard way: model id and RBAC
assignments from SSM under /se-coach (written by Terraform), the bot token
from Secrets Manager, the rubric from the file bundled into this package by
scripts/build_lambda.sh. Everything is cached for the lifetime of the
execution environment; a cold start pays for it once.
"""

import json
import logging
import os
import re
import time
import urllib.request

import boto3

from se_coach.engine import Engine, load_rubric
from se_coach.gateway import Command, Gateway, Rejected
from se_coach.model import BedrockModelClient
from se_coach.retrieval import RETRIEVAL_K, retrieve

logger = logging.getLogger()
logger.setLevel(logging.INFO)

BOT_TOKEN_ARN = os.environ["SLACK_BOT_TOKEN_ARN"]
SSM_PREFIX = os.environ.get("SSM_PREFIX", "/se-coach")
REGION = os.environ.get("AWS_REGION", "eu-west-1")

_MENTION = re.compile(r"<@[A-Z0-9]+>")

# Rejection stage -> terminal reaction. Distinct on purpose: a user whose
# request was blocked sees a different signal from one who was unclear, and
# an operator scanning a channel can read outcomes without opening threads.
_REJECTION_REACTIONS = {
    "injection_screen": "no_entry",
    "rbac": "no_entry",
    "classify": "grey_question",
}

# Lazy clients, same discipline as the model and retrieval seams: importing
# this module needs no credentials, no region, no network.
_clients: dict = {}
_secret_cache: dict[str, str] = {}
_state: dict = {}


def _client(service: str):
    if service not in _clients:
        _clients[service] = boto3.client(service, region_name=REGION)
    return _clients[service]


def _get_secret(arn: str) -> str:
    if arn not in _secret_cache:
        _secret_cache[arn] = _client("secretsmanager").get_secret_value(SecretId=arn)[
            "SecretString"
        ]
    return _secret_cache[arn]


def _parameter(name: str) -> str:
    return _client("ssm").get_parameter(Name=f"{SSM_PREFIX}/{name}")["Parameter"]["Value"]


def _config() -> dict:
    """Model id, KB id, RBAC assignments, rubric: fetched once per environment.

    Published whole or not at all. Assigning into `_state` field by field
    leaves a partial dict behind when a read fails midway; the next invocation
    then reads `if not _state` as False, skips the fetch, and dies on a
    missing key from a path that no longer touches SSM — so one transient
    error poisons the execution environment until Lambda recycles it. Building
    locally and updating once means a failed load is simply not cached.
    """
    if not _state:
        config = {
            "model_id": _parameter("inference-model-id"),
            "kb_id": _parameter("kb-id"),
            "assignments": json.loads(_parameter("rbac-assignments")),
            "rubric": load_rubric(),
        }
        _state.update(config)
    return _state


def _slack_api(method: str, payload: dict) -> dict:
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


def _post_with_retry(payload: dict, attempts: int = 3) -> bool:
    """Case 2: the reply post gets a bounded retry with backoff, then honesty.

    Three attempts, 0.5s/1s/2s. Beyond that the failure is Slack-side or
    network-side and unfixable from in here; a structured log is the honest
    terminal state, and the reaction swap (attempted separately) may still
    have signalled the outcome.
    """
    for attempt in range(attempts):
        try:
            result = _slack_api("chat.postMessage", payload)
            if result.get("ok"):
                return True
            logger.warning(
                "postMessage rejected (attempt %d): %s", attempt + 1, result.get("error")
            )
        except Exception:
            logger.exception("postMessage failed (attempt %d)", attempt + 1)
        if attempt < attempts - 1:
            time.sleep(0.5 * (2**attempt))
    logger.error("reply could not be posted after %d attempts", attempts)
    return False


def _react(method: str, channel: str, ts: str, name: str) -> None:
    try:
        result = _slack_api(method, {"channel": channel, "timestamp": ts, "name": name})
        if not result.get("ok") and result.get("error") not in ("already_reacted", "no_reaction"):
            logger.warning("%s(%s) rejected: %s", method, name, result.get("error"))
    except Exception:
        logger.exception("%s(%s) failed", method, name)


def _resolve(channel: str, ts: str, thread_ts: str, reaction: str, text: str) -> None:
    """Swap the eyes for the terminal reaction and reply in-thread.

    Steps independently non-fatal: a reaction failure must not swallow the
    reply, and vice versa. The user always gets a terminal signal from at
    least one of them.
    """
    _react("reactions.remove", channel, ts, "eyes")
    _react("reactions.add", channel, ts, reaction)
    _post_with_retry({"channel": channel, "thread_ts": thread_ts, "text": text})


def handler(event: dict, _context) -> None:
    channel = event.get("channel", "")
    ts = event.get("ts", "")
    thread_ts = event.get("thread_ts") or ts

    reaction = "x"
    reply = "\N{CROSS MARK} Something went wrong on my side. Details are in the logs."

    try:
        cfg = _config()
        model = BedrockModelClient(cfg["model_id"], REGION)
        gateway = Gateway(model=model, assignments=cfg["assignments"])

        # The bot's own mention is transport addressing, not content.
        text = _MENTION.sub("", event.get("text", "")).strip()
        outcome = gateway.process(
            Command(user_id=event.get("user_id", ""), text=text, channel=channel, ts=ts)
        )

        if isinstance(outcome, Rejected):
            reply = outcome.user_message
            reaction = _REJECTION_REACTIONS.get(outcome.stage, "x")
        else:
            engine = Engine(
                model=model,
                rubric=cfg["rubric"],
                # Bind KB id, region and width here; the engine sees only a
                # callable. The width comes from the retrieval seam rather than
                # a literal, so the answer-quality eval measures the context
                # this line actually supplies.
                retriever=lambda query: retrieve(cfg["kb_id"], query, REGION, k=RETRIEVAL_K),
                # The indirect vector is screened by exactly the code the
                # fixtures test, and audited with provenance by the gateway.
                context_screen=gateway.screen_context,
            )
            engine_reply = engine.respond(outcome)
            # Belt and braces: the reply passes the redactor on the way out.
            reply = gateway.outbound(engine_reply.text)
            reaction = engine_reply.reaction
    except Exception:
        # Case 1: whatever broke, the finally below still resolves the eyes.
        logger.exception("engine failure")
        reply = "\N{CROSS MARK} Something went wrong on my side. Details are in the logs."
        reaction = "x"
    finally:
        _resolve(channel, ts, thread_ts, reaction, reply)
