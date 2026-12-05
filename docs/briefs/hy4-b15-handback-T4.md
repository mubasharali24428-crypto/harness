# hy4 batch 15 hand-back — T4 (leftovers of a removed member)

## Assumptions

Snapshot `e92fd5a6`; section1 venv, real roster/session/workspace routes on an in-memory SQLite built from Base + migrations (PG-only `IF NOT EXISTS` statements skipped). Pins current behaviour; no ruling.

Plan: 1. seed real memberships -> verify: removal route 204. 2. five pins -> verify: counts twice. 3. four negative controls -> verify: FAIL + cmp. 4. leftover x question table -> verify: rows with file:line.

## Status / duration

DONE. 2026-11-29 09:13–09:17 PKT (~00:04).

## Files written

- `docs/briefs/evidence/mp/test_mp_removal_leftovers.py`
- `docs/briefs/evidence/mp/removal-leftovers-2026-11-29.md`

## Counts as printed

`5 passed in 0.37s` first; `5 passed in 0.43s` second; second combined section1 run `13 passed, 40 warnings in 0.82s`.

Findings: session_members and workspace_members leftovers remain and are still listed by the real list routes (`sessions.py:448-456`, `workspaces.py:676-679`); the removed person's old token is 401; a fresh team seat does not recreate memberships but the old `active` session_members row is still present. Capacity/ownership guards were not found; they are listed as open questions, not answers.

## Negative-control evidence

`sessions.py`, `workspaces.py`, `teams_api.py` backed up; each target `grep -c` = 1 and confirmed FAIL:

1. sessions roster query `AND 1=0`: `FAILED ...test_session_members_leftover_listed` (`assert 0 == 1`).
2. workspaces list query `AND 1=0`: `FAILED ...test_workspace_members_leftover_listed` (`assert False`).
3. `soft_remove_seats` call removed: `FAILED ...test_removed_seat_is_dead` (`AttributeError: 'NoneType' has no attribute 'user_id'`).
4. auth_sessions DELETE disabled: test stayed green — **redundant guard**; the other guard is the seat lookup in `auth.py:124-131`. Restored and recorded honestly.

All restores cmp IDENTICAL.

## Least sure of

The re-seating claim is pinned at SQL level and via the old token, not with a newly minted bearer token in the section7 UI (NEEDS-REVIEWER-RUN).
