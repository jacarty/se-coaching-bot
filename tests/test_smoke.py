"""Smoke test: the package is importable. Real tests arrive test-first with the code."""

import se_coach


def test_package_importable():
    assert se_coach.__version__
