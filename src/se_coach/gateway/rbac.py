"""RBAC (JAM-289, stage 4 — after intent classification, which names the skill).

Two inputs, two sources, one decision:

  - the MATRIX (role x action -> allow) is policy and lives here in code, as
    data. The test suite asserts it is identical to the matrix in
    content/fixtures/role-matrix.yaml, so the fixture stays the reviewable
    source of truth and any drift between the two fails CI rather than
    silently diverging.
  - the ASSIGNMENTS (Slack user id -> role) are deployment configuration and
    live in an SSM parameter (/se-coach/rbac-assignments, JSON object),
    seeded from the fixture's role_assignments block. Settled at the
    2026-07-19 replan: static map, demo-appropriate, swappable later without
    touching this interface.

Everything not explicitly allowed is denied: an unknown user resolves to the
`unauthorised` role, and an unknown role or action falls through to deny.
Default-deny is asserted directly in the tests, not just implied by the
matrix content.
"""

_UNAUTHORISED = "unauthorised"

# role x action grid, mirroring content/fixtures/role-matrix.yaml exactly.
# True = allow. tests/test_gateway_rbac.py asserts parity with the fixture.
MATRIX: dict[str, dict[str, bool]] = {
    "qualify": {"se": True, "se_manager": True, "enablement_admin": False, _UNAUTHORISED: False},
    "objection": {"se": True, "se_manager": True, "enablement_admin": False, _UNAUTHORISED: False},
    "position": {"se": True, "se_manager": True, "enablement_admin": False, _UNAUTHORISED: False},
    "demo_plan": {"se": True, "se_manager": True, "enablement_admin": False, _UNAUTHORISED: False},
    "kb_reload": {"se": False, "se_manager": False, "enablement_admin": True, _UNAUTHORISED: False},
    "audit_read": {"se": False, "se_manager": True, "enablement_admin": True, _UNAUTHORISED: False},
}


def resolve_role(user_id: str, assignments: dict[str, str]) -> str:
    """Slack user id -> role, defaulting to unauthorised for anyone unlisted."""
    return assignments.get(user_id, _UNAUTHORISED)


def decide(action: str, role: str) -> bool:
    """True iff this role is explicitly allowed this action.

    Two .get() fall-throughs, both landing on deny: an action the matrix has
    never heard of, and a role the row has never heard of. Deny is the
    default decision, not the absence of one.
    """
    return MATRIX.get(action, {}).get(role, False)


def assignments_from_ssm(
    parameter: str = "/se-coach/rbac-assignments", region: str = "eu-west-1"
) -> dict[str, str]:
    """Load the user->role map from SSM. The prod source; tests inject dicts.

    Lazy boto3 import, same discipline as the other seams: importing this
    module needs no credentials, so the whole gateway is testable offline.
    """
    import json

    import boto3

    ssm = boto3.client("ssm", region_name=region)
    value = ssm.get_parameter(Name=parameter)["Parameter"]["Value"]
    return json.loads(value)
