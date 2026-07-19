# --- RBAC assignments ---------------------------------------------------------
#
# The Slack-user-id -> role map, decided at the 2026-07-19 replan: a static
# JSON object in SSM, read by the worker's gateway at cold start. The
# role x skill MATRIX lives in code (src/se_coach/gateway/rbac.py, parity-
# tested against content/fixtures/role-matrix.yaml); only the ASSIGNMENTS are
# deployment configuration, because they name real Slack users and real users
# do not belong in a public repository.
#
# Same shell pattern as the Slack secrets: Terraform creates the parameter,
# the real value is written out of band, and ignore_changes stops a CI apply
# from reverting it to the placeholder. Everything is CI-deployed; nothing
# depends on local tfvars.
#
# The placeholder is an empty map, which is the safe direction to fail: every
# Slack user resolves to `unauthorised` and RBAC denies everything. After the
# first apply creates the shell, populate it once:
#
#   aws ssm put-parameter \
#     --name /se-coach/rbac-assignments \
#     --type String \
#     --overwrite \
#     --value '{"U012ABC3DEF":"se_manager"}' \
#     --profile AdministratorAccess-982099554067 --region eu-west-1
#
# Roles: se | se_manager | enablement_admin. Your Slack member ID is under
# your profile -> three dots -> Copy member ID. The worker caches the map per
# execution environment, so a change lands on the next cold start (or after
# a redeploy).

resource "aws_ssm_parameter" "rbac_assignments" {
  name        = "${var.ssm_prefix}/rbac-assignments"
  description = "Slack user id -> role map read by the worker's RBAC gate. Value managed out of band."
  type        = "String"
  value       = jsonencode({})

  lifecycle {
    # The real map is written manually (see above); Terraform owns the shell,
    # not the contents, exactly as with the Secrets Manager secrets.
    ignore_changes = [value]
  }
}
