# hy4 batch 9 hand-back — M5 (frontend/backend contract drift, review only)

## Assumptions

Same snapshot `0c5a064b`. The snapshot's `section7/node_modules` does not exist; the main checkout's does, so the unit run was executed in the main checkout with `npx vitest run` and no install. No UI or backend file edited. Route lookup used `section4/openapi.json` plus the handlers; response keys come from handlers because the openapi document declares untyped response objects for these routes.

Plan: 1. list every call in `collabApi.ts` -> verify: 12 rows. 2. map each to a backend route and keys -> verify: row count 12. 3. list 7 named UI states -> verify: row count 7. 4. run the unit test -> verify: printed count. No negative controls apply (no new tests).

## Status / duration

DONE. 2026-11-28 21:39–21:41 PKT (~00:02).

## Files written

- `docs/briefs/evidence/mp/ui-contract-review-2026-11-28.md`

## Command result as printed

Run 1: `Test Files  1 passed (1)`, `Tests  37 passed (37)`, `Duration  856ms`.
Run 2: `Test Files  1 passed (1)`, `Tests  37 passed (37)`, `Duration  830ms`.

## Findings in the two tables

Table 1 has **12 rows**, equal to the 12 API call sites in `collabApi.ts`. Two rows are marked "partially" matching: `sendRedirect` reads `instructionId` (produced by the control queue, not declared in the openapi request/response schema) and `openCollabSocket` reads `fingerprint` while ignoring `expiresInSeconds` and never renewing the 30-second ticket. Table 2 has **7 rows**, equal to the 7 states listed; **4 are uncovered** by `collab.test.tsx` and `multiplayer.e2e.ts`: empty roster, leader expired mid-view, socket-down/20 s live poll, and rate-limit cooldown in these two files (the cooldown helper is tested in `realtimeCore.test.ts:278-282`, outside the two named files).

NEEDS-REVIEWER-RUN: `multiplayer.e2e.ts` (needs browser + live app). No negative controls: this was a read-only review, no test draft was added.

## Least sure of

Whether `instructionId` in the redirect response is a genuine contract addition or a stale field the panel no longer needs; the openapi entry does not declare it, so I could only confirm it exists in the control queue path.
