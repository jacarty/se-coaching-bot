"""A fake ModelClient for offline tests.

Test apparatus, not shipped code, so it lives under tests/. It satisfies the
ModelClient protocol by shape, including the model_id identity the engine stamps
onto results, so the engine cannot tell it from the real Bedrock client.
"""

from se_coach.model import ModelClient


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


def test_fake_satisfies_the_protocol():
    # Guards against the fake drifting from the protocol it stands in for. If
    # ModelClient grows a member, this fails until the fake keeps up.
    assert isinstance(FakeModelClient("x"), ModelClient)
