# The 100-seat cap through one real app — 2026-11-29 (V3)

Snapshot `9fdf62b5`. Draft `test_mp_leftover_caps_real_app.py`: **7 passed** twice. One scratch app
mounts the real `teams`, `invites`, `orgs`, `workspaces` and `sessions` routers on one SQLite schema
(printout: it reuses `roster_factory`'s `Base.metadata.create_all` from `test_roster_api.py`, the
0038 loader from `test_orgs.py`, and the 0040/0041 loader from `test_mp_removal_leftovers.py`; the
fixture also creates `case_memory` so list routes can run). All asserted actions are real routes;
SQL seeds users/team and the 97 agent rows used to reach the cap. No production edit; no ruling.

## Table: scope x step x answer (all through routes)

| Scope | Step | Answer | Deciding code |
|-|-|-|-|
| team | admin DELETE member | 204; `team_members.user_id=NULL`, `removed_user_id` set, that team's `auth_sessions` deleted | teams_api.py:131-190; memberships.py:37-51 |
| session | GET members after removal | row still listed with `accessLost=true`; role/status unchanged | sessions.py:448-456,439-444 |
| workspace | GET members after removal | row still listed | workspaces.py:673-681 |
| org | GET members after removal | row still listed (`removed_at IS NULL`, team removal does not touch it) | orgs.py:793-803 |
| session | cap with 99 active incl. the dead owner row | adding a NEW user → 201 (100th); active=100 | sessions.py:36,463-472 |
| session | 101st add (another new user) | 409 `MEMBER_LIMIT_REACHED` | sessions.py:471-472 |
| session | role update of an existing active row at 100 | 201/200 unchanged — the cap check is skipped for an existing active row (`cur is None or status != active`) | sessions.py:466-472 |
| team re-seat | reverse the soft removal + mint a new bearer (fixture setup) | the same session/workspace/org rows come back; exactly one row per scope | sessions.py:463-477; teams_api.py:161-166 |
| routes closing a leftover | grep `leave\|purge\|remove_member\|MEMBER_LIMIT_REACHED` over four modules printed 21 matched lines (first 12 printed): `sessions.py:472,575-591,944`; `workspaces.py:724`; `orgs.py:876-882`; `teams_api.py:132`. Session self-leave sets status `left` and keeps the row; workspace/org remove also keep history. No route was found that deletes a removed member's leftover session/workspace/org row. | none | printed grep above |

The old token is dead because team removal deletes its `auth_sessions` row (teams_api.py:161-166)
and the seat no longer resolves (auth.py:117-130). A route-only re-seat needs a real login flow that
this scratch app has no UI for; the fixture therefore reverses the soft removal and mints a fresh
bearer. **NEEDS-REVIEWER-RUN** for the route-only re-seat with a new UI token.

## Controls

Each file cp-backed; every target `grep -c` = 1; each accepted control seen to FAIL, restored
`cmp IDENTICAL`:

1. `sessions.py:469` cap COUNT + `AND 1=0` → 101st add became 201 (`assert 201 == 409`).
2. `workspaces.py:678` list query + `AND 1=0` → 2 leftover tests failed.
3. `orgs.py:800` `... m.removed_at IS NULL` + `AND 1=0` → 2 tests failed.
4. `teams_api.py:162` `soft_remove_seats(...)` → `pass` → leftover test failed.
5. `memberships.py:50` seat UPDATE kept `user_id = user_id` → leftover test failed.

## Least sure of

"no route closes a leftover" is grep-based over four modules; a route in another module or an admin
purge reachable through a different app path was not searched exhaustively.
