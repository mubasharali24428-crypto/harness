# UI handling of backend error codes — 2026-11-29 (V5)

Snapshot `9fdf62b5`. Extracted **68 distinct codes / 160 call sites** with the printed regex
`(?:_err|CollabError|ControlError|HTTPException)\(\s*(?:\d+|status\.HTTP_\w+)\s*,\s*["\']([A-Z][A-Z0-9_]{3,})["\']`
over `collab.py, control.py, discussion.py, presence.py, participation.py, notify.py, staging.py,
api.py, sessions.py, workspaces.py`. Review and a vitest draft only; no src edited.

UI mapping: `plainError` in `collabModel.ts:220-223` reads `PLAIN_ERRORS` (`collabModel.ts:190-216`,
26 codes); `friendlyError` in `controlApi.ts:32-34` reads `MESSAGES` (`controlApi.ts:11-30`, 19 codes).
The shared-run panel uses `plainError(e) ?? (e instanceof ApiError ? e.message : String((e as Error)?.message ?? e))`
at `sharedRunPanel.tsx:366` and `:408`: for a code absent from both tables the user sees the **raw backend message**.
`PILOT_NOT_ENABLED` is handled separately at `:365` (`setNotEnabled(true)`).

## Table: code x status x backend x UI x text x class

| Code | HTTP | Backend file:line | UI file:line | User-visible text | Class |
|-|-|-|-|-|-|
| `AGENT_ROLE_FIXED` | 409 | sessions.py:558 | none | raw backend message (generic fallback) | generic fallback |
| `ALREADY_HOLDER` | 409 | control.py:337 | none | raw backend message (generic fallback) | generic fallback |
| `ALREADY_RESOLVED` | 409 | control.py:950 | controlApi.ts:20 | "That conflict was already resolved." | specific |
| `BAD_ACTION` | 422 | collab.py:898 | collabModel.ts:214 | "That kind of change is not supported." | specific |
| `BAD_CONTENT` | 422 | collab.py:628 | collabModel.ts:209 | "Write the direction first. It cannot be empty or very long." | specific |
| `BAD_DECISION` | 422 | control.py:564 | none | raw backend message (generic fallback) | generic fallback |
| `BAD_GOAL` | 422 | control.py:654 | none | raw backend message (generic fallback) | generic fallback |
| `BAD_KIND` | 422 | collab.py:625 | collabModel.ts:208 | "That kind of direction is not supported." | specific |
| `BAD_PATHS` | 422 | collab.py:117 | collabModel.ts:216 | "One of the file paths is not allowed. Use paths inside the project." | specific |
| `BAD_PROPOSAL` | 422 | collab.py:901 | collabModel.ts:215 | "Describe the change in a few words. The description or the diff is empty or too large." | specific |
| `BAD_REASON` | 422 | collab.py:634 | collabModel.ts:211 | "The reason is too long. Shorten it." | specific |
| `BAD_RECIPIENT` | 422 | collab.py:721 | collabModel.ts:213 | "Pick a teammate who has joined this run as an engineer or admin." | specific |
| `BAD_RESOLUTION` | 422 | control.py:962 | none | raw backend message (generic fallback) | generic fallback |
| `BAD_STATE` | 422 | control.py:889 | none | raw backend message (generic fallback) | generic fallback |
| `BAD_VERSION` | 409 | control.py:695 | none | raw backend message (generic fallback) | generic fallback |
| `BINDING_NOT_APPROVED` | 403 | workspaces.py:834 | none | raw backend message (generic fallback) | generic fallback |
| `CONTROL_FREE` | 409 | control.py:339 | none | raw backend message (generic fallback) | generic fallback |
| `FORBIDDEN` | 403 | sessions.py:180 | none | raw backend message (generic fallback) | generic fallback |
| `HANDOFF_DECIDED` | 409 | collab.py:781 | collabModel.ts:200 | "Someone else already answered this handoff." | specific |
| `HANDOFF_PENDING` | 409 | collab.py:751 | collabModel.ts:199 | "A handoff is already waiting for an answer." | specific |
| `ILLEGAL_STATE` | 409 | sessions.py:186 | none | raw backend message (generic fallback) | generic fallback |
| `ILLEGAL_TRANSITION` | 409 | sessions.py:877 | controlApi.ts:24 | "That agent has already finished or cannot change state." | specific |
| `INTENT_CONFLICT` | 409 | control.py:855 | controlApi.ts:15 | "That change clashes with a newer one. Review the conflict and choose which to keep." | specific |
| `LAST_OWNER` | 409 | workspaces.py:720 | none | raw backend message (generic fallback) | generic fallback |
| `LEADER_CHANGED` | 409 | collab.py:561 | collabModel.ts:198 | "The leader changed while you were doing that. Check who leads now and try again." | specific |
| `LEADER_EXISTS` | 409 | collab.py:548 | collabModel.ts:197 | "This run already has a leader. Ask them to hand it over." | specific |
| `LEADER_MUST_PARTICIPATE` | 409 | sessions.py:564 | none | raw backend message (generic fallback) | generic fallback |
| `LEADER_NOT_ELIGIBLE` | 422 | sessions.py:762 | none | raw backend message (generic fallback) | generic fallback |
| `LEASE_EXPIRED` | 409 | control.py:427 | none | raw backend message (generic fallback) | generic fallback |
| `LEASE_HELD` | 409 | control.py:192 | controlApi.ts:12 | "Someone else holds control right now. Request it instead." | specific |
| `MEMBER_LIMIT_REACHED` | 409 | sessions.py:472 | none | raw backend message (generic fallback) | generic fallback |
| `NAME_TAKEN` | 409 | workspaces.py:484 | none | raw backend message (generic fallback) | generic fallback |
| `NOT_AMENDABLE` | 409 | collab.py:1081 | collabModel.ts:203 | "This request can no longer be edited." | specific |
| `NOT_AUTHOR` | 403 | discussion.py:652 | none | raw backend message (generic fallback) | generic fallback |
| `NOT_A_TEAM_MEMBER` | 422 | sessions.py:520 | none | raw backend message (generic fallback) | generic fallback |
| `NOT_EXECUTING` | 409 | collab.py:1223 | collabModel.ts:205 | "This change is not being applied right now." | specific |
| `NOT_FOUND` | 404 | collab.py:770 | collabModel.ts:191 | "That run or request is not available to you." | specific |
| `NOT_LEADER` | 403 | collab.py:472 | collabModel.ts:193 | "Only the person leading this run can do that." | specific |
| `NOT_PARTICIPANT` | 403 | collab.py:638 | collabModel.ts:192 | "Join this run first, then try again." | specific |
| `NOT_PENDING` | 409 | control.py:589 | collabModel.ts:202 | "This request was already decided." | specific |
| `NOT_REQUESTER` | 403 | collab.py:1062 | collabModel.ts:194 | "Only the person who asked for this change can edit it." | specific |
| `NO_HOLDER` | 409 | control.py:482 | none | raw backend message (generic fallback) | generic fallback |
| `OWNER_CANNOT_LEAVE` | 409 | sessions.py:591 | none | raw backend message (generic fallback) | generic fallback |
| `OWNER_ROLE_FIXED` | 409 | sessions.py:560 | none | raw backend message (generic fallback) | generic fallback |
| `PARENT_NOT_IN_SESSION` | 422 | sessions.py:337 | none | raw backend message (generic fallback) | generic fallback |
| `PROJECT_ALREADY_LINKED` | 409 | workspaces.py:772 | none | raw backend message (generic fallback) | generic fallback |
| `QUEUE_FULL` | 409 | control.py:521 | controlApi.ts:13 | "Too many suggestions are waiting for the leader. Try again after they have reviewed some." | specific |
| `QUEUE_ORDER` | 409 | control.py:400 | controlApi.ts:17 | "Someone asked for control before you. They get the first chance." | specific |
| `QUOTA_EXCEEDED` | 409 | workspaces.py:456 | none | raw backend message (generic fallback) | generic fallback |
| `REASON_REQUIRED` | 422 | collab.py:632 | collabModel.ts:210 | "Say why. Changes to scope or permissions need a reason." | specific |
| `RETENTION_NOT_ELAPSED` | 409 | sessions.py:963 | none | raw backend message (generic fallback) | generic fallback |
| `ROLE_DENIED` | 403 | collab.py:542 | collabModel.ts:195 | "Your role on this team can read this run but not change it." | specific |
| `RUN_ALREADY_LINKED` | 409 | sessions.py:326 | none | raw backend message (generic fallback) | generic fallback |
| `RUN_HAS_CHILDREN` | 409 | sessions.py:369 | none | raw backend message (generic fallback) | generic fallback |
| `SELF_HANDOFF` | 422 | collab.py:708 | collabModel.ts:212 | "You already lead this run. Pick a teammate to hand it to." | specific |
| `SELF_TRANSFER` | 422 | control.py:469 | controlApi.ts:26 | "The session already belongs to that person." | specific |
| `SESSION_FULL` | 409 | collab.py:492 | collabModel.ts:201 | "This run has reached its limit of people. Ask the leader to make room." | specific |
| `SESSION_HAS_ACTIVE_RUNS` | 409 | sessions.py:897 | none | raw backend message (generic fallback) | generic fallback |
| `SESSION_NOT_ACTIVE` | 409 | sessions.py:328 | none | raw backend message (generic fallback) | generic fallback |
| `SESSION_NOT_ARCHIVED` | 409 | sessions.py:876 | none | raw backend message (generic fallback) | generic fallback |
| `SESSION_NOT_DELETED` | 409 | sessions.py:955 | none | raw backend message (generic fallback) | generic fallback |
| `STAGING_MISMATCH` | 409 | api.py:1402 | none | raw backend message (generic fallback) | generic fallback |
| `STALE_INTENT_VERSION` | 409 | control.py:782 | controlApi.ts:14 | "The run's plan changed while you were looking. Reload and try again." | specific |
| `VALIDATION_ERROR` | 422 | sessions.py:119 | none | raw backend message (generic fallback) | generic fallback |
| `VERSION_CONFLICT` | 409 | sessions.py:416 | none | raw backend message (generic fallback) | generic fallback |
| `WORKSPACE_MISMATCH` | 409 | sessions.py:331 | none | raw backend message (generic fallback) | generic fallback |
| `WORKSPACE_NOT_ACTIVE` | 409 | sessions.py:623 | none | raw backend message (generic fallback) | generic fallback |
| `WORKSPACE_NOT_ARCHIVED` | 409 | workspaces.py:878 | none | raw backend message (generic fallback) | generic fallback |

`MEMBER_LIMIT_REACHED`, `OWNER_CANNOT_LEAVE`, `LAST_OWNER`, `STAGING_MISMATCH` and the 429 limiter
answer are all in the **generic fallback** class in the shared-run panel: the user sees the server's
own message, not a plain sentence. No wording ruling is made.

## Vitest evidence
Draft `collab.codes.test.tsx` copied into the snapshot's run folder; `node_modules` was symlinked from
the main checkout (no install). Command printed: `./node_modules/.bin/vitest run "app/projects/[projectId]/runs/[runId]/collab.codes.test.tsx" --reporter=basic`.
Runs: `Test Files 1 passed (1), Tests 2 passed (2)` twice, and again after restoring the controls.
Three controls, each `grep -cF` = 1: `NOT_LEADER` text in collabModel.ts → `AssertionError: plain NOT_LEADER`;
`LEASE_HELD` text in controlApi.ts → `AssertionError: friendly LEASE_HELD`; `plainError` return → `null`
→ `AssertionError: plain BAD_ACTION`. All restores `cmp IDENTICAL`.
