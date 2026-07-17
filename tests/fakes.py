"""A fake ModelClient for offline tests.

Test apparatus, not shipped code, so it lives under tests/. It satisfies the
ModelClient protocol by shape, including the model_id identity the engine stamps
onto results, so the engine cannot tell it from the real Bedrock client.
"""

from se_coach.model import ModelClient


class FakeModelClient:
    """Returns a canned string, records the prompt, and reports an identity.

    response is whatever the test wants "the model" to emit, including the
    malformed output a real model sometimes produces. last_prompt lets a test
    assert that retrieved context reached the model once retrieval is wired in.
    model_id is settable so a test can stand in for different models when
    exercising the eval's per-model tally.
    """

    def __init__(self, response: str, model_id: str = "fake-model") -> None:
        self.response = response
        self._model_id = model_id
        self.last_prompt: str | None = None

    @property
    def model_id(self) -> str:
        return self._model_id

    def generate(self, prompt: str) -> str:
        self.last_prompt = prompt
        return self.response


def test_fake_satisfies_the_protocol():
    # Guards against the fake drifting from the protocol it stands in for. If
    # ModelClient grows a member, this fails until the fake keeps up.
    assert isinstance(FakeModelClient("x"), ModelClient)
