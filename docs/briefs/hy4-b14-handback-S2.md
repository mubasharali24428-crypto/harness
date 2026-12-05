# hy4 batch 14 hand-back — S2 (real team removal)

## Assumptions

Snapshot `0c5a064b`; draft run in the snapshot's `section1/tests/` with the section1 venv and the real roster fixtures. Missing tables/columns were added in the test after reading migration SQL (batch 13 lesson e). No production edit.

Plan: 1. use the real DELETE route -> verify: dead seat + session revocation. 2. inspect membership tables -> verify: observed tuple pinned. 3. re-seat -> verify: fresh row. 4. four negative controls -> verify: uniqueness + FAIL.

## Status / duration

DONE. 2026-11-29 08:19–08:24 PKT (~00:05).

## Files written

- `docs/briefs/evidence/mp/test_mp_removal_memberships.py`
- `docs/briefs/evidence/mp/removal-membership-matrix-2026-11-29.md`

## Counts as printed

`4 passed, 4 warnings in 0.38s` first; `4 passed, 4 warnings in 0.36s` second.

Finding: the real route (`teams_api.py:165-175`) deletes only `auth_sessions` for that team and soft-removes `team_members`; `session_members`, `workspace_members` and `org_members` rows are all KEPT (observed `(1,1,1)`), as are notification inbox and presence rows. The reviewer's note that R3's removed principal cannot exist is consistent: its token is gone. Re-seating inserts a fresh seat while the dead row remains.

## Negative-control evidence

`teams_api.py` and `memberships.py` backed up with cp; each target uniqueness-checked (`grep -c` = 1) and confirmed FAIL:

1. auth-session DELETE disabled: `FAILED ...test_real_removal_nulls_the_seat_and_revokes_sessions` (`assert 1 == 0`); `S2 NC1 cmp: IDENTICAL`.
2. `soft_remove_seats` call disabled: same test failed on `seat.user_id is not None`; `S2 NC2 cmp: IDENTICAL`.
3. UPDATE kept `user_id = user_id`: same test failed; `S2 NC3 cmp: IDENTICAL`.
4. extra `DELETE FROM session_members` added: `FAILED ...test_real_removal_keeps_session_workspace_and_org_rows` (`(0,1,1) != (1,1,1)`); `S2 NC4 cmp: IDENTICAL`.

## Least sure of

The scope-preference 200 path after re-seating is NEEDS-REVIEWER-RUN: `roster_client` does not mount the notifications/discussion routers, so I did not claim it.
