"""The security gateway (JAM-289).

The inbound path every request walks before the engine may act on it:

    redact -> injection screen -> classify intent -> RBAC -> cleared

Deterministic controls first, in fixed order, and nothing reaches a model
(the intent classifier included) until the text has been redacted and
screened. The pipeline lives in pipeline.py; each control is its own module
so it can be tested against its fixture file in isolation.
"""

from se_coach.gateway.pipeline import Cleared, Command, Gateway, Rejected

__all__ = ["Cleared", "Command", "Gateway", "Rejected"]
