"""Smoke tests: the package imports, and the fakes still stand in for the real thing.

Both are cheap guards against a failure that is invisible rather than loud. A
broken package import shows up everywhere at once; a fake that has drifted from
its protocol shows up nowhere, because every test using it still passes while
testing something the shipped code no longer does.
"""

import se_coach
from se_coach.model import ModelClient
from tests.fakes import FakeModelClient


def test_package_importable():
    assert se_coach.__version__


def test_fake_satisfies_the_protocol():
    """Guards against the fake drifting from the protocol it stands in for.

    This assertion lived in tests/fakes.py, where pytest never collected it —
    collection matches `test_*.py`, and nothing in pyproject.toml widens that.
    It had therefore never run once, in a suite whose offline half rests
    entirely on this fake being a faithful stand-in (JAM-295). If ModelClient
    grows a member, this now fails until FakeModelClient keeps up.
    """
    assert isinstance(FakeModelClient("x"), ModelClient)
