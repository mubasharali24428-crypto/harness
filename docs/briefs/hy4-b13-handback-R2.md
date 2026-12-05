# hy4 batch 13 hand-back — R2 (8 approval cells, leave and lapse)

## Assumptions

Snapshot `0c5a064b`. States reached only through real routes (request, decide, redirect, claim, complete, expiry sweep) — never by writing `state`. Local fixture mounts `participation.router` beside collab/control and adds `session_runs` plus `projects.workspace_id` after a `PRAGMA table_info` check (batch 12 lessons b/e). No production edit.

Plan: 1. build 8-state setup -> verify: each asserted. 2. draft tests -> verify: pass count twice. 3. four negative controls -> verify: failing lines + cmp. 4. v3 table -> verify: 0 UNTESTED, 88 rows.

## Status / duration

DONE. 2026-11-29 00:15–00:25 PKT (~00:10).

## Files written

- `docs/briefs/evidence/mp/test_mp_approval_leave_lapse.py`
- `docs/briefs/evidence/mp/approval-state-table-v3-2026-11-28.md` (v2 kept)

## Counts as printed

`13 passed, 377 warnings in 2.13s` first; `13 passed, 377 warnings in 1.95s` post-restore; combined second run `50 passed, 870 warnings in 5.89s`.

v3: 88 rows, **0 UNTESTED participant-leave cells**. Additional pins: leader leave is refused while the lease is live and the open handoff stays pending; after a lapse the approval row is unchanged, a new leader may decide, but the requester-turned-leader is refused with `SELF_APPROVAL` until another admin takes over.

## Negative-control evidence

`participation.py` and `collab.py` backed up with cp; each target confirmed unique with `grep -c` (1) before mutation; restores via edit tool + cmp.

1. leave DELETE predicate inverted: `8 failed` requester-leave pins; `R2 NC1 cmp: IDENTICAL`.
2. `SELF_APPROVAL` guard disabled: `FAILED ...test_after_lease_lapse_another_engineer_can_claim_leadership_and_decide` with `assert (200 == 403)`; `R2 NC2 cmp: IDENTICAL`.
3. lease-expiry CAS inverted: `3 failed` lease-lapse pins; `R2 NC3 cmp: IDENTICAL`.
4. leader guard AND DELETE predicate both changed: `FAILED ...test_leader_leave_is_refused...` with `assert (200 == 409)`; `R2 NC4 cmp: IDENTICAL`.

A discarded control (`expire_stale_approvals` filter removed) still passed the expired-state test because that state is reached by the same sweep; it was reverted (cmp identical) and replaced by control 2.

## Least sure of

The leader-leave guard is redundant with the `role <> 'leader'` DELETE predicate; the real control needed both changed. A future refactor that removes one may not change behavior.
