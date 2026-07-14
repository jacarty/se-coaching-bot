"""Eval harness entry (JAM-290).

Two model-free layers so far, run in order of cost:

  1. Content-invariant pre-flight (offline): the transcript front-matter
     contract in content/schema.md section 3, made executable.
  2. Ingestion-boundary check (live KB): everything retrievable comes from
     content/kb/, nothing from eval/ or fixtures/. JAM-291's last acceptance
     criterion.

The graded layers (qualification quality via LLM-as-judge, retrieval precision)
build on top from here.

The boundary check needs AWS credentials and a live KB, so it is skipped rather
than failed when SE_COACH_LOCAL is set: the offline pre-flight still runs, and a
developer without credentials is not blocked by an eval they cannot execute. CI,
which has neither that flag nor a reason to skip, runs both.
"""

import os
import sys

from evals.boundary import main as boundary
from evals.validators import main as content_preflight


def main() -> int:
    print("Eval harness: content-invariant pre-flight.\n")
    if rc := content_preflight():
        return rc

    if os.environ.get("SE_COACH_LOCAL"):
        print("\nSE_COACH_LOCAL set; skipping the live-KB ingestion-boundary check.")
        return 0

    print("\nEval harness: ingestion-boundary check.\n")
    return boundary()


if __name__ == "__main__":
    sys.exit(main())
