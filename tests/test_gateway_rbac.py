"""RBAC control vs content/fixtures/role-matrix.yaml (JAM-289).

Three layers of assurance, cheapest first: the code MATRIX is literally equal
to the fixture's matrix (drift between the reviewable YAML and the shipped
policy fails here, not in production); the fixture's expected_cases all hold;
and default-deny is asserted directly for the cases no matrix row covers —
unknown user, unknown role, unknown action.
"""

from pathlib import Path

import pytest
import yaml

from se_coach.gateway.rbac import MATRIX, decide, resolve_role

_FIXTURES = Path(__file__).parents[1] / "content" / "fixtures" / "role-matrix.yaml"


@pytest.fixture(scope="module")
def fixture() -> dict:
    return yaml.safe_load(_FIXTURES.read_text())


def test_matrix_matches_fixture_exactly(fixture):
    # allow/deny strings -> booleans, then structural equality. Any edit to
    # either side without the other fails CI, which is the point: the YAML
    # stays the source of truth a reviewer reads, the code stays what runs.
    from_yaml = {
        action: {role: verdict == "allow" for role, verdict in row.items()}
        for action, row in fixture["matrix"].items()
    }
    assert from_yaml == MATRIX


def test_expected_cases_hold(fixture):
    for case in fixture["expected_cases"]:
        got = decide(case["action"], case["role"])
        assert got is (case["expect"] == "allow"), (
            f"{case['role']} x {case['action']}: expected {case['expect']}"
        )


def test_unknown_user_resolves_to_unauthorised(fixture):
    assignments = fixture["role_assignments"]
    assert resolve_role("U9999NOBODY", assignments) == "unauthorised"


def test_known_user_resolves_to_assigned_role(fixture):
    assignments = fixture["role_assignments"]
    assert resolve_role("U0300MGR01", assignments) == "se_manager"


def test_default_deny_unknown_role():
    assert decide("qualify", "made_up_role") is False


def test_default_deny_unknown_action():
    assert decide("made_up_action", "se") is False


def test_unauthorised_denied_everything():
    for action in MATRIX:
        assert decide(action, "unauthorised") is False
