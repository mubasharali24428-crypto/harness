Assumptions: the scratch `otp_app` (in-memory SQLite) does not create migration-0041 session tables, so session DDL is setup only; there is no route to join a user who has no token yet, so one helper admin is seeded via ORM and reported as DB-assisted; "remove / add back to the team" is exercised on the shared team while token 1 is still valid (the only way to redeem the invite), and token 1 is then revoked by a real DELETE on its own team performed by the seeded second admin.

# Y4 evidence — OTP re-seat with a new token; two-team user (2026-11-29)

## Plan

1. Snapshot PIN `9fdf62b5` via `git archive` -> verify: import paths begin with the snapshot.
2. Copy the probe into the snapshot and run it twice -> verify: the same three printed lines and `1 passed` twice.
3. Write `test_mp_otp_reseat.py`, copy into the snapshot, run twice -> verify: all cells print and `3 passed` twice.
4. Capture the whole 409 body and grep its source -> verify: no team list.
5. Run three negative controls with `.mine` backups -> verify: each old-text count 1, run FAILS, `cmp` identical after restore.
6. Write this evidence file and the hand-back -> verify: no production/test paths changed in MAIN.

## Environment

- MAIN repo: `/Users/user/untitled folder 2/harness`; HEAD `9fdf62b53f2abfe14931427f078cea6f3d9d585b` equals PIN `9fdf62b5`.
- Snapshot: `/private/tmp/hy4-b20/y4-snap` built with `git -C "$REPO" archive 9fdf62b5 | tar -x -C $SNAP`. All runs and all source mutations happened only there.
- Python: `/Users/user/untitled folder 2/harness/section1/.venv/bin/python`.
- `PYTHONPATH=$SNAP/contracts/src:$SNAP/section1/src:$SNAP/section4/src:$SNAP/section1` (last entry only so `from tests.test_auth_verification import otp_app` resolves).
- Import check: `harness_identity.__file__ = /private/tmp/hy4-b20/y4-snap/section1/src/harness_identity/__init__.py`; `harness_contracts.__file__ = /private/tmp/hy4-b20/y4-snap/contracts/src/harness_contracts/__init__.py`.
- Command shape: `python -m pytest <file(s)> -q -s -p no:cacheprovider --basetemp=<private mktemp dir>`, cwd `$SNAP/section1`. `-s` is required to see the prints.
- No docker, postgres, browser, deploy, secret/.env read, git write, or external network call was made. `PYTHONDONTWRITEBYTECODE=1` plus `__pycache__` removal in the snapshot was used for control runs.

## Probe (main-checkout `docs/briefs/evidence/mp/test_probe_multiteam_otp.py`), run twice

Run 1 (`1 passed in 0.27s`):

```
verify-otp multi-team -> 409 {"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}
same code again -> 401 {"error":{"code":"INVALID_CODE","message":"no active code"},"detail":{"error":{"code":"INVALID_CODE","message":"no active code"}}}
legacy /auth/login -> 403 {"error":{"code":"OWNERSHIP_REQUIRED","message":"prove inbox ownership via /auth/request-login + /auth/verify-otp"},"det
```

Run 2 (`1 passed in 0.27s`): byte-identical three lines. Final combined clean runs with the reseat file: `4 passed in 0.93s` twice, same three probe lines.

## 409 body (whole)

```json
{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}
```

No team ids, emails, names or list are present. Source confirmation:

```
auth.py:78: raise HTTPException(status_code=409, detail="Select an existing team to sign in")
```

`verify_otp` consumes the code before `login_or_register` raises the 409, which is why the replay is 401 `INVALID_CODE / no active code`.

## Route-only re-seat — printed cells

Two runs of `tests/test_mp_otp_reseat.py`: `3 passed in 0.95s` then `3 passed in 0.73s`. Printed (run 1; run 2 differs only in random ids/token prefix):

```
tok1=UWR5yDcP
SETUP db-assisted: seeded User + TeamMember(admin) via ORM for a second admin; closest real route POST /api/v1/teams/{id}/invites + POST /api/v1/invites/redeem needs a token before first login
join shared team (route) -> 200
session add (route) -> 201 memberId=0fb6ea19-a854-4f2f-877b-e9ee0ce98bd8
team removal from shared team (route) -> 204
add-back to shared team (route) -> 200 {"membership":{"teamId":"7f7b3a58-4fea-449c-91d7-af2b751cecd7","role":"admin"},"alreadyMember":false}
team removal from own team (route, kills token 1) -> 204
(a) token1 GET /api/v1/me -> 401
re-login verify-otp -> 200 userId=5e591dd0-c6e3-4187-9972-8f2d3f9ec570
(b) token2 GET /api/v1/me -> 200 userId=5e591dd0-c6e3-4187-9972-8f2d3f9ec570 same_as_token1=True
(c) re-add same session with token2 -> 200 {"memberId":"0fb6ea19-a854-4f2f-877b-e9ee0ce98bd8","role":"participant","changed":false}
    old row id=0fb6ea19-a854-4f2f-877b-e9ee0ce98bd8 state=active; returned row id=0fb6ea19-a854-4f2f-877b-e9ee0ce98bd8 state=active
(d) session roster -> total=2 target_entries=1
single-team verify-otp -> 200
```

Run 2: `tok1=1sBp3B8J`, (a) `401`, (b) `200` `same_as_token1=True`, (c) `200 changed:false`, same old/returned row id `3772668a-bbd5-4b66-9136-8663be919741` `state=active`, (d) `total=2 target_entries=1`.

Reading of the cells: token 1 is dead (401) after the real DELETE on its own team; token 2 authenticates with the same userId; re-adding to the same session returns 200 `changed:false` and reuses the SAME session-member row (no second row); the roster shows one entry for that user (two entries overall, the session owner plus the target).

Route-only vs DB-assisted, honestly:
- Route-only: OTP request-login/verify-otp (both tokens), `POST /api/v1/teams/{id}/invites`, `POST /api/v1/invites/redeem`, `POST /api/v1/sessions`, `POST /api/v1/sessions/{sid}/members`, both `DELETE /api/v1/teams/{id}/members/{userId}`, `GET /api/v1/me`, `GET /api/v1/sessions/{sid}/members`.
- DB-assisted (setup only, clearly not called a route): `CREATE TABLE` from `migrations/0041_sessions.sql` for `collab_sessions`/`session_members`, and ORM insert of one helper `User` + `TeamMember(admin)` into the target's own team. Closest real route that exists: the invite mint+redeem pair; it cannot be used for that helper because redeem needs an authenticated user, which does not exist before first login. There is no `POST /teams` route, and the legacy direct-add invite was removed (see app.py comment at the old invite site).
- Order deviation: the add-back invite is redeemed with token 1 while it is still valid, then token 1 is revoked by the second real DELETE; a fresh OTP login (token 2) follows. Redeeming with token 2 first is impossible after token 1 is dead, and doing so would bind token 2 to a newly provisioned solo team (observed in an earlier iteration: session `GET /api/v1/sessions/{sid}/members` then returned 404 NOT_FOUND).

## Two-team user — printed attempts

```
two-team setup redeem -> 200
two-team verify-otp -> 409 {"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}
same code again -> 401 {"error":{"code":"INVALID_CODE","message":"no active code"},"detail":{"error":{"code":"INVALID_CODE","message":"no active code"}}}
legacy /auth/login (teamId) -> 403 {"error":{"code":"OWNERSHIP_REQUIRED","message":"prove inbox ownership via /auth/request-login + /auth/verify-otp"},"det
attempt 1 otp again (request-login+verify-otp) -> 409 {"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"},"detail":{"error":{"code":"REQUEST_ERROR","message":"Select an existing team to sign in"}}}
attempt 2 legacy /auth/login no teamId -> 403 {"error":{"code":"OWNERSHIP_REQUIRED","message":"prove inbox ownership via /auth/request-login + /auth/verify-otp"},"detail":{"error":{"code":"OWNERSHIP_REQUIRED","message":"prove inbox ownership via 
attempt 3 POST /api/v1/auth/sso/start -> 404 {"error":{"code":"SSO_NOT_CONFIGURED","message":"this team has no active SSO configuration"},"detail":{"error":{"code":"SSO_NOT_CONFIGURED","message":"this team has no active SSO configuration"}}}
attempt 4 POST /api/v1/auth/sso/complete -> 400 {"error":{"code":"SSO_STATE_INVALID","message":"unknown, expired or replayed state"},"detail":{"error":{"code":"SSO_STATE_INVALID","message":"unknown, expired or replayed state"}}}
attempt 5 pre-existing tokenA GET /api/v1/me (context, not a new token) -> 200 {"userId":"b5f0f16c-3320-4631-970d-c63a798ba543","teamId":"04c80741-7d2b-4c26-bda3-0c8af6fe0795","role":"admin"}
```

Five token-obtaining attempts, none minted a token: 409, 403, 404, 400 (plus a fifth line that is explicitly context, not a new token). The probe's three statuses are preserved. SSO routes exist in this test app but are unconfigured, so they answer 404/400 — no IdP call was made.

## Negative controls (snapshot copies only; all restored with `cmp` identical)

Control (i) — protects "a 409 consumes the code, so replay is 401". Target: `test_mp_two_team_token_attempts` replay assertion (the probe itself has no replay assertion — see vacuous attempts).
- Backup: `cp section1/src/harness_identity/auth.py section1/src/harness_identity/auth.py.mine`.
- `grep -cF` old text `    return await login_or_register(session, email)` = `1`.
- OLD: `    return await login_or_register(session, email)`
- NEW:
  ```python
      try:
          return await login_or_register(session, email)
      except HTTPException as exc:
          if exc.status_code == 409:
              await session.execute(
                  update(LoginOtp).where(LoginOtp.id == row.id).values(consumed_at=None)
              )
              await session.commit()
          raise
  ```
- Result: `FAILED tests/test_mp_otp_reseat.py::test_mp_two_team_token_attempts - Asserti...`, `1 failed in 0.50s`, verbatim assertion `AssertionError: {"error":{"code":"REQUEST_ERROR",...}} / assert 409 == 401`, printed replay `409`. Restore via edit tool; `CMP_IDENTICAL=YES`.
- Vacuous attempt reported and replaced: first run against `test_probe_multiteam_otp.py` printed replay `409` but still `1 passed in 0.42s` because that probe asserts only the first 409, not the replay.

Control (ii) — protects "removal from the token's team revokes token 1" (cell (a) = 401). Opposite mutation: make removal NOT revoke.
- Backup: `cp section1/src/harness_identity/teams_api.py ...teams_api.py.mine`; old-text count `1`.
- OLD:
  ```python
          await db.execute(
              text("DELETE FROM auth_sessions WHERE user_id = :u AND team_id = :t"),
              {"u": user_id, "t": team_id},
          )
          await soft_remove_seats(db, user_id, " AND team_id = :t", {"t": team_id})
  ```
- NEW: `        # CONTROL(ii): removal leaves the seat and its sessions intact`
- Result: printed `(a) token1 GET /api/v1/me -> 200`, `FAILED tests/test_mp_otp_reseat.py::test_mp_otp_reseat_route_only - Asserti...`, `1 failed in 0.59s`, verbatim `AssertionError: {"userId":...,"teamId":...,"role":"admin"} / assert 200 == 401`. Restore via edit tool; `CMP_IDENTICAL=YES`.

Control (iii) — protects the untouched case "single-team login still returns 200".
- Backup `auth.py.mine`; old-text count `1`.
- OLD: `    token = secrets.token_urlsafe(32)`
- NEW: `    raise HTTPException(status_code=401, detail="CONTROL(iii) token mint disabled")` followed by the original line.
- Result: printed `single-team verify-otp -> 401`, `FAILED tests/test_mp_otp_reseat.py::test_mp_single_team_login_still_200 - Ass...`, `1 failed in 0.40s`, verbatim `AssertionError: {"error":{"code":"REQUEST_ERROR","message":"CONTROL(iii) token mint disabled"},...} / assert 401 == 200`. Restore via edit tool; `CMP_IDENTICAL=YES`.
- Two vacuous attempts reported and replaced: changing `elif len(memberships) > 1:` to `>= 1` printed `200` / `1 passed` (one membership takes the earlier `if`); replacing the whole `if/elif` with `if len(memberships) >= 1: raise 409` also printed `200` / `1 passed` (a brand-new user has ZERO memberships). Neither exercised the assertion; both were restored with `cmp`.

After all controls: `AUTH_RESTORED=YES`, `TEAMS_RESTORED=YES`, and a final combined clean run of probe + reseat file gave `4 passed in 0.93s` twice.

## NEEDS-REVIEWER-RUN

- Re-run on real PostgreSQL with migrations 0041/0023 applied (audit FK `ON DELETE RESTRICT`, `audit_log` triggers) — this evidence used in-memory SQLite only.
- Re-run the full `section1` suite plus `make test` / CI on the reviewer's machine; only the probe and the three new tests were run here.
- Review whether the observed behaviors are intended: (1) `POST /api/v1/invites/redeem` after a soft removal creates a fresh seat (`alreadyMember:false`), (2) `get_principal` does not filter `removed_at`, so a token minted against a soft-removed seat still authenticates, (3) the 409 body has no team list and the code is consumed before the 409.
- SSO attempts here are 404/400 with an unconfigured IdP; a configured IdP path was not exercised.
