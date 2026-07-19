"""Worker Lambda: the engine's home from Step 2. This file is a skeleton.

Its only job today is to prove the full async path end to end: receiver
verifies and reacts, worker receives the payload, swaps the eyes for a
terminal reaction, and replies in the thread. Once a mention or DM
round-trips through this, the manual Slack registration is verified and
Step 2 replaces the stub with the real engine, packaged as the se_coach
package plus a deps layer.

There is deliberately no command parsing here. The bot has skills (qualify,
objection handling, positioning, demo planning) and works out which one the
user wants from natural language. That routing is a classify-then-execute
step inside the engine: the gateway screens the text, a structured model
call classifies intent, and the chosen skill's pipeline runs. All of it is
Step 2; a keyword grammar in this skeleton would be a contract we would
immediately break.

The try/finally is not ceremony; it is the Case 1 shape from JAM-62, kept
from day one so the guarantee (the eyes always resolve) never has to be
retrofitted. Stdlib plus runtime boto3 only, until the layer lands.
"""

import json
import logging
import os
import urllib.request

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

BOT_TOKEN_ARN = os.environ["SLACK_BOT_TOKEN_ARN"]

_secrets = boto3.client("secretsmanager")
_secret_cache: dict[str, str] = {}


def _get_secret(arn: str) -> str:
    if arn not in _secret_cache:
        _secret_cache[arn] = _secrets.get_secret_value(SecretId=arn)["SecretString"]
    return _secret_cache[arn]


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


def _resolve(channel: str, ts: str, thread_ts: str, reaction: str, reply: str) -> None:
    """Swap the eyes for a terminal reaction and reply in the thread.

    Each step is independently non-fatal: a reaction failure must not
    swallow the reply, and vice versa. The user always gets a terminal
    signal from at least one of them.
    """
    for method, payload in (
        ("reactions.remove", {"channel": channel, "timestamp": ts, "name": "eyes"}),
        ("reactions.add", {"channel": channel, "timestamp": ts, "name": reaction}),
        ("chat.postMessage", {"channel": channel, "thread_ts": thread_ts, "text": reply}),
    ):
        try:
            result = _slack_api(method, payload)
            if not result.get("ok"):
                logger.warning("%s rejected by Slack: %s", method, result.get("error"))
        except Exception:
            # Case 2 territory: Step 2 adds the bounded retry on the reply
            # post; for the skeleton, a structured log is the honest fallback.
            logger.exception("%s failed in channel %s", method, channel)


def handler(event: dict, _context) -> None:
    channel = event.get("channel", "")
    ts = event.get("ts", "")
    thread_ts = event.get("thread_ts") or ts

    reaction = "x"
    reply = (
        "\N{CROSS MARK} I heard you, but my engine isn't built yet (Step 2). "
        "Soon I'll be able to qualify transcripts, handle objections, "
        "position against competitors, and plan demos."
    )

    try:
        # Step 2: gateway screens the text, a structured model call
        # classifies intent to a skill, the skill's pipeline runs
        # (retrieval where the skill needs it), and `reply` becomes the
        # result with reaction white_check_mark on success.
        logger.info(
            "stub invocation: chars=%d channel_type=%s",
            len(event.get("text", "")),
            event.get("channel_type", ""),
        )
    except Exception:
        logger.exception("engine failure")
        reply = "\N{CROSS MARK} That failed. Details are in the logs."
    finally:
        # Case 1 guarantee: whatever happened above, the eyes resolve.
        _resolve(channel, ts, thread_ts, reaction, reply)
