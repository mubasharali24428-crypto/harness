# Session and workspace scope table — 2026-11-28 (R3)

Snapshot `0c5a064b`. Fixture: `test_mp_session_workspace_scope.py` builds SQLite with the real
0040 (workspaces), 0041 (sessions), 0045 (discussion) and 0046 (notifications) migrations, plus
collab/control tables; it mounts `orch_api.router`, `discussion.router` and
`notifications.router`. All 8 tests passed twice. **Pins current behaviour, no ruling.**

| Scope | Scenario | Status / code | Rows changed | Evidence (file:line printed) |
|-|-|-|-|-|
| session | cross-team read (team-A user on team-B session sb) | 404 NOT_FOUND | none | discussion.py:147-161 (`_session_access`) |
| session | non-member on private session spriv | 404 NOT_FOUND | none | discussion.py:151-159 (session_members active check) |
| session | team member soft-removed from team | 200 (session membership is independent of team seat) | none | discussion.py:151-159 reads session_members, not team_members; memberships.py:37-52 |
| session | mention of a team member outside the session (eng3) | 201, ignoredMentions=1 | comment row; no mention row for eng3 | discussion.py:396-413 (`_valid_mentions`) |
| session | notify scope-pref GET/PUT | 200, preference row written | notification_preferences +1 | notifications.py:683-708, SCOPE_KINDS at :75 |
| workspace | notify scope-pref GET/PUT (w1 not seeded as a workspace row) | 404 NOT_FOUND | none | notifications.py:249-266 (`_require_scope`), :227-246 (`_can_see`) |
| run | notify scope-pref GET | 422 VALIDATION_ERROR | none | notifications.py:75 (SCOPE_KINDS = workspace, session), :672 |
| session | HARNESS_PILOT_TEAMS excluding the team | 200 (session scope is not pilot-gated) | none | discussion.py:172-178 (gate only inside the `scope == "run"` branch); collab.py:83-86 |

Pilot-gate check: `discussion.py:174` calls `_api._pilot_gate(p)` only for run scope; `search.py:898`
does the same for run-scope search. Session scope and notify scope-preference routes do not call it.

Five negative controls were applied and each failed the intended test; `grep -c` was used first to
confirm the mutated text was unique where needed. All restores were proved with `cmp`.
