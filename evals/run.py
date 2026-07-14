"""Eval harness entry.
Phase 0 of the harness: the content-invariant pre-flight only, which is
offline and model-free, so it runs anywhere, including the pytest gate.
"""

import sys

from evals.validators import main as preflight


def main() -> int:
    print("Eval harness: content-invariant pre-flight.\n")
    return preflight()


if __name__ == "__main__":
    sys.exit(main())
