# hy4 batch 14 hand-back — S1 (close batch 13 gaps)

## Assumptions

Snapshot `0c5a064b`; clock frozen **10 minutes inside** the 3600 s TTL for all state-guard tests so expiry cannot explain a refusal (batch 13 lesson b). Every mutation target checked with grep -c (all 1) and confirmed to FAIL before restore. States reached through real routes. No production edit.

Plan: 1. fill approved×decide deny -> verify: state/audit asserted. 2. re-pin state guards inside TTL -> verify: widening claim CAS fails. 3. leave/handoff and control-request -> verify: pins. 4. session admin + engine gate -> verify: pins. 5. v4/v2 tables -> verify: true counts.

## Status / duration

DONE. 2026-11-29 08:11–08:19 PKT (~00:08).

## Files written

- `docs/briefs/evidence/mp/test_mp_batch13_gaps.py` (12 tests)
- `docs/briefs/evidence/mp/approval-state-table-v4-2026-11-29.md` (88 rows, 0 UNTESTED, stale headers removed; v3/v2 kept)
- `docs/briefs/evidence/mp/executing-recovery-table-v2-2026-11-29.md` (engine-gate row corrected)

## Counts as printed

`12 passed, 279 warnings in 2.70s` first; `12 passed, 279 warnings in 2.37s` post-restore; combined second run `26 passed, 536 warnings in 3.29s`.

Corrections carried: approved×decide deny = 409 NOT_PENDING; claim/complete/decide guards pinned inside TTL; `participation.leave` cancels only a handoff addressed to the leaver; `control.request` (like `acquire`, `control.py:333`) calls `collab.join`, so a non-participant can request (needs a holder, else 409 CONTROL_FREE); cross-team admin session read is 404; `collab.pending_approval` is None for an executing row while retention treats it open (`retention.py:39,91`).

## Negative-control evidence

Files backed up with cp; all five mutations uniqueness-checked (grep -c = 1) and each confirmed FAIL:

1. claim CAS `state IN ('approved','executing')`: `3 failed` claim-again pins; `S1 NC1 cmp: IDENTICAL`.
2. handoff-cancel `AND 1=0`: `FAILED ...test_leaver_cancels_a_pending_handoff_addressed_to_them` (`- cancelled + pending`); `S1 NC2 cmp: IDENTICAL`.
3. `ok = True` in `_session_access`: `FAILED ...test_cross_team_admin_cannot_read_team_b_session` (`assert (200 == 404)`); `S1 NC3 cmp: IDENTICAL`.
4. pending_approval SQL includes executing: `FAILED ...test_executing_row_does_not_hold_the_engine_gate` (`assert '<id>' is None`); `S1 NC4 cmp: IDENTICAL`.
5. decide CAS without `state = 'pending'`: `FAILED ...test_approved_decide_deny...` (`assert (200 == 409)`); `S1 NC5 cmp: IDENTICAL`.

## Least sure of

The control-request pin needs a live holder; I did not separate the "non-participant" aspect from the "no holder" aspect with a dedicated setup, though the route's `collab.join` call at control.py:333 was read.
