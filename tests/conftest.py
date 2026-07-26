"""Test-time environment for the Lambda handler modules (JAM-293).

`receiver.py` and `worker.py` are Lambda entry points, not library modules.
They read their configuration from the environment at import time, and the
receiver builds its two boto3 clients there as well. That is the right shape
for a Lambda — a cold start should fail loudly on missing configuration
rather than on the first user's request — but it means importing either
module needs an environment to exist first.

This file is that environment, set at conftest import, which pytest performs
before it collects and imports any test module. Nothing here reaches AWS: the
clients built at import are replaced per-test by fixtures in the handler test
files, and a client that is never called needs no credentials. It does need a
region, which is why AWS_DEFAULT_REGION is set; without it, constructing the
client raises NoRegionError before any test has run.

The values are deliberately obvious fakes, and `setdefault` throughout so a
real local `.env` export is never clobbered by a test run.
"""

import os

_FAKE_ARN = "arn:aws:secretsmanager:eu-west-1:000000000000:secret"

os.environ.setdefault("SLACK_SIGNING_SECRET_ARN", f"{_FAKE_ARN}:test-signing-secret")
os.environ.setdefault("SLACK_BOT_TOKEN_ARN", f"{_FAKE_ARN}:test-bot-token")
os.environ.setdefault("WORKER_FUNCTION_NAME", "se-coach-test-worker")
os.environ.setdefault("SSM_PREFIX", "/se-coach-test")

# boto3 resolves a region at client construction, not at first call. The
# receiver constructs at import, so this has to be set before anything is
# imported; both names are set because boto3 reads AWS_DEFAULT_REGION and the
# worker module reads AWS_REGION (which the Lambda runtime provides).
os.environ.setdefault("AWS_DEFAULT_REGION", "eu-west-1")
os.environ.setdefault("AWS_REGION", "eu-west-1")
