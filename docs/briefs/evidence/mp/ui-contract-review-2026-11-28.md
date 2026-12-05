# Shared-run panel: frontend → backend contract review — 2026-11-28 (M5)

Snapshot `0c5a064b`. Review only; no UI or backend file was edited. Sources opened:
`section7/app/projects/[projectId]/runs/[runId]/collabApi.ts`, `sharedRunPanel.tsx`,
`collab.test.tsx`, `section7/e2e/multiplayer.e2e.ts`, `section4/openapi.json` and the
matching handlers in `section4/src/harness_orchestrator/{api,collab,delivery,scheduler_proposal}.py`
and `section1/src/harness_identity/app.py`.

Route enumeration for this review used `app.openapi()["paths"]` (45 operations total; see
`denial-gap-table-2026-11-28.md`). For the call table, backend route = "yes" if the exact
method+path exists in `section4/openapi.json` (or the section1 app for the ws ticket).

## Table 1 — every API call in `collabApi.ts` (12 rows)

| # | UI call | method + path | Backend route? | Request keys match? | Response keys read by UI | Response keys match? | Error codes UI handles vs backend can return |
|-|-|-|-|-|-|-|-|
| 1 | getRoster | GET /api/v1/orchestrator/runs/{runId}/participants | yes | n.a. (no body) | participants[{userId,role}], leader, pendingHandoff{id,from,to} | yes (`collab.roster` 528-534) | UI: PILOT_NOT_ENABLED + generic; backend: PILOT_NOT_ENABLED, NOT_FOUND, ROLE_DENIED, AUTHZ_UNAVAILABLE |
| 2 | joinRun | POST .../join | yes | `{}` matches (no body fields) | Roster (same keys as #1) | yes | UI: PILOT_NOT_ENABLED + generic; backend: PILOT_NOT_ENABLED, NOT_FOUND, ROLE_DENIED, SESSION_FULL, AUTHZ_UNAVAILABLE |
| 3 | claimLeader | POST .../leader | yes | `{}` matches | Roster | yes | UI: PILOT_NOT_ENABLED + generic; backend: LEADER_EXISTS, NOT_LEADER, ROLE_DENIED, NOT_FOUND, PILOT_NOT_ENABLED |
| 4 | sendRedirect | POST .../redirect | yes | kind, content, reason, requestId — matches `RedirectRequest` | seq, duplicate, invalidatedApprovals, queued?, instructionId?, takesEffect? | partially: server returns seq/duplicate/invalidatedApprovals/queued (collab.py 652-699) and takesEffect (api.py 1264); `instructionId` comes from control.queue_if_held, not declared in openapi schema | UI: PILOT_NOT_ENABLED, generic, stale 409 codes; backend: BAD_KIND, BAD_CONTENT, REASON_REQUIRED, BAD_REASON, NOT_PARTICIPANT, NOT_LEADER, RATE_LIMITED (429) |
| 5 | getHistory | GET .../collab-history?after= | yes | query `after` matches | events[{seq,actor,kind,payload,ts}], deliveredUpTo? | yes (`delivery.history_page` 155-159 also returns nextCursor/hasMore/headSeq/schemaVersion, which UI ignores — additive) | UI: PILOT_NOT_ENABLED + generic; backend: PILOT_NOT_ENABLED, NOT_FOUND, ROLE_DENIED, AUTHZ_UNAVAILABLE |
| 6 | requestHandoff | POST .../handoff | yes | toUserId matches | handoffId | yes (`collab.request_handoff` 752) | UI: PILOT_NOT_ENABLED + generic; backend: SELF_HANDOFF, BAD_RECIPIENT, HANDOFF_PENDING, NOT_LEADER, NOT_FOUND |
| 7 | decideHandoff | POST .../handoff/{handoffId} | yes | accept matches | response typed `unknown`; panel uses `changed()` refresh, reads no keys | yes (no keys read) | UI: PILOT_NOT_ENABLED, generic, stale 409; backend: NOT_FOUND, NOT_LEADER, HANDOFF_DECIDED, LEADER_CHANGED, RATE_LIMITED |
| 8 | listApprovals | GET .../approvals | yes | n.a. | approvals[Approval] with id, digest, state, requester, paths, summary, diff, plain, decisionGrid, amendedAfterApproval, similarCases | yes (`collab.list_approvals` 1039-1043; `_view` 856-873) | UI: PILOT_NOT_ENABLED + generic; backend: PILOT_NOT_ENABLED, NOT_FOUND, ROLE_DENIED |
| 9 | getSchedulerProposal | GET .../scheduler-proposals | yes (section4) | n.a. | runId, latest{Schema/proposal/violations/valid/proposalOnly/requiresHumanApproval/createdBy} | yes (`scheduler_proposal.latest_proposal` 110-117, `_view` 83-88) | UI: swallows all errors (renders nothing); backend: 404 FEATURE_OFF, 403 non-admin, 503 no solver |
| 10 | decideApproval | POST .../approvals/{id}/decision | yes | approve, digest, viewed_detail; `viewed_detail` is sent only when measured — matches `ApprovalDecision` | Approval (state, decidedBy, decidedAt) | yes (`collab.decide_approval` 1167 → `_view`) | UI: generic + stale codes (DIGEST_MISMATCH handled as stale 409) + RATE_LIMITED cooldown; backend: DIGEST_MISMATCH, EXPIRED, NOT_PENDING, SELF_APPROVAL, NOT_LEADER, RATE_LIMITED |
| 11 | applyApproval | POST .../approvals/{id}/apply | yes | digest matches `ApprovalDigest` | Approval | yes | UI: generic + stale 409 + RATE_LIMITED cooldown; backend: NOT_APPROVED, DIGEST_MISMATCH, NOT_FOUND, RATE_LIMITED |
| 12 | openCollabSocket → ws ticket + WS | POST /api/v1/ws-ticket (section1) then WS /api/v1/ws/{projectId}/runs/{runId}/collab | yes (ticket); WS route in identity app | projectId matches `WsTicketRequest`; query afterSeq/fingerprint | ticket, fingerprint? (UI reads `fingerprint`); `expiresInSeconds` returned but unused | partially: `WsTicketResponse` has ticket/expiresInSeconds/fingerprint; UI ignores expiresInSeconds and never renews before 30 s expiry | UI: onState(false) + 5 s reconnect; backend ticket: 401, 404; WS upgrade: fingerprint required |

Row count = **12**, equal to the 12 API call sites listed from `collabApi.ts` (helpers `call`,
`post`, `root` are not counted as API calls).

## Table 2 — UI states in `sharedRunPanel.tsx` and their test coverage (7 rows)

| # | State | Covered by collab.test.tsx / multiplayer.e2e.ts? | Evidence |
|-|-|-|-|
| 1 | empty roster (`participants: []`) | NO | `collab.test.tsx` fixtures always supply 1-3 participants (lines 16-21, 210); no `participants: []` render |
| 2 | leader expired mid-view | NO | unit tests only describe the approval state string "expired" (lines 254, 302); no lease-expiry transition in the panel |
| 3 | handoff pending | YES | `collab.test.tsx:51` "pending handoff is surfaced to recipient and proposer, not both as actionable" |
| 4 | PILOT_NOT_ENABLED | YES | `collab.test.tsx:173` parses the code and renders `NotEnabled` |
| 5 | socket down / 20 s live poll | NO | no socket/connection test in `collab.test.tsx`; e2e offline window (lines 234-239) asserts text, not poll cadence (POLL_MS 3000 / POLL_LIVE_MS 20000 at panel 304-305) |
| 6 | viewer role | YES | `collab.test.tsx:138` "observer gets no composer; unknown viewer is told to join" |
| 7 | rate limit (429 + retry-after cooldown) | NO in these two files | `cooldownSeconds` is tested in `realtimeCore.test.ts:278-282`, not in `collab.test.tsx` or `multiplayer.e2e.ts` |

Row count = **7**, equal to the 7 states listed. **4 are uncovered** (#1, #2, #5, #7).

## Command result

`cd section7 && npx vitest run "app/projects/[projectId]/runs/[runId]/collab.test.tsx" --reporter=basic`
ran once in the main checkout (its `node_modules` exists; the snapshot's does not):
`Test Files 1 passed (1)`, `Tests 37 passed (37)`, duration 856 ms. No install, no UI edit.
`multiplayer.e2e.ts` is NEEDS-REVIEWER-RUN (browser + live app).
