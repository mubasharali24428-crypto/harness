# hy4 batch 17 hand-back — V5 (UI error codes)

## Assumptions
Backend codes extracted mechanically from the named modules; UI mapping read from section7. Snapshot section7 used with node_modules symlinked from the main checkout (no install). No src edit; no wording ruling.
Plan: 1. print regex/file list/68 codes -> verify: count; 2. locate UI mapping or fallback -> verify: exact strings; 3. vitest draft twice -> verify: 2 passed; 4. three controls -> verify: FAIL + cmp; 5. table.

## Status / duration
DONE. 2026-11-29 ~10:56–11:01 PKT (~00:05).

## Files
- `docs/briefs/evidence/mp/collab.codes.test.tsx` (2 passed three times).
- `docs/briefs/evidence/mp/ui-error-code-coverage-2026-11-29.md` (68-code table).

## Counts as printed
`Test Files 1 passed (1), Tests 2 passed (2)` twice, and again after restores. Command: `./node_modules/.bin/vitest run "app/projects/[projectId]/runs/[runId]/collab.codes.test.tsx" --reporter=basic`. 68 codes / 160 sites from the printed regex over 10 files. `PLAIN_ERRORS` has 26 codes (collabModel.ts:190-216), `MESSAGES` 19 (controlApi.ts:11-30); the rest use the generic fallback `plainError(e) ?? (e instanceof ApiError ? e.message : ...)` at sharedRunPanel.tsx:366,408 — the user sees the raw backend message. This includes MEMBER_LIMIT_REACHED, OWNER_CANNOT_LEAVE, LAST_OWNER and STAGING_MISMATCH. PILOT_NOT_ENABLED is handled separately at :365.

## Negative-control evidence
collabModel.ts/controlApi.ts cp-backed; each target `grep -cF` = 1:
1. `  NOT_LEADER: "Only the person leading this run can do that.",` → `  NOT_LEADER: "MUTATED text.",` → `AssertionError: plain NOT_LEADER: expected 'MUTATED text.'`.
2. `  LEASE_HELD: "Someone else holds control right now. Request it instead.",` → `  LEASE_HELD: "MUTATED text.",` → `AssertionError: friendly LEASE_HELD`.
3. `  return Object.prototype.hasOwnProperty.call(PLAIN_ERRORS, code) ? PLAIN_ERRORS[code] : null;` → `  return null;  // MUTATION-V5-3` → `AssertionError: plain BAD_ACTION`.
All restores: `cmp IDENTICAL`.

## Least sure of
The 429 limiter UI text is classified from the mapping functions, not reproduced with a live 429 response; no browser run.
