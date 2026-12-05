# Leftover rows of a removed member — 2026-11-29 (T4)

Snapshot `e92fd5a6`. Draft `test_mp_removal_leftovers.py` (section1 venv, real roster/session/workspace routes): **5 passed** twice. Pins current behaviour; no ruling. File:line printed: `teams_api.py:168-175` (auth_sessions DELETE + `soft_remove_seats` at :174), `memberships.py:37-52` (dead seat), `sessions.py:448-456` (`_roster` selects session_members with a `has_access` subquery but no filter) and `:495-502` (list route), `workspaces.py:673-681` (list route filters `removed_at IS NULL` on the membership row, which removal never sets).

| Leftover row | What the route returns after removal | Who can see it | Capacity / ownership effect |
|-|-|-|-|
| session_members (sm1) | listed with old userId/role; `has_access=0` but not filtered (`sessions.py:448-456`) | team admins / session readers | not counted by any session-size cap found; session owner id unchanged (not tested live) |
| workspace_members (wm1) | listed: `removed_at` is NULL because team removal never touches this row (`workspaces.py:676-679`) | workspace readers | not counted by a workspace-seat cap found |
| org_members (om1) | SQL row survives (S2 pin); org-list route not mounted in this fixture | org admins | org owner guard not exercised |
| auth_sessions | deleted for this team (`teams_api.py:168-172`) | nobody | the removed person's old token is 401 even though the membership rows remain |
| team_members (dead seat) | `user_id` NULL, `removed_user_id` set (`memberships.py:44-51`); not listed as active | nobody by user-id lookup | dead seat does not count as an active admin/member (batch 12 pin) |

Re-seating: a fresh `team_members` row with the same user id does not recreate session/workspace
membership; the old session_members row is still `active`, so the person appears in the session
roster again once a new token exists. This was pinned at SQL level (S2/T4), not through a new
bearer token in the section7 UI — NEEDS-REVIEWER-RUN for that last leg.

## Open questions for a person (questions only)

1. Should the session/workspace roster list filter out people whose team seat was removed?
2. Should re-seating a user revive their old session role, or require a new invitation?
3. Is leaving the session/workspace owner id pointing at a removed user intended?

Negative controls: three code mutations were confirmed to fail (sessions roster query, workspaces
list query, `soft_remove_seats` call); a fourth mutation (auth_sessions DELETE disabled) left the
token-dead test green because `get_principal` independently checks the team seat — **redundant
guard**, the other guard is the seat lookup (`auth.py:124-131`, read in batch 11).
