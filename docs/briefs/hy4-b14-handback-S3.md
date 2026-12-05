# hy4 batch 14 hand-back — S3 (other UI families)

## Assumptions

Snapshot `0c5a064b`; snapshot `section7/node_modules` symlinked to the main checkout's existing directory (no install). Read-only review of the named UI files plus the four-test draft. No main-checkout UI edit.

Plan: 1. list API calls -> verify: 25 rows. 2. list uncovered states -> verify: 8 rows. 3. draft 4 pins -> verify: vitest twice. 4. four controls -> verify: uniqueness + FAIL.

## Status / duration

DONE. 2026-11-29 08:24–08:27 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/collab.gaps2.test.tsx`
- `docs/briefs/evidence/mp/ui-contract-review-v2-2026-11-29.md`

## Counts as printed

`Test Files 1 passed (1)`, `Tests 4 passed (4)` twice (462 ms / 482 ms).

Tables: 25 API calls and 8 UI states (4 uncovered and now pinned: PILOT_NOT_ENABLED notice, RATE_LIMITED cooldown, LEASE_HELD message, searchReady boundary — the LEASE_HELD test pins an already-tested code path). Error-code coverage: PILOT_NOT_ENABLED is mapped in discussionApi and shown by the collab card; 429 uses `mutationError` (30 s fallback); TOO_MANY_DEVICES has no panel-specific message; the limiter covers nine collab mutation templates only.

## Negative-control evidence

Four files backed up with cp; each target uniqueness-checked (discussionApi 1, controlApi 1, searchReady 1; cooldown fallback located with grep -n) and confirmed FAIL:

1. `PILOT_NOT_ENABLED` message changed: `Tests 1 failed | 3 skipped (4)` (`expected 'Pilot flag is off.' to contain 'not enabled for your team'`); `S3 NC1 cmp: IDENTICAL`.
2. `cooldownSeconds` fallback 30→60: `Tests 1 failed | 3 skipped (4)` (`Wait 60…`); `S3 NC2 cmp: IDENTICAL`.
3. `LEASE_HELD` message changed: `Tests 1 failed | 3 skipped (4)`; `S3 NC3 cmp: IDENTICAL`.
4. `searchReady` threshold 2→3: `Tests 1 failed | 3 skipped (4)`; `S3 NC4 cmp: IDENTICAL`.

## Least sure of

The four new tests exercise pure mappers/models, not full panel rendering; the "uncovered state" label means no test in the named suites, not that no component code exists.
