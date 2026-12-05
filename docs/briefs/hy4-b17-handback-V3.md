# hy4 batch 17 hand-back — V3 (real-app leftover cap)

## Assumptions
One scratch app mounts the real teams/invites/orgs/workspaces/sessions routers over one SQLite schema. Fixture setup reuses existing section1 helpers; all asserted actions are routes; SQL only seeds users/team and the 97 agent rows. No production edit; no ruling.
Plan: 1. assemble app -> verify: 7 tests; 2. leftovers/re-seat/cap -> verify: answers; 3. five controls -> verify: FAIL + cmp; 4. table.

## Status / duration
DONE. 2026-11-29 ~10:43–10:50 PKT (~00:07).

## Files
- `docs/briefs/evidence/mp/test_mp_leftover_caps_real_app.py` (7 passed twice).
- `docs/briefs/evidence/mp/leftover-caps-real-app-2026-11-29.md`.

## Counts as printed
`7 passed in 0.62s`, second `7 passed in 0.77s`. A real team DELETE leaves rows in session/workspace/org; all three are listed with accessLost on the session. At 99 active (including the dead row) a new user gets 201, the 101st gets 409 MEMBER_LIMIT_REACHED; updating an existing active row at 100 skips the cap check. Grep for leave/purge/remove_member over four modules printed 21 lines (first 12 shown): no route was found that deletes a removed member's leftover rows.

## Negative-control evidence
Five files cp-backed; each exact target `grep -c` = 1:
1. sessions.py `        text("SELECT COUNT(*) FROM session_members WHERE session_id=:s AND status='active'"),` → add ` AND 1=0` → `assert 201 == 409`.
2. workspaces.py `            text("SELECT user_id, role FROM workspace_members WHERE workspace_id=:w"` → add ` AND 1=0` → 2 failures.
3. orgs.py `" JOIN users u ON u.id = m.user_id WHERE m.org_id = :o AND m.removed_at IS NULL"` → add ` AND 1=0` → 2 failures.
4. teams_api.py `    await soft_remove_seats(db, user_id, " AND team_id = :t", {"t": team_id})` → `    pass  # MUTATION-V3-4` → 1 failure.
5. memberships.py `... user_id = NULL"` → `... user_id = user_id"` → 1 failure.
All restores: `cmp IDENTICAL`.

## Least sure of
The re-seat step reverses the soft removal and mints a bearer in fixture setup because a route-only re-seat needs a real login UI: **NEEDS-REVIEWER-RUN**. "No route closes a leftover" is grep-based.
