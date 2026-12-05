# hy4 batch 10 hand-back — N2 (four uncovered UI states)

## Assumptions

Snapshot `0c5a064b`; snapshot's `section7/node_modules` was absent, so I symlinked the main checkout's existing `node_modules` into the snapshot (snapshot-only, no install, no git write) and ran vitest with the snapshot's own `vitest.config.ts`. No UI file in the main checkout was edited. The four states come from `ui-contract-review-2026-11-28.md`: empty roster, leader expired mid-view, socket-down/20 s poll, rate-limit cooldown.

Plan: 1. read the static-render mocking pattern -> verify: draft follows it. 2. draft four tests -> verify: pass count. 3. run twice -> verify: identical counts. 4. four negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 21:51–21:57 PKT (~00:06).

## Files written

- `docs/briefs/evidence/mp/collab.gaps.test.tsx` (draft; copied next to `collab.test.tsx` in the snapshot to run)

## Counts as printed

First passing run: `Test Files 1 passed (1)`, `Tests 4 passed (4)`, duration 739 ms.
Second run after all restores: `Test Files 1 passed (1)`, `Tests 4 passed (4)`, duration 539 ms.
(An earlier failing iteration was corrected in the draft: the empty-roster case originally asserted a string that appears only when there are pending approvals.)

## Negative-control evidence

Four files backed up with `cp … .mine` in the snapshot; mutations/reverts via the edit tool; restores proved with `cmp`.

1. `sharedRunPanel.tsx` "No one has joined yet." → "The roster is empty.": `× uncovered state: empty roster …` `AssertionError: expected '<section …' to contain 'No one has joined yet.'`, `Tests 1 failed | 3 skipped (4)`; cmp `N2 NC1 cmp: IDENTICAL`.
2. `collabModel.ts` "the run has no leader to decide" → "a leader will decide": `× uncovered state: leader expired mid-view …` `AssertionError: expected 'Execution is blocked by 1 pending req…' to contain 'the run has no leader to decide'`; cmp `N2 NC2 cmp: IDENTICAL`.
3. `realtimeCore.ts` `if (live) return 20_000` → `30_000`: `× uncovered state: socket down / safety poll …` `AssertionError: expected 30000 to be 20000`; cmp `N2 NC3 cmp: IDENTICAL`.
4. `collabApi.ts` dropped `err.retryAfter = ra`: `× uncovered state: rate limit cooldown …` `AssertionError: expected undefined to be 12`; cmp `N2 NC4 cmp: IDENTICAL`.

## Least sure of

Whether the socket-down test is a full state test: it pins the poll-delay function and the Retry-After plumbing, but the React hook's 3 s→20 s interval switch itself is not exercised in the node environment (no jsdom).
