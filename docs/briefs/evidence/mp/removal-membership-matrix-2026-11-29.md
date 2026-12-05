# Real removal and erasure effects on multiplayer membership — 2026-11-29 (S2)

Snapshot `0c5a064b`. Draft `test_mp_removal_memberships.py` (4 passed twice in section1) uses the
**real** `DELETE /teams/{team}/members/{user}` route (`teams_api.py:160-189`) on the roster
fixtures, after seeding session/workspace/org/inbox/presence rows. **Pins current behaviour,
no ruling.** File:line values below were printed before writing.

## Table (rows = tables, columns = the two events)

| Table | (a) member removed from team | (b) account erased |
|-|-|-|
| team_members | dead seat: `removed_at` set, `user_id` NULL, `removed_user_id` keeps old id (`teams_api.py:174`, `memberships.py:44-51`) | dead seats anonymised: `user_id` NULL, `removed_user_id` NULL, display `Deleted user` (`erasure.py:123-129`) |
| session_members | row KEPT (observed `[1,...]` in the pin); no delete in `teams_api.py:165-175` | display_name replaced by `Deleted user` (`erasure.py:121-122`) |
| workspace_members | row KEPT (not touched by team removal; `teams_api.py:165-175`) | row DELETEd by user id (`erasure.py:37`, `workspace_members` in PURGE_BY_USER) |
| org_members | row KEPT for a team-level removal (`teams_api.py:165-175`); org-level removal uses `soft_remove_seats` too (`orgs.py:116`) | row DELETEd by user id (`erasure.py:36`) |
| auth_sessions | rows for this team DELETEd (`teams_api.py:168-172`); this is why R3's "removed principal" cannot exist | rows DELETEd (`erasure.py:30`) |
| run_participants | KEPT (`erasure.py:62`, batch 12 matrix row 10) | KEPT with opaque id (`erasure.py:62`) |
| control_leases | KEPT (`erasure.py:60`) | KEPT (`erasure.py:60`) |
| run_handoffs | NOT FOUND in removal or erasure lists (`erasure.py:25-63`) | NOT FOUND |
| notification_inbox | KEPT by team removal (observed count 1 in the pin) | DELETEd by user id (`erasure.py:32`) |
| notification_preferences | NOT FOUND in removal path | DELETEd by user id (`erasure.py:32`) |
| presence_records | KEPT by team removal (observed count 1) | DELETEd by user id (`erasure.py:35`) |

## After re-seating the same user id

A fresh `team_members` row with `user_id = u` is inserted; the dead seat remains, so two rows
mention the id (`test_re_seating_the_same_user_gives_a_fresh_active_seat`). The other membership
rows (session/workspace/org) are never recreated by re-seating, and the old auth sessions are gone,
so a new token is required.

NEEDS-REVIEWER-RUN (no browser/Postgres here): passing that new token into the section7 run view
to see session comments and session/workspace scope-preferences after re-seating. The section1
fixture's `roster_client` does not mount the notifications or discussion routers, so the
scope-preference 200 path is **not** claimed by any test in this batch (R3's workspace case
returned 404 because no workspace row existed).

## Erasure

Erasure is a separate route (`POST /api/v1/account/erasure`, `erasure.py:77-134`): it deletes
per-person rows, pseudonymises the account (`:130-132`), anonymises authored content via part 50
(`:56`), keeps collaboration/governance evidence (`:55-63`), refuses while a retention hold
covers a run the person touched (`:104-115`) and writes `account.erased` (`:133`).

## Open questions for a person (questions only)

1. Should team removal also delete or mark the session/workspace/org membership rows it leaves behind?
2. Should re-seating a user restore their old session/workspace memberships, or is a fresh invite expected?
3. Is keeping run_handoffs rows after erasure intended, given the opaque-id evidence rule?
