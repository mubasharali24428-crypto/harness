# UI error-code reachability — 2026-11-29 (W3)

Snapshot 9fdf62b5. AST script `extract_codes_ast.py` (stdlib) over all *.py in section4/src/harness_orchestrator and section1/src/harness_identity; **128 distinct codes / 345 sites**. Vitest draft `collab.codes2.test.tsx` uses `it.each(CODES)` over the **134-code union** (128 AST codes plus 6 UI-table-only codes); **134 passed twice** in the snapshot section7 vitest with node_modules symlinked from the main checkout (no install). No production edit; no wording ruling.

## Reconciliation of the printed regex with the reviewer's count
- Printed regex (callees `_err|CollabError|ControlError|HTTPException`, code string on the SAME line) over the same ten files: **68 codes / 160 sites** — matches batch 17 V5.
- AST restricted to the same four callee names over the same ten files: **72 codes / 167 sites** — matches the reviewer's number exactly.
- The four codes the regex misses are all multi-line `raise ...CollabError(
  409, "CODE", ...)` calls: `BAD_PERMISSIONS` (control.py:664), `EMPTY_EDIT` (control.py:668), `SELF_APPROVAL` (collab.py:1118), `NOT_APPROVED` (collab.py:1193). These are the four the reviewer named.
- Same printed regex over ALL files in both trees: **87 codes / 258 sites**. The 19 codes present in all-files but not in the ten files are: ADAPTER_REGISTERED, BAD_BRIEF, BAD_REASSIGN, ERASURE_ON_HOLD, ESCALATION, FEATURE_OFF, INVALID_CODE, INVALID_QUIET_HOURS, INVALID_TIMEZONE, MUTE_CONFLICT, NOTE_REQUIRED, PLANNING_UNAVAILABLE, PLAN_DECIDED, SCHEDULER_UNAVAILABLE, SECOND_APPROVER_REQUIRED, SELF_APPROVAL, SOLE_ADMIN, STALE_VERSION, STEPUP_REQUIRED.
- UI table only (no AST site in the two src trees): AGENT_BUDGET_EXHAUSTED, DIGEST_MISMATCH, LEADER_MUST_HAND_OFF, PRESENCE_DISABLED, STALE_CLIENT_STATE, TOO_MANY_DEVICES.

## Reachability method and its limit
Every `/api/v1/...` literal used by section7 was printed (47 distinct literals) plus the dynamic helpers: `collabApi.ts:root()` builds `/api/v1/orchestrator/runs/{runId}/participants,join,leader,redirect,collab-history,handoff,approvals`; `controlApi.ts:sessionsUrl()` builds only `/api/v1/sessions?runId=`, `/{sid}`, `/{sid}/members?status=active`, `/{sid}/owner`; `controlApi.ts:howUrl()` sends the server-provided control routes. **Nothing in section7 adds or removes a session member, workspace member or org member**, so MEMBER_LIMIT_REACHED, OWNER_CANNOT_LEAVE and LAST_OWNER are marked "no UI action reaches this route", not "generic fallback". The module-level classification below is a static reading of module -> route family, not a runtime trace; codes from a module with reachable routes are not claimed to be reachable when their own route is never called.

## Table: code x HTTP x backend x route x UI call x text x class

| Code | HTTP | Backend file:line | Route family | UI call that reaches it | User-visible text | Class |
|-|-|-|-|-|-|-|
| `ADAPTER_REGISTERED` | 409 | adapters.py:94 | adapters.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `AGENT_BUDGET_EXHAUSTED` | - | no AST site | no route from AST | none | `That agent has used up its budget, so it cannot resume.` | UI table only; no AST site in the two source trees |
| `AGENT_ROLE_FIXED` | 409 | sessions.py:558 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `ALREADY_HOLDER` | 409 | control.py:337 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `ALREADY_MEMBER` | 409 | orgs.py:377 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `ALREADY_RESOLVED` | 409 | control.py:950 | control.py | controlApi.ts howUrl() server-provided control routes | `That conflict was already resolved.` | specific friendlyError |
| `AUTHZ_UNAVAILABLE` | - | api.py:374 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `AUTH_NOT_CONFIGURED` | - | api.py:323 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `BAD_ACTION` | 422 | collab.py:898 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `That kind of change is not supported.` | specific plainError |
| `BAD_BRIEF` | 422 | assignment_plan.py:106 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `BAD_CONTENT` | 422 | collab.py:628 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Write the direction first. It cannot be empty or very long.` | specific plainError |
| `BAD_DECISION` | 422 | control.py:560 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BAD_GOAL` | 422 | control.py:654 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BAD_KIND` | 422 | collab.py:625 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `That kind of direction is not supported.` | specific plainError |
| `BAD_PATHS` | 422 | collab.py:117 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `One of the file paths is not allowed. Use paths inside the project.` | specific plainError |
| `BAD_PERMISSIONS` | 422 | control.py:664 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BAD_PROPOSAL` | 422 | collab.py:901 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Describe the change in a few words. The description or the diff is empty or too large.` | specific plainError |
| `BAD_REASON` | 422 | collab.py:634 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `The reason is too long. Shorten it.` | specific plainError |
| `BAD_REASSIGN` | 422 | assignment_plan.py:189 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `BAD_RECIPIENT` | 422 | collab.py:721 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Pick a teammate who has joined this run as an engineer or admin.` | specific plainError |
| `BAD_RESOLUTION` | 422 | control.py:962 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BAD_STATE` | 422 | control.py:889 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BAD_VERSION` | 409 | control.py:695 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `BINDING_NOT_APPROVED` | 403 | workspaces.py:834 | workspaces.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `CHECKPOINT_UNAVAILABLE` | - | execution.py:2377 | execution.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `COLLAB_UNAVAILABLE` | - | api.py:1151 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `CONTROL_FREE` | 409 | control.py:339 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `CONTROL_UNAVAILABLE` | - | control.py:1005 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `DIGEST_MISMATCH` | - | no AST site | no route from AST | none | `The proposal changed after you looked at it. Review it again before deciding.` | UI table only; no AST site in the two source trees |
| `DOMAIN_NOT_ALLOWED` | 403 | orgs.py:374 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `EMPTY_EDIT` | 422 | control.py:668 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `ERASURE_ON_HOLD` | 409 | erasure.py:114 | erasure.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `ESCALATION` | 403 | policy.py:802 | policy.py | governanceApi.ts /policy/orgs, /stepup/verify | `raw backend message` | raw-message fallback |
| `EXPIRED` | - | auth.py:235 | auth.py | governanceApi.ts /auth/request-login | `This request ran out of time. Ask for it again.` | specific plainError |
| `FEATURE_OFF` | 404 | scheduler_proposal.py:57 | scheduler_proposal.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `FORBIDDEN` | 403 | agents.py:183 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `HANDOFF_DECIDED` | 409 | collab.py:781 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Someone else already answered this handoff.` | specific plainError |
| `HANDOFF_PENDING` | 409 | collab.py:751 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `A handoff is already waiting for an answer.` | specific plainError |
| `ILLEGAL_STATE` | 409 | agents.py:314 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `ILLEGAL_TRANSITION` | 409 | agents.py:337 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INTENT_CONFLICT` | 409 | control.py:855 | control.py | controlApi.ts howUrl() server-provided control routes | `That change clashes with a newer one. Review the conflict and choose which to keep.` | specific friendlyError |
| `INVALID_CODE` | 401 | auth.py:225 | auth.py | governanceApi.ts /auth/request-login | `raw backend message` | raw-message fallback |
| `INVALID_CURSOR` | - | runs_index.py:399 | runs_index.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INVALID_DOMAIN` | 422 | orgs.py:615 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INVALID_QUIET_HOURS` | 422 | notifications.py:654 | notifications.py | notificationsApi.ts /notifications | `raw backend message` | raw-message fallback |
| `INVALID_SCOPE` | 422 | orgs.py:1185 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INVALID_STATE` | - | api.py:691 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `INVALID_TIMEZONE` | 422 | notifications.py:646 | notifications.py | notificationsApi.ts /notifications | `raw backend message` | raw-message fallback |
| `INVITE_EXPIRED` | 410 | orgs.py:364 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INVITE_REDEEMED` | 409 | orgs.py:362 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `INVITE_REVOKED` | 410 | orgs.py:360 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `LAST_OWNER` | 409 | orgs.py:483 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `LEADER_CHANGED` | 409 | collab.py:793 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `The leader changed while you were doing that. Check who leads now and try again.` | specific plainError |
| `LEADER_EXISTS` | 409 | collab.py:608 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `This run already has a leader. Ask them to hand it over.` | specific plainError |
| `LEADER_MUST_HAND_OFF` | - | no AST site | no route from AST | none | `You lead this run. Hand the lead to a teammate first.` | UI table only; no AST site in the two source trees |
| `LEADER_MUST_PARTICIPATE` | 409 | sessions.py:564 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `LEADER_NOT_ELIGIBLE` | 422 | sessions.py:762 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `LEASE_EXPIRED` | 409 | control.py:427 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `LEASE_HELD` | 409 | control.py:192 | control.py | controlApi.ts howUrl() server-provided control routes | `Someone else holds control right now. Request it instead.` | specific friendlyError |
| `LOCKED` | - | auth.py:269 | auth.py | governanceApi.ts /auth/request-login | `raw backend message` | raw-message fallback |
| `MEMBER_LIMIT_REACHED` | 409 | sessions.py:472 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `MFA_REQUIRED` | 403 | orgs.py:234 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `MUTE_CONFLICT` | 409 | notifications.py:777 | notifications.py | notificationsApi.ts /notifications | `raw backend message` | raw-message fallback |
| `NAME_TAKEN` | 409 | agents.py:251 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `NOTE_REQUIRED` | 422 | assignment_plan.py:183 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `NOT_AMENDABLE` | 409 | collab.py:1081 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `This request can no longer be edited.` | specific plainError |
| `NOT_APPROVED` | 409 | collab.py:1193 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `This change is not approved, or it was edited after it was approved. It needs a new decision.` | specific plainError |
| `NOT_AUTHOR` | 403 | discussion.py:652 | discussion.py | discussionApi.ts | `raw backend message` | raw-message fallback |
| `NOT_A_TEAM_MEMBER` | 422 | sessions.py:520 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `NOT_EXECUTING` | 409 | collab.py:1223 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `This change is not being applied right now.` | specific plainError |
| `NOT_FOUND` | 404 | api.py:665 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `NOT_LEADER` | 403 | collab.py:472 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Only the person leading this run can do that.` | specific plainError |
| `NOT_PARTICIPANT` | 403 | collab.py:638 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Join this run first, then try again.` | specific plainError |
| `NOT_PENDING` | 409 | control.py:589 | control.py | controlApi.ts howUrl() server-provided control routes | `This request was already decided.` | specific plainError |
| `NOT_REQUESTER` | 403 | collab.py:1062 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Only the person who asked for this change can edit it.` | specific plainError |
| `NO_HOLDER` | 409 | control.py:482 | control.py | controlApi.ts howUrl() server-provided control routes | `raw backend message` | raw-message fallback |
| `NO_STAGING` | - | api.py:1388 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `ORGANIZATION_CONTROL_UNAVAILABLE` | - | org_execution_gate.py:71 | org_execution_gate.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `OWNERSHIP_REQUIRED` | - | app.py:501 | app.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `OWNER_CANNOT_LEAVE` | 409 | sessions.py:591 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `OWNER_ROLE_FIXED` | 409 | sessions.py:560 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `PARENT_NOT_IN_SESSION` | 422 | sessions.py:337 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `PILOT_NOT_ENABLED` | - | api.py:1141 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PLANNING_UNAVAILABLE` | 503 | assignment_plan.py:79 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `PLAN_ALREADY_DECIDED` | - | api.py:715 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PLAN_DECIDED` | 409 | assignment_plan.py:179 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `PLAN_MISMATCH` | - | api.py:735 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PLAN_NOT_APPROVED` | - | api.py:810 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PLAN_NOT_FOUND` | - | api.py:1019 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PRESENCE_DISABLED` | - | no AST site | no route from AST | none | `Your team has turned presence off.` | UI table only; no AST site in the two source trees |
| `PROBE_TOO_SOON` | - | api.py:1115 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `PROJECT_ALREADY_LINKED` | 409 | workspaces.py:772 | workspaces.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `QUEUE_FULL` | 409 | control.py:521 | control.py | controlApi.ts howUrl() server-provided control routes | `Too many suggestions are waiting for the leader. Try again after they have reviewed some.` | specific friendlyError |
| `QUEUE_ORDER` | 409 | control.py:400 | control.py | controlApi.ts howUrl() server-provided control routes | `Someone asked for control before you. They get the first chance.` | specific friendlyError |
| `QUOTA_EXCEEDED` | 409 | workspaces.py:456 | workspaces.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RATE_LIMITED` | - | api.py:771 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `REASON_REQUIRED` | 422 | collab.py:632 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `Say why. Changes to scope or permissions need a reason.` | specific plainError |
| `RETENTION_HOLD_EXISTS` | - | retention_holds.py:102 | retention_holds.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RETENTION_HOLD_NOT_FOUND` | - | retention_holds.py:123 | retention_holds.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RETENTION_LIMIT` | 422 | orgs.py:628 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RETENTION_NOT_ELAPSED` | 409 | sessions.py:963 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RETENTION_UNAVAILABLE` | - | retention_holds.py:36 | retention_holds.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `ROLE_DENIED` | 403 | api.py:1108 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `Your role on this team can read this run but not change it.` | specific plainError |
| `RUN_ALREADY_LINKED` | 409 | sessions.py:326 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RUN_HAS_CHILDREN` | 409 | sessions.py:369 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `RUN_NOT_PERSISTED` | - | api.py:1191 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `RUN_TERMINAL` | - | api.py:831 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `SCHEDULER_UNAVAILABLE` | 503 | scheduler_proposal.py:80 | scheduler_proposal.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SECOND_APPROVER_REQUIRED` | 409 | policy.py:727 | policy.py | governanceApi.ts /policy/orgs, /stepup/verify | `raw backend message` | raw-message fallback |
| `SELF_APPROVAL` | 403 | collab.py:1118 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SELF_HANDOFF` | 422 | collab.py:708 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `You already lead this run. Pick a teammate to hand it to.` | specific plainError |
| `SELF_TRANSFER` | 422 | control.py:469 | control.py | controlApi.ts howUrl() server-provided control routes | `The session already belongs to that person.` | specific friendlyError |
| `SESSION_FULL` | 409 | collab.py:492 | collab.py | collabApi.ts /runs/{id}/participants,join,leader,redirect,approvals | `This run has reached its limit of people. Ask the leader to make room.` | specific plainError |
| `SESSION_HAS_ACTIVE_RUNS` | 409 | sessions.py:897 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SESSION_NOT_ACTIVE` | 409 | sessions.py:328 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SESSION_NOT_ARCHIVED` | 409 | sessions.py:876 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SESSION_NOT_DELETED` | 409 | sessions.py:955 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SKILL_ERROR` | - | skills.py:371 | skills.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SLUG_TAKEN` | 409 | orgs.py:533 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SOLE_ADMIN` | 409 | erasure.py:98 | erasure.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `SSO_REQUIRED` | 403 | orgs.py:232 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `STAGING_MISMATCH` | 409 | api.py:1402 | api.py | runsApi.ts / collabApi.ts (orchestrator runs) | `raw backend message` | raw-message fallback |
| `STALE_CLIENT_STATE` | - | no AST site | no route from AST | none | `The owner changed while you were looking. The page now shows the current owner.` | UI table only; no AST site in the two source trees |
| `STALE_INTENT_VERSION` | 409 | control.py:782 | control.py | controlApi.ts howUrl() server-provided control routes | `The run's plan changed while you were looking. Reload and try again.` | specific friendlyError |
| `STALE_VERSION` | 409 | assignment_plan.py:142 | assignment_plan.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `STEPUP_REQUIRED` | 403 | policy.py:480 | policy.py | governanceApi.ts /policy/orgs, /stepup/verify | `raw backend message` | raw-message fallback |
| `TEAM_ALREADY_LINKED` | 409 | orgs.py:1078 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `TOO_MANY_DEVICES` | - | no AST site | no route from AST | none | `You are online on too many devices for this run.` | UI table only; no AST site in the two source trees |
| `UNAUTHENTICATED` | 401 | orgs.py:452 | orgs.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `VALIDATION_ERROR` | 422 | agents.py:61 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `VERSION_CONFLICT` | 409 | agents.py:277 | agents.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `WORKSPACE_MISMATCH` | 409 | sessions.py:331 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `WORKSPACE_NOT_ACTIVE` | 409 | sessions.py:623 | sessions.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |
| `WORKSPACE_NOT_ARCHIVED` | 409 | workspaces.py:878 | workspaces.py | none | `raw backend message (never rendered from this route)` | no UI action reaches this route |

## Vitest controls (snapshot section7, restored byte-identically)
1. `grep -cF`=1, DELETE the line `  BAD_ACTION: "That kind of change is not supported.",` from collabModel.ts → **1 failed | 133 passed** (only BAD_ACTION). Protects: deleting a code from PLAIN_ERRORS is isolated by it.each.
2. `grep -cF`=1, `LEASE_HELD` text in controlApi.ts → `"MUTATED text."` → **1 failed | 133 passed** (only LEASE_HELD).
3. `grep -cF`=1, `plainError` fallback `... : null` → `... : ""` → **108 failed | 26 passed**; the 26 passing are exactly the PLAIN_ERRORS entries. Protects: the raw-message fallback class.
All restores `cmp IDENTICAL`; after restore, 134 passed again.
