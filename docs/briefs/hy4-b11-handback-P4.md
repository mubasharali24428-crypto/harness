# hy4 batch 11 hand-back — P4 (erasure and removal)

## Assumptions

Snapshot `0c5a064b`. Sources read: `harness_identity/{erasure,memberships,workspaces,sessions}.py`, `section1/migrations/0035_run_collaboration.sql`, section4 `retention.py`, `discussion.purge_expired`, `notify.purge_old`, `exports._execute`. NOT FOUND means no code path was found, not that behavior is absent. No production edit.

Plan: 1. build 9×4 matrix -> verify: 36 cells. 2. draft pins -> verify: pass count. 3. three negative controls -> verify: failing lines + cmp.

## Status / duration

DONE. 2026-11-28 22:30–22:33 PKT (~00:03).

## Files written

- `docs/briefs/evidence/mp/test_mp_erasure_edges.py`
- `docs/briefs/evidence/mp/erasure-removal-matrix-2026-11-28.md`

## Counts as printed

`5 passed, 50 warnings in 0.90s`; post-restore `5 passed, 50 warnings in 0.97s`; second combined run `67 passed, 622 warnings in 4.24s`.

## Matrix summary

9 tables × 4 events = **36 cells**, each with file:line or NOT FOUND. Notable: erasure purges `presence_records` and `notification_inbox` by user (`erasure.py:32,35`) but keeps `run_participants`, `control_leases`, comments and reactions (`erasure.py:55-63`); soft team removal only edits `team_members` (`memberships.py:37-52`); section4 retention clears final approval diffs and deletes collab events (`retention.py:132-140`); discussion purge blanks comment/revision text (`discussion.py:1045-1084`); notify purge deletes read/dismissed inbox rows (`notify.py:370-388`); audit rows are kept and `account.erased` is added (`erasure.py:133-134`). Open questions are in P6.

## Negative-control evidence

Three files backed up with cp; mutations/reverts via edit tool; cmp after each.

1. `erasure.py` remove `presence_records` from PURGE_BY_USER: `FAILED test_erasure_table_lists_pin` with `KeyError: 'presence_records'`; cmp `P4 NC1 cmp: IDENTICAL`.
2. `presence.py` heartbeat retention cut moved to year 2000: `FAILED test_heartbeat_purges_presence_rows_older_than_retention_pin` with `assert [(1,)] == []`; cmp `P4 NC2 cmp: IDENTICAL`.
3. `discussion.py` revision blanking made a no-op: `FAILED test_discussion_retention_blanks_body_and_revisions_pin` with `assert False`; cmp `P4 NC3 cmp: IDENTICAL`.

An earlier mutation (changing the retention cut forward) did not fail the test because the DELETE still matched the 2020 row; it was reverted (cmp identical) and replaced with the control above.

## Least sure of

Whether the NOT FOUND cells are genuinely absent behavior or handled in a route I did not find; the matrix records them as NOT FOUND, not as "nothing happens".
