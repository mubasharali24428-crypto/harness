# Part 51: administration and governance (2026-11-29)

**State before:** `partial`. **After:** `verified` (directive map below, strict bar).
**Named limits closed:** "physical residency remains deployment-wide" (residency now enforced against one declared
deployment region; owner accepted that scope 2026-11-29), no organization-wide integrations console (001), audit view
with filters, actor details and export not unified (005), boundary between org admin powers and session leadership
documented but not pinned (010).
**Scope accepted by the owner (2026-11-29, in chat):** a deployment declares one region; a workspace whose residency names
another region is refused with a plain code; physical multi-region placement stays out of scope, as a residual limit.

## Directive map (51.001-010)

| # | Directive | Result | Evidence (dated run) |
|---|---|---|---|
| 001 | Org administration for memberships, roles, policies and integrations | Implemented 2026-11-29 | Memberships, roles, policy (Session 7, `test_orgs.py`, `test_policy_api.py`). New `GET /api/v1/orgs/{org_id}/integrations`: every linked team's webhooks, SIEM sinks, runners and GitHub-write projects, hosts and states only, owner/admin only (member 403, outsider 404). `test_org_integrations_console_lists_every_team_and_leaks_no_secret` (SQLite), `test_org_integrations_on_real_postgres` (PostgreSQL 18). Governance page "Integrations across the organization" (`adminPanels.tsx`, `adminPanels.test.tsx`) |
| 002 | Workspace policy controls for agent tools and high-impact actions | Implemented | `evidence/s7/part51.md`; shared policy gate, `test_every_orchestrator_route_is_classified` |
| 003 | Approval thresholds and eligible approver roles | Implemented | `evidence/s7/part51.md`; `test_high_risk_policy_change_requires_a_second_admin` |
| 004 | Policy simulation before enforcing | Implemented | `test_preview_equals_real_evaluation` |
| 005 | Audit views with filters, actor details and export controls | Implemented 2026-11-29 | `GET /api/v1/audit` gains `action` (prefix), `actor`, `targetId` filters that only narrow the team scope, and returns `actorName` and `actorRole` (`test_audit_filters_narrow_the_team_scope_and_carry_actor_details`). Governance page "Team audit trail": filters, actor name and role per row, "Export all (JSON)" through the existing admin-only, step-up-gated, self-audited `/audit/export` with its hash chain (`test_export_has_no_team_parameter_to_widen_scope`, `test_stepup_gates_legacy_role_change_and_export_for_org_teams`). Org history and policy decisions stay on the same page |
| 006 | Policy change approval for high-assurance environments | Implemented | `test_high_risk_policy_change_requires_a_second_admin` |
| 007 | Emergency disablement at org or workspace level | Implemented | `test_org_execution_stop_requires_stepup_and_is_audited`, `test_disabled_org_blocks_and_unlinked_or_enabled_org_passes`; workspace archive/suspend blocks runs (`workspace_gate`) |
| 008 | Retention, residency and deletion configuration where supported | Implemented 2026-11-29, with limits | Org event/audit retention (Session 7); residency enforced against the declared deployment region (below); deletion: account erasure and org deletion (`docs/organizations.md` 010). Limits below |
| 009 | Admin actions recorded with before-and-after values | Implemented | `evidence/s7/part51.md`; org history replay in `test_orgs.py` |
| 010 | Document boundaries between org admin powers and session leadership | Implemented 2026-11-29 | `docs/organizations.md` "Organization admin powers and session leadership (part 51.010)": table of who, scope, can, cannot, and that run takeover follows the team role. `test_governance_boundary.py` (2 tests): the section exists and every test it cites exists; Section 4 run control code (`collab.py`, `control.py`) reads no org role |

Every directive is implemented; the two scope limits (one region per deployment, audit pruning bounded by the deployment
horizon) are inside "where supported", so the strict bar holds.

## Residency: declared deployment region (008)

- New knob `HARNESS_DEPLOYMENT_REGION` (in the compose `x-backend-env` anchor, so identity and orchestrator read the same
  value; added to the guard `test_every_backend_service_inherits_the_pricing_and_budget_knobs`). Unset = no region declared,
  behaviour exactly as before.
- Section 1 `workspaces.validate_residency`: create, update and template defaults refuse a residency other than the declared
  region with 422 `WORKSPACE_RESIDENCY_MISMATCH`.
- Section 4 `workspace_gate.workspace_block`, the one function behind run start, queue claim, resume and the execution
  readiness check: an active workspace whose residency differs from the declared region returns state `residency_mismatch`.
  Start answers 409 `WORKSPACE_RESIDENCY_MISMATCH` and writes the `workspace.run_refused` audit row. The residency is read
  only when a region is declared; if it cannot be read, the gate refuses (fail closed). The existing state query is
  unchanged, so a schema without the column cannot turn the state check into its fail-open path (found and avoided while writing this).

## Commands and results

```
cd section1 && .venv/bin/python -m pytest tests/test_orgs.py -q
23 passed in 2.05s
cd section1 && HARNESS_TEST_PG=1 HARNESS_DATABASE_URL=postgresql+asyncpg://harness:harness@127.0.0.1:5499/harness \
  .venv/bin/python -m pytest tests/test_session3_pg.py -q
3 passed in 3.24s           # PostgreSQL 18, full migration chain
cd section1 && .venv/bin/python -m pytest tests/test_s1_r05_audit_route.py tests/test_policy_gate.py tests/test_audit_pack.py -q
17 passed
cd section4 && .venv/bin/python -m pytest tests/unit/test_governance_boundary.py -q
2 passed in 0.48s
cd section7 && npx vitest run app/settings/governance      # 5 passed
cd section7 && npx tsc --noEmit -p .                         # exit 0, no output
python3 scripts/spec_drift.py                                # "orchestrator specs and UI calls match the router."
cd section4 && .venv/bin/python -m pytest tests/unit/test_workspace_gate.py tests/unit/test_execution_runs.py -q
45 passed in 6.51s
cd section1 && .venv/bin/python -m pytest tests/test_workspaces_core.py tests/test_workspaces_lifecycle.py -q
30 passed in 2.87s
cd section4 && HARNESS_TEST_PG=1 HARNESS_DATABASE_URL=postgresql+asyncpg://harness:harness@127.0.0.1:5499/harness \
  .venv/bin/python -m pytest tests/unit/test_workspace_jobs_live_pg.py -q
5 passed in 4.36s           # PostgreSQL 18, real 0040 schema, throwaway database
cd section1 && .venv/bin/python -m pytest tests/test_deploy_observability.py -q
29 passed
docker compose -f deploy/docker-compose.yml config --quiet      # exit 0, no output
```

## Invariant tests

- `section1/tests/test_orgs.py::test_org_integrations_console_lists_every_team_and_leaks_no_secret`: a webhook URL and a
  SIEM collector URL carrying a secret in path and query, runner token fields and secret hints are seeded; owner and admin
  see both linked teams, hosts only, and the response contains neither the secret nor a hint; the outsider team's
  webhook never appears; member 403, outsider 404. Mutations (run 2026-11-29, then restored): host replaced by the full
  URL -> `assert 'whsec_...' not in ...` fails; org scope removed from the webhook query -> fails. Restored: `23 passed`.
- `section4/tests/unit/test_governance_boundary.py`: a cited test renamed in the doc -> `organizations.md cites
  test_admin_takes_over_absent_leaderX, which no longer exists`; `org_role` added to `control.py` -> fails. Restored: `2 passed`.
- `section1/tests/test_s1_r05_audit_route.py::test_audit_filters_narrow_the_team_scope_and_carry_actor_details`.
- `section4/tests/unit/test_workspace_gate.py::test_residency_outside_the_declared_region_refuses_the_start`: no region ->
  allowed; region `EU` and residency `us` -> `("ws-active", "residency_mismatch")`, start raises 409
  `WORKSPACE_RESIDENCY_MISMATCH`, nothing queued, refusal audited; a non-active state still wins; residency `eu` -> allowed.
- `...::test_unreadable_residency_refuses_once_a_region_is_declared`: no `data_residency` column -> refused.
- `section4/tests/unit/test_workspace_jobs_live_pg.py::test_the_gate_refuses_a_residency_outside_the_declared_region`: the same on PostgreSQL.
- `section1/tests/test_workspaces_core.py::test_declared_deployment_region_refuses_other_residency`: create and update refused, allowed again with no region.

Fails if the behaviour breaks: with `deployment_region()` forced to `None`, both Section 4 residency tests fail (`2 failed`); restored, `2 passed`.

## Residual limits

- Nothing moves, pins or replicates data by region: one deployment, one declared region. Tenants needing another region need another deployment.
- The region is declared by the operator, not detected from the infrastructure; a wrong declaration is not caught.
- Writes other than run start and workspace create/update (comments, sessions) into a workspace that predates the
  declaration are not refused; the run gate refuses its runs.
- A settings-version restore can bring back an old residency value; the run gate still refuses its runs.
- Counsel review of residency claims (row 58) is untouched; row 58 keeps its cap.

## Residual limits (001, 005)

- The integrations console is read-only; changes stay with each team's admins on `/settings/integrations`.
- The audit view covers the signed-in team; an org admin sees another team's trail only by signing in to it (org
  changes and policy decisions are org-wide on the same page). One export click walks at most 50 pages of 1000 rows.
- The governance page panels were typechecked and render-tested, not driven in a real browser this session.

## Docs updated

`docs/workspaces.md` (visibility and data residency), `docs/data-map.md`, `docs/organizations.md` (51.010 boundary).
Spec: `scripts/sdk-gen/specs/identity.openapi.json` gains the integrations route and the audit filter parameters
(additive), both SDKs regenerated (`org_integrations`, `list_audit` filters).

## NEEDS-OWNER / NEEDS-REVIEWER-RUN

None for the change. Physical multi-region placement stays out of scope by the owner's 2026-11-29 scope decision.
