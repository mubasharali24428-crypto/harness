# Caps and ownership with leftover rows — 2026-11-29 (U3)

Snapshot `e92fd5a6`. Draft `test_mp_session_cap_leftovers.py`: **10 passed** twice. Real roster removal,
session and workspace routes on the section1 SQLite fixture; the only raw SQL seeds 98 agent rows to
reach the cap quickly and to re-seat a team member. Pins current behaviour; no ruling.

## Printed greps for the "none" claims

- Session cap: `sessions.py:469 SELECT COUNT(*) FROM session_members WHERE session_id=:s AND status='active'`;
  `MAX_MEMBERS = 100` at `sessions.py:36`; refusal at `:471-472`.
- Session last-owner guard: `grep -nE 'LAST_OWNER|OWNER_CANNOT_LEAVE' sessions.py` printed only
  `591: raise _err(409, "OWNER_CANNOT_LEAVE", ...)`. **No `LAST_OWNER` in sessions.py.**
- Workspace member-seat cap: `grep -nE 'MAX_MEMBERS|MEMBER_LIMIT_REACHED|COUNT(*) FROM workspace_members'
  workspaces.py` printed only `717: ... role='owner'` (the LAST_OWNER guard). **No member-seat cap.**
  The test also prints every `MAX_|COUNT(*)|member|seat` line: the only cap is
  `DEFAULT_MAX_PER_TEAM = 50` at `:34`, used for workspaces per team at `:453`.
- Org member-seat cap: the same grep over `orgs.py` printed only
  `247: SELECT COUNT(*) FROM org_members WHERE org_id = :o AND role = 'owner'` (LAST_OWNER).
  **No member-seat cap.** Org LAST_OWNER is `orgs.py:247`.

## Table: leftover x question

| Leftover / question | Answer (pinned) | Deciding code |
|-|-|-|
| 99 active session rows include 2 removed people | adding the 100th → 201; the 101st → 409 `MEMBER_LIMIT_REACHED`; both dead rows counted | sessions.py:36,469-472 |
| does the session owner see dead rows? | yes: the roster lists the row with `status='active'` and `accessLost=true` | sessions.py:448-456, 439-444 |
| can an admin remove a dead row? | yes, but not while it is the owner: owner row → 409 `OWNER_CANNOT_LEAVE`; after transfer → 204 | sessions.py:589-591 |
| can a participant use owner-only routes when the owner is removed? | no: rename, add member and delete all → 403; a team admin can rename | sessions.py:995 (`need="manage"`) |
| is there a session last-owner guard? | none found (printed grep above); only `OWNER_CANNOT_LEAVE` | sessions.py:591 |
| transfer ownership to a removed person | accepted if their leftover session row is still `active` — `BAD_RECIPIENT` checks the session row, not the team seat | sessions.py:1007-1011 |
| workspace members list with a removed person | the leftover row is still listed | workspaces.py:673-681 |
| workspace member-seat cap | none found (printed grep above); only `DEFAULT_MAX_PER_TEAM` for workspaces per team | workspaces.py:34,453 |
| workspace dead owner row | cannot be removed while it is the only owner → 409 `LAST_OWNER`; once the admin is made owner → 204 | workspaces.py:715-720,723-737 |
| org members list with a team seat removed | the org member row is still listed (`removed_at IS NULL`, team removal does not set it) | orgs.py:793-800; teams_api.py:77,95 |
| org member-seat cap | none found (printed grep above); only LAST_OWNER | orgs.py:247 |
| re-seating the same person | the old `sm1` row is reactivated with the role in the ADD request (`participant`), not the old `owner` role; no invitation route is needed | sessions.py:463-477 |

## Controls

`sessions.py`, `workspaces.py`, `orgs.py` backed up with cp. Every target was `grep -c` = 1 before
mutation. Accepted controls, each seen to FAIL and restored `cmp` IDENTICAL:

1. session cap COUNT + `AND 1=0` → 100th add became 201 (`assert 201 == 409`).
2. `has_access` subquery forced true → `accessLost` pin failed. (First attempt forced it false and
   was vacuous — reported honestly and replaced.)
3. `OWNER_CANNOT_LEAVE` guard removed → owner row removal became 204.
4. reactivation UPDATE + `AND 1=0` → re-seat left the row `owner` instead of `participant`.
5. workspace `LAST_OWNER` guard removed → dead owner removal became 204.
6. workspace list query + `AND 1=0` → dead row no longer listed.

## Least sure of

The org leftover test simulates the team removal with an UPDATE to `team_members.removed_at` because
the scratch app mounts only the orgs router; the real removal route is exercised in the session and
workspace tests. The workspace and org "no member cap" conclusions are grep-based, not exhaustive
proof about every possible route.
