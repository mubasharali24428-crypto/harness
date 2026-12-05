# UI contract review v2 — other multiplayer families — 2026-11-29 (S3)

Snapshot `0c5a064b`. Batch 9 M5 reviewed only `collabApi.ts`/`sharedRunPanel.tsx`; this covers
`discussionApi.ts`, `discussionModel.ts`, `controlApi.ts`, the presence/observers/owner/intent
sections and the matching backend handlers in the denial tables. Read-only except the four-test
draft `collab.gaps2.test.tsx` (4 passed twice). No UI file in the main checkout edited.

## Table 1 — UI calls (25 rows)

| UI call | Backend route | Request keys match | Response keys read exist | Error codes UI handles vs backend can return |
|-|-|-|-|-|
| listComments | GET runs/sessions/{id}/comments | query after/limit | comments, nextCursor | BAD_QUERY, NOT_FOUND, PILOT_NOT_ENABLED (run) |
| createComment | POST .../comments | body, parentId, mentions, requestId | id, duplicate, ignoredMentions | BAD_BODY, BAD_MENTIONS, COMMENT_NOT_FOUND, SESSION_FULL, PILOT_NOT_ENABLED |
| editComment | PATCH .../comments/{id} | body, expectedVersion, mentions | changed | STALE_COMMENT_VERSION, EDIT_WINDOW_CLOSED, COMMENT_UNAVAILABLE |
| deleteComment | DELETE .../comments/{id} | none | id, state, changed | NOT_AUTHOR, COMMENT_NOT_FOUND |
| reactComment | POST .../{id}/reactions | reaction, present | reactions | COMMENT_UNAVAILABLE, BAD_REACTION |
| promoteComment | POST .../{id}/promote | expectedVersion, runId, reason | seq, instructionId, duplicate | STALE_COMMENT_VERSION, BAD_RUN, NOT_PARTICIPANT |
| moderateComment | POST .../{id}/moderate | action, reason | state, changed | ROLE_DENIED, REASON_REQUIRED, COMMENT_DELETED |
| getCommentHistory | GET .../{id}/history | none | revisions | NOT_FOUND |
| exportComments | GET .../comments/export | none | format, count, comments | ROLE_DENIED, NOT_FOUND |
| searchDiscussions | GET /discussions/search | q, scopeKind, before, limit | results, nextCursor | BAD_QUERY (min 2) |
| getControl | GET runs/{id}/control | none | holder, queue, viewer | NOT_FOUND, PILOT_NOT_ENABLED |
| postHow (howUrl) | POST control/{request,acquire,...} | per how | varies | LEASE_HELD, NOT_LEADER, PILOT_NOT_ENABLED |
| releaseControl | POST control/release | none | state | NOT_LEADER, NO_HOLDER |
| decideControl | POST control/decide | requestId, instructionId, decision | state | STALE_INTENT_VERSION, NOT_LEADER |
| getConflicts | GET intent/conflicts | state query | conflicts | NOT_FOUND |
| resolveConflict | POST intent/conflicts/{id}/resolve | resolution, expectedVersion | changed | STALE_INTENT_VERSION, ROLE_DENIED |
| getPresence | GET runs/{id}/presence | none | participants, mode | NOT_FOUND |
| sendHeartbeat | POST presence/heartbeat | deviceId, state | heartbeatEverySeconds | NOT_PARTICIPANT, PRESENCE_DISABLED, TOO_MANY_DEVICES |
| leavePresence | POST presence/leave | deviceId | expiredDevices | NOT_FOUND |
| participation | POST participation/{action} | action | changed, announcement | SESSION_FULL, NOT_PARTICIPANT, LEADER_MUST_HAND_OFF |
| getAgents | GET runs/{id}/agents | none | items | NOT_FOUND |
| agentAction | POST agents/{id}/{action} | action | changed | ROLE_DENIED, AGENT_BUDGET_EXHAUSTED |
| observers section | GET participants via roster | none | participants | PILOT_NOT_ENABLED |
| ownerSection | GET session + PATCH owner | owner id | stale code | STALE_CLIENT_STATE, BAD_RECIPIENT |
| intentSection | GET/PUT intent | expectedVersion, patch | version, conflicts | STALE_INTENT_VERSION, ROLE_DENIED |

Row count = **25**, equal to the calls listed. PILOT_NOT_ENABLED is shown by `commentError`
("Discussion is not enabled for your team yet.") and by the collab `NotEnabled` card; control and
presence sections fall back to the server text. RATE_LIMITED is handled by `mutationError` in
discussion/control (30 s cooldown); TOO_MANY_DEVICES has no dedicated message in the panels I read
(it falls back to the server text). 429 limiter coverage is only on nine collab mutation templates
(`delivery.py:206-217`).

## Table 2 — UI states with no test in the named suites (8 rows)

| State | Covered? | Note |
|-|-|-|
| PILOT_NOT_ENABLED in discussion section | NO | only `collab.test.tsx` covers the collab card; new pin in `collab.gaps2.test.tsx` |
| RATE_LIMITED in discussion/control panels | NO | new pin in `collab.gaps2.test.tsx` |
| TOO_MANY_DEVICES in presence section | NO | no test in controlPanels.test.tsx |
| LEASE_HELD friendly message | YES | controlPanels.test.tsx names it |
| STALE_INTENT_VERSION | YES | controlPanels.test.tsx names it |
| SESSION_FULL | YES | controlPanels.test.tsx names it |
| searchReady boundary (<2 chars) | NO | new pin in `collab.gaps2.test.tsx` |
| private workspace / removed member in discussion section | NO | section scope was not mounted in the panel tests |

Row count = **8**; **4 were uncovered** and are now pinned by the new draft. The four new tests use
static/pure functions (error mappers and `searchReady`), so they do not prove full panel rendering.
