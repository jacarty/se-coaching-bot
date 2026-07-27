"""Fakes for offline tests.

Test apparatus, not shipped code, so it lives under tests/. FakeModelClient
satisfies the ModelClient protocol by shape; FakeSlack stands in for the
handlers' one route to the outside world.

No tests live in this file. pytest collects `test_*.py`, so anything defined
here is never run — an assertion placed in this module is a comment that looks
like a guarantee. The protocol-conformance check that used to sit at the bottom
now lives in tests/test_smoke.py, where it is collected (JAM-295).
"""


class FakeModelClient:
    """Returns a canned string, records both channels, and reports an identity.

    response is whatever the test wants "the model" to emit, including the
    malformed output a real model sometimes produces. last_system / last_user
    let a test assert what reached each channel (that the rubric sat in system,
    that only screened text sat in user). calls exists for the security-order
    tests: "the screen rejected before any model call" is asserted as
    calls == 0, which is the strongest form of the screen-before-model
    property. model_id is settable so a test can stand in for different models
    when exercising the eval's per-model tally.
    """

    def __init__(self, response: str, model_id: str = "fake-model") -> None:
        self.response = response
        self._model_id = model_id
        self.last_system: str | None = None
        self.last_user: str | None = None
        self.calls = 0

    @property
    def model_id(self) -> str:
        return self._model_id

    def generate(self, system: str, user: str) -> str:
        self.calls += 1
        self.last_system = system
        self.last_user = user
        return self.response


class FakeSlack:
    """A recording, scriptable stand-in for a handler's `_slack_api`.

    Both handlers reach Slack through a single module-level function, so one
    monkeypatch replaces the whole of their outside world; no seam had to be
    extracted to make them testable. This fake records what was called and in
    what order, which is what most of the assertions are actually about — the
    receiver's ack, and the worker's remove-then-add-then-post resolution.

    `script` maps a method name to a queue of outcomes, consumed one per call,
    falling back to a bare success once exhausted. An outcome may be a dict
    (returned) or an Exception instance (raised), because the two failure
    modes the handlers guard against are different: Slack answering with
    `ok: false`, and the HTTP call blowing up. Both must be non-fatal, and a
    fake that could only express one of them would test half the contract.

        FakeSlack({"chat.postMessage": [{"ok": False, "error": "rate_limited"},
                                        RuntimeError("connection reset"),
                                        {"ok": True}]})
    """

    def __init__(self, script: dict[str, list] | None = None) -> None:
        self.script = {method: list(queue) for method, queue in (script or {}).items()}
        self.calls: list[tuple[str, dict]] = []

    def __call__(self, method: str, payload: dict) -> dict:
        self.calls.append((method, payload))
        queue = self.script.get(method)
        outcome = queue.pop(0) if queue else {"ok": True}
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    @property
    def methods(self) -> list[str]:
        """Method names in call order; the resolution-sequence assertions read this."""
        return [method for method, _ in self.calls]

    def payloads(self, method: str) -> list[dict]:
        """Every payload sent to one method, in order."""
        return [payload for name, payload in self.calls if name == method]
