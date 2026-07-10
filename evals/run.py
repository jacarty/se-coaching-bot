"""Eval harness entry (JAM-290).

Phase 0 of the harness: the content-invariant pre-flight only. The graded layers
(qualification quality via LLM-as-judge, retrieval precision) build on top here.
"""

import sys

from evals.validators import main as preflight


def main() -> int:
    print("Eval harness: content-invariant pre-flight.\n")
    return preflight()


if __name__ == "__main__":
    sys.exit(main())
