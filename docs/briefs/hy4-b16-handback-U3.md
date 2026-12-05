# hy4 batch 16 hand-back — U3 (caps and ownership with leftovers)

## Assumptions
Snapshot e92fd5a6; section1 venv. Real roster removal, session and workspace routes; raw SQL only seeds agent rows to reach the cap and re-seats a team member. No production edit; no ruling.
Plan: 1. run prior 5-test draft -> verify: 10 tests after additions; 2. print every grep for a "none" claim -> verify: lines shown; 3. six controls -> verify: FAIL + cmp; 4. table -> verify: file:line.

## Status / duration
DONE. 2026-11-29 ~10:07–10:11 PKT (~00:04).

## Files
- `docs/briefs/evidence/mp/test_mp_session_cap_leftovers.py` (10 passed twice).
- `docs/briefs/evidence/mp/leftover-caps-ownership-2026-11-29.md` (leftover x question table).

## Counts as printed
`5 passed` before additions; `10 passed in 1.07s` after; second run `10 passed in 1.06s`.

T4's "no cap found" is corrected: sessions.py:36,469-472 counts ALL active rows, so a removed member's leftover active row still fills the 100-seat cap (100th add 201, 101st 409 MEMBER_LIMIT_REACHED). The roster marks it accessLost (sessions.py:448-456). Owner-only routes are 403 for a remaining member with a dead owner; admin can rename. Workspace LAST_OWNER (workspaces.py:715-720) holds for a dead owner until another owner is added. Org member rows survive a team-seat removal (orgs.py:793-800). Re-seating reactivates the SAME sm1 row with the role in the add request, not the old owner role (sessions.py:463-477). Printed greps: sessions.py has OWNER_CANNOT_LEAVE but no LAST_OWNER; workspaces.py/orgs.py have no member-seat cap (only owner-count guards and DEFAULT_MAX_PER_TEAM).

## Negative-control evidence
sessions.py/workspaces.py/orgs.py cp-backed; each target `grep -c` = 1.
1. cap COUNT + `AND 1=0` -> 100th add 201 (`assert 201 == 409`).
2. has_access forced true -> accessLost pin failed (first attempt forced false and was vacuous; reported and replaced).
3. OWNER_CANNOT_LEAVE -> pass -> owner row removal 204.
4. reactivation UPDATE + `AND 1=0` -> re-seated row kept role owner.
5. workspace LAST_OWNER -> pass -> dead owner removal 204.
6. workspace member list + `AND 1=0` -> leftover not listed.
All restores: `cmp IDENTICAL`.

## Least sure of
Org leftover uses a fixture with only the orgs router mounted (team removal simulated by SQL); workspace/org "no member cap" is grep-based, not exhaustive.
