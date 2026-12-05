# hy4 batch 11 hand-back — P2 (approval state machine)

## Assumptions

Snapshot `0c5a064b`; collab SQLite fixture, pilot flags deleted. Table cell = next state or refusal / audit / existing test id, or UNTESTED. No production edit.

Plan: 1. read transitions -> verify: 88 cells. 2. draft gap tests -> verify: pass count. 3. four negative controls -> verify: failing lines + cmp. 4. table -> verify: 88 rows.

## Status / duration

DONE. 2026-11-28 22:22–22:27 PKT (~00:05).

## Files written

- `docs/briefs/evidence/mp/test_mp_approval_state_gaps.py`
- `docs/briefs/evidence/mp/approval-state-table-2026-11-28.md`

## Counts as printed

`8 passed, 161 warnings in 1.44s`; post-restore `8 passed, 161 warnings in 1.30s`; second combined run `67 passed, 622 warnings in 4.24s`.

## Table

**88 cells** (8 states × 11 events), and the generated table has **88 data rows**. States: pending, approved, rejected, expired, executing, completed, invalidated, amended* (not a stored state). Events: request, amend, decide approve/deny, claim, complete, apply, expire sweep, `_invalidate`, leader change, participant leave. New draft tests cover 8 previously UNTESTED cells.

Live-PG-only cells for the reviewer: `test_concurrent_approve_and_reject_have_one_winner`, `test_pending_approval_and_guidance_cursor_survive_restart`, `test_collab_audit_rows_form_one_valid_hash_chain_under_concurrency` — all skip here without `HARNESS_TEST_PG` (NEEDS-REVIEWER-RUN).

## Negative-control evidence

`collab.py` backed up with cp; mutations/reverts via edit tool; cmp after each restore.

1. `expire_stale_approvals` state filter removed: `FAILED ...test_expire_sweep_leaves_an_approved_row_untouched` with `assert ['b646e6f3-…'] == []`; cmp `P2 NC1 cmp: IDENTICAL`.
2. `_invalidate` state filter removed: `FAILED ...test_invalidate_leaves_an_executing_row_untouched` with `assert 1 == 0`; cmp `P2 NC2 cmp: IDENTICAL`.
3. `decide_approval` CAS `state='pending'` removed: `FAILED ...test_decide_on_invalidated_approval_is_not_pending` with `assert (200 == 409)`; cmp `P2 NC3 cmp: IDENTICAL`.
4. `amend_approval` CAS extended to rejected: `FAILED ...test_amend_after_rejection_is_refused` with `assert (200 == 409)`; cmp `P2 NC4 cmp: IDENTICAL`.

## Least sure of

Some cells marked UNTESTED (mostly rejected/expired × leader-change/participant-leave) may have indirect coverage in tests I did not recognize by name; I marked them UNTESTED rather than infer it.
