"""Audit logging (JAM-289, every stage).

Every request produces a trail a regulated review could reconstruct a decision
from: what arrived (shape, never content), what each control decided, which
skill was classified, whether the role was allowed, what the terminal outcome
was. One JSON object per line to CloudWatch via the stdlib logger, which is
deliberately boring: queryable with Logs Insights, no new infrastructure, and
the log group's IAM story is already written.

The rule that matters more than the mechanism: the audit NEVER contains
message content or PII values. Redaction events carry type counts, not
values; screen events carry the matched class and a snippet of
already-redacted text; classification events carry the skill and confidence.
An audit log that leaked the PII the redactor caught would be the control
defeating itself, so the constraint is structural — the pipeline hands this
module only what may be logged, and nothing here goes looking for more.

Auditor is a class with one method rather than a bare function so tests can
inject a recording double and assert on the exact event sequence, and so a
future sink (S3 firehose, a SIEM) is a subclass, not a rewrite.
"""

import json
import logging
import time

_logger = logging.getLogger("se_coach.audit")


class Auditor:
    """The default sink: one JSON line per event via the stdlib logger."""

    def record(self, event: dict) -> None:
        _logger.info(json.dumps({"ts": time.time(), **event}, default=str))


class RecordingAuditor(Auditor):
    """Test double: keeps events in memory as well as logging them.

    Lives here rather than in tests/ because the worker may also want to read
    back what a request's trail looked like (e.g. attaching a request id to
    the Slack reply for support), and a second implementation in tests would
    drift.
    """

    def __init__(self) -> None:
        self.events: list[dict] = []

    def record(self, event: dict) -> None:
        self.events.append(event)
        super().record(event)
